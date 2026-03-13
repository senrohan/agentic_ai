import os
from psycopg.rows import dict_row
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg_pool import AsyncConnectionPool
from langgraph.prebuilt import tools_condition
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage
from agent_tool_lab import call_model, check_cpu_resources, check_disk_resources, AgentState, tool_node

# 2. THE TRAFFIC CONTROLLER (The missing function)
def should_continue(state: AgentState):
    messages = state['messages']
    last_message = messages[-1]
    if last_message.tool_calls:
        return "continue"
    return "end"

# 3. Setup Postgres Connection (Update with your local DB credentials)
#DB_URI = "postgresql://postgres:castertroy@localhost:5432/ai_lab"
DB_URI = os.getenv("DATABASE_URL", "postgresql://postgres:castertroy@host.docker.internal:5432/ai_lab")

# 1. Define the Graph
workflow = StateGraph(AgentState)

# 2. Add Nodes
workflow.add_node("agent", call_model)
workflow.add_node("action", tool_node)

# 3. Define Edges
workflow.set_entry_point("agent")
workflow.add_conditional_edges(
    "agent",
    should_continue,
    {
        "continue": "action",
        "end": END
    }
)
workflow.add_edge("action", "agent")

# 4. Initialize Persistence
# Make sure your connection string uses host.docker.internal for Docker!
pool = AsyncConnectionPool(conninfo=DB_URI, max_size=10, kwargs={"autocommit": True})
memory = AsyncPostgresSaver(pool)

#memory.__enter__()

#memory.setup()

# 5. COMPILE (This is the object main.py will import)
# We name it 'app' or 'langgraph_app'
app = workflow.compile(checkpointer=memory)
