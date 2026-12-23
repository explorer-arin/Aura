import os
import shutil
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_tavily import TavilySearch
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from fastapi.middleware.cors import CORSMiddleware
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
import uuid
from fastapi import HTTPException, UploadFile, File
from dotenv import load_dotenv
import requests
import math

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

llm = ChatGroq(model="openai/gpt-oss-120b")


# ---------------------------- Added RAG functionality ---------------------------- #

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
)


def ingest_rag_document(file_path):
    DB_PATH = "chroma_db"

    loader = PyPDFLoader(file_path)
    docs = loader.load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)

    chunks = splitter.split_documents(docs)

    if not chunks:
        raise ValueError("No readable content found in the PDF.")

    # connect to the existing chroma database
    vector_store = Chroma(persist_directory=DB_PATH, embedding_function=embeddings)

    # clear previous PDF data
    vector_store.reset_collection()

    # add chunks from the newly uploaded PDF
    vector_store.add_documents(chunks)


def get_retriever():
    DB_PATH = "chroma_db"

    if not os.path.exists(DB_PATH):
        return None

    vector_store = Chroma(persist_directory=DB_PATH, embedding_function=embeddings)

    retriever = vector_store.as_retriever(
        search_type="similarity", search_kwargs={"k": 4}
    )

    return retriever


# ---------------------------- tools ---------------------------- #

search_tool = TavilySearch(max_results=5, topic="general", search_depth="advanced")


@tool
def calculator(expression: str) -> str:
    """
    Useful for simple math calculations.
    Input should be a valid math expression.
    Example: 2 + 2, math.sqrt(16), 10 * 5
    """
    try:
        allowed = {
            "math": math,
            "abs": abs,
            "round": round,
            "min": min,
            "max": max,
            "sum": sum,
        }

        result = eval(expression, {"__builtins__": {}}, allowed)
        return str(result)

    except Exception as e:
        return f"Calculation error: {str(e)}"


@tool
def get_stock_price(symbol: str) -> dict:
    """
    Fetch latest stock price for a given symbol (e.g. 'AAPL', 'TSLA')
    using Alpha Vantage with API key in the URL.
    """
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=DNFO9GFMN4P68USH"
    r = requests.get(url)
    return r.json()


@tool
def rag_tool(query: str) -> str:
    """
    Retrieve relevant information from the uploaded PDF document.

    Use this tool when the user asks factual or conceptual questions
    that may be answered using the stored PDF documents.

    Args:
        query: The question or search query used to retrieve PDF content.
    """

    retriever = get_retriever()

    if retriever is None:
        return "No PDF document has been uploaded yet. Please upload a PDF first."

    documents = retriever.invoke(query)

    if not documents:
        return "No relevant information was found in the PDF."

    formatted_documents = []

    for index, document in enumerate(documents, start=1):

        source = document.metadata.get("source", "Unknown source")
        page = document.metadata.get("page", "Unknown page")

        formatted_documents.append(
            f"Document {index}\n"
            f"Source: {source}\n"
            f"Page: {page}\n"
            f"Content: {document.page_content}"
        )

    return "\n\n".join(formatted_documents)


tools = [search_tool, calculator, get_stock_price, rag_tool]

# make the llm aware about tools
llm_with_tools = llm.bind_tools(tools)


# --------------------------- thread management ------------------------------ #


def generate_thread_id():
    return str(uuid.uuid4())


message_history = {}
chat_threads = []


def add_thread(thread_id):
    if thread_id not in chat_threads:
        chat_threads.append(thread_id)
        message_history[thread_id] = []


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


class ChatRequest(BaseModel):
    message: str
    thread_id: str


# ----------------------------- graph nodes ---------------------------- #


def chat_node(state: ChatState):
    """LLM node that may answer or request a tool call"""

    # RAG instructions (NEW)

    system_message = SystemMessage(
        content=(
            "You are Aura AI, a helpful agentic chatbot with access to several tools.\n\n"
            "Tool usage instructions:\n"
            "- Use rag_tool for questions about uploaded PDFs or documents, always retrieve relevant document content before answering PDF-related questions.\n"
            "- Use search_tool for current events, recent information, or information that requires an internet search.\n"
            "- Use calculator for mathematical calculations.\n"
            "- Use get_stock_price when the user asks for the current price of a stock.\n\n"
            "Answer general questions directly when no tool is required. "
            "Do not invent information from uploaded documents. "
            "If the user asks about a PDF but no document is available, "
            "ask them to upload a PDF. "
            "After receiving a tool result, provide a clear and helpful final answer."
        )
    )

    messages = [system_message, *state["messages"]]

    response = llm_with_tools.invoke(messages)

    return {"messages": [response]}


tool_node = ToolNode(tools)


# --------------------------- graph structure ------------------------- #

graph = StateGraph(ChatState)

graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)

graph.add_edge(START, "chat_node")

# If LLM asks for a tool, execute it; otherwise finish
graph.add_conditional_edges("chat_node", tools_condition)

graph.add_edge("tools", "chat_node")


checkpoint = MemorySaver()

chatbot = graph.compile(checkpointer=checkpoint)


# ------------------------------- RAG API ------------------------------ #


@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    os.makedirs("uploads", exist_ok=True)

    file_path = os.path.join("uploads", os.path.basename(file.filename))

    try:
        content = await file.read()

        if not content:
            raise HTTPException(status_code=400, detail="Uploaded PDF is empty.")

        with open(file_path, "wb") as f:
            f.write(content)

        ingest_rag_document(file_path)

        return {
            "message": "PDF uploaded and processed successfully.",
            "filename": file.filename,
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF processing failed: {str(e)}")

    finally:
        await file.close()


# ------------------------------- Aura API -------------------------------- #


@app.post("/chat")
def chat(request: ChatRequest):

    add_thread(request.thread_id)

    config = {"configurable": {"thread_id": request.thread_id}}

    def generate_stream():
        for message_chunk, metadata in chatbot.stream(
            {"messages": [HumanMessage(content=request.message)]},
            config=config,
            stream_mode="messages",
        ):
            # Only send AI's final response, not tool outputs
            if metadata.get("langgraph_node") == "chat_node" and message_chunk.content:
                yield message_chunk.content

    message_history[request.thread_id].append(HumanMessage(content=request.message))

    return StreamingResponse(generate_stream(), media_type="text/plain")


# get threads
@app.get("/threads")
def get_threads():
    return [
        {"id": tid, "title": message_history[tid][0].content[:40]}
        for tid in reversed(chat_threads)
        if message_history[tid]
    ]


# get thread by id
@app.get("/threads/{thread_id}")
def get_thread(thread_id: str):

    config = {"configurable": {"thread_id": thread_id}}

    messages = chatbot.get_state(config).values.get("messages", [])

    return [
        {"role": "user" if m.type == "human" else "ai", "text": m.content}
        for m in messages
    ]


# delete thread
@app.delete("/threads/{thread_id}")
def delete_thread(thread_id: str):

    if thread_id not in chat_threads:
        raise HTTPException(status_code=404, detail="Thread not found")

    chat_threads.remove(thread_id)

    message_history.pop(thread_id, None)

    checkpoint.delete_thread(thread_id)

    return {"message": "Thread deleted successfully"}
