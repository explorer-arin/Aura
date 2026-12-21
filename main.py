from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_groq import ChatGroq
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from dotenv import load_dotenv

load_dotenv()

llm = ChatGroq(model="openai/gpt-oss-120b")


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def chat_node(state: ChatState):
    # take user query from state
    messages = state["messages"]
    # send to llm
    response = llm.invoke(messages)
    # response store state
    return {"messages": [response]}


checkpoint = MemorySaver()

graph = StateGraph(ChatState)

# add node
graph.add_node("chat_node", chat_node)

# add edges
graph.add_edge(START, "chat_node")
graph.add_edge("chat_node", END)

chatbot = graph.compile(checkpointer=checkpoint)

thread_id = "1"


while True:
    user_message = input("\nYou: ")

    if user_message.strip().lower() in ["bye", "leave", "quit", "exit"]:
        print("Aura: See you soon! 👋")
        break

    if not user_message.strip():
        continue

    config = {"configurable": {"thread_id": thread_id}}

    print("\nAura: ", end="", flush=True)

    for message_chunk, metadata in chatbot.stream(
        {"messages": [HumanMessage(content=user_message)]},
        config=config,
        stream_mode="messages",
    ):
        if message_chunk.content:
            print(message_chunk.content, end="", flush=True)

    print()
