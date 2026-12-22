import os
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_groq import ChatGroq
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_tavily import TavilySearch
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from fastapi.middleware.cors import CORSMiddleware
import uuid
from fastapi import HTTPException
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


# Make tool list
tools = [search_tool, calculator, get_stock_price]

# Make the llm aware about tools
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

    messages = state["messages"]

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


# ------------------------------- Aura API ------------------------------ #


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
