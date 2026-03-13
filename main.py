from fastapi import FastAPI, Request
from sse_starlette.sse import EventSourceResponse
import json
from agent_state_lab import app as langgraph_app

app = FastAPI()

@app.post("/run-agent")
async def run_agent(request: Request):
    data = await request.json()
    task = data.get("task")
    thread_id = data.get("thread_id", "default_session")
    
    config = {"configurable": {"thread_id": thread_id}}
    initial_input = {"messages": [("user", task)]}

    async def event_generator(task: str, thread_id: str):
        initial_input = {"messages": [("human", task)]}
        config = {"configurable": {"thread_id": thread_id}}

        # We use stream_mode="messages" for real-time token streaming
        async for msg, metadata in langgraph_app.astream(
            initial_input, config, stream_mode="messages"
        ):
            # Only stream if the content isn't empty (filter out the 'garbage')
            if msg.content:
                yield json.dumps({
                    "role": msg.type, # 'ai' or 'human'
                    "content": msg.content,
                    "node": metadata.get("langgraph_node", "unknown")
                })

    return EventSourceResponse(event_generator(task, thread_id))
