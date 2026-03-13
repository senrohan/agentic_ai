import os
import psutil
from typing import TypedDict, Annotated
from langgraph.prebuilt import ToolNode
from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph.message import add_messages

# 1. Define the State (This is what gets serialized into Postgres)
class AgentState(TypedDict):
    task: str
    plan: list[str]
    steps_completed: int
    task_metadata: dict
    messages: Annotated[list, add_messages]

@tool
def check_cpu_resources():
    """Checks the current CPU usage only on the Linux host. 
    Use this to determine if the system has enough overhead to run a new K8s pod."""
    cpu_usage = psutil.cpu_percent(interval=1)
    
    return {
        "cpu_percent": cpu_usage
    }

@tool
def check_disk_resources():
    """Checks the available disk space on the Linux host. 
    Use this to determine if the system has enough overhead to run a new K8s pod."""
    disk_info = psutil.disk_usage('/')
    
    return {
        "free_gb": round(disk_info.free / (1024**3), 2)
    }

# Your i7 model
llm = ChatOllama(model="qwen2.5:1.5b",
                 base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
                 temperature=0)

# Binding the tool to the LLM
tools = [check_cpu_resources, check_disk_resources]
llm_with_tools = llm.bind_tools(tools)    

tool_node = ToolNode(tools)

def call_model(state: AgentState):
    print("--- LLM IS THINKING ---")
    messages = state['messages']

    # We add a System Message to give the AI its "Staff" personality
    if not any(isinstance(m, SystemMessage) for m in messages):
        system_msg = SystemMessage(content="""You are a K8s Reliability Engineer.
        Before planning any deployment, you MUST check system resources.
        If CPU > 80%, refuse to deploy and explain why.""")
        messages = [system_msg] + messages

    response = llm_with_tools.invoke(messages)
    # The LLM returns a message (which might contain a Tool Call)
    return {"messages": [response]}
