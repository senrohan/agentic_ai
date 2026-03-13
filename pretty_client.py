import httpx
import json
import sys

url = "http://localhost:8000/run-agent"
payload = {"task": "Check my memory utilisation only", "thread_id": "staff_session_001"}

print("--- AGENT RESPONSE ---\n")

with httpx.stream("POST", url, json=payload, timeout=None) as response:
    for line in response.iter_lines():
        if line.startswith("data: "):
            try:
                # Extract the JSON part
                json_str = line.replace("data: ", "")
                data = json.loads(json_str)
                
                # Only print the content chunk without newlines to stream it
                content = data.get("content", "")
                sys.stdout.write(content)
                sys.stdout.flush()
            except:
                continue
print("\n\n--- END OF STREAM ---")
