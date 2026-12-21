from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_groq import ChatGroq
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from fastapi.middleware.cors import CORSMiddleware
import uuid
from fastapi import HTTPException
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

llm = ChatGroq(model="openai/gpt-oss-120b")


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


def chat_node(state: ChatState):
    messages = state["messages"]
    response = llm.invoke(messages)
    return {"messages": [response]}


checkpoint = MemorySaver()

graph = StateGraph(ChatState)

graph.add_node("chat_node", chat_node)

graph.add_edge(START, "chat_node")
graph.add_edge("chat_node", END)

chatbot = graph.compile(checkpointer=checkpoint)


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
            if message_chunk.content:
                yield message_chunk.content

    message_history[request.thread_id].append(HumanMessage(content=request.message))

    return StreamingResponse(generate_stream(), media_type="text/plain")


# Get threads
@app.get("/threads")
def get_threads():
    return [
        {"id": tid, "title": message_history[tid][0].content[:40]}
        for tid in reversed(chat_threads)
        if message_history[tid]
    ]


# Get thread by id
@app.get("/threads/{thread_id}")
def get_thread(thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    messages = chatbot.get_state(config).values.get("messages", [])

    return [
        {"role": "user" if m.type == "human" else "ai", "text": m.content}
        for m in messages
    ]


# Delete thread
@app.delete("/threads/{thread_id}")
def delete_thread(thread_id: str):

    if thread_id not in chat_threads:
        raise HTTPException(status_code=404, detail="Thread not found")

    chat_threads.remove(thread_id)

    message_history.pop(thread_id, None)

    checkpoint.delete_thread(thread_id)

    return {"message": "Thread deleted successfully"}
