# bert_mcp_client.py
import asyncio
import json
import subprocess

async def run_mcp_client(user_text: str):
    """Interact with the MCP server dynamically."""
    # Start MCP server as a subprocess
    proc = await asyncio.create_subprocess_exec(
        "python", "bert_mcp_server.py",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )

    async def send(req):
        """Helper to send JSON-RPC request and safely parse JSON lines."""
        proc.stdin.write((json.dumps(req) + "\n").encode())
        await proc.stdin.drain()

        # Keep reading until we get valid JSON
        while True:
            line = await proc.stdout.readline()
            if not line:
                raise RuntimeError("Server closed connection unexpectedly.")
            text = line.decode().strip()
            if not text:
                continue
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                # Skip non-JSON output (e.g., model loading logs)
                print(f"[Server Log] {text}")
                continue


    # --- STEP 0: Initialize the MCP connection ---
    init_request = {
        "jsonrpc": "2.0",
        "id": 0,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",  # or any valid version
            "clientInfo": {"name": "test-client", "version": "1.0.0"},
            "capabilities": {}
        }
    }
    init_resp = await send(init_request)
    print("\n🚀 Initialization Response:")
    print(json.dumps(init_resp, indent=2))

    # --- Send initialized notification ---
    initialized_notification = {
        "jsonrpc": "2.0",
        "method": "notifications/initialized"
    }
    proc.stdin.write((json.dumps(initialized_notification) + "\n").encode())
    await proc.stdin.drain()

    # --- STEP 1: List all available tools ---
    list_tools_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list"
    }
    tools_data = await send(list_tools_request)
    print("\n🔧 Available Tools from Server:")
    print(json.dumps(tools_data, indent=2))

    # --- STEP 2: Choose tool based on input ---
    chosen_tool = "bert_micro_analyze" if any(
        w in user_text.lower() for w in ["love", "hate", "happy", "angry", "great", "terrible", "good", "bad", "amazing", "awful"]
    ) else "echo_text"
    print(f"\n🤖 Selected Tool: {chosen_tool}")

    # --- STEP 3: Send call_tool request ---
    call_tool_request = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": chosen_tool,
            "arguments": {"text": user_text}
        }
    }
    result_data = await send(call_tool_request)
    print("\n🧾 Server Response:")
    print(json.dumps(result_data, indent=2))
    
    # Extract and display sentiment in a user-friendly way
    if "result" in result_data and "content" in result_data["result"]:
        content = result_data["result"]["content"][0]["text"]
        parsed_result = json.loads(content)
        
        if chosen_tool == "bert_micro_analyze":
            sentiment = parsed_result.get("sentiment", "unknown")
            confidence = parsed_result.get("confidence", "unknown")
            score = parsed_result.get("score", 0)
            raw_label = parsed_result.get("raw_label", "unknown")
            
            print(f"\n📊 Sentiment Analysis Result:")
            print(f"   Input: '{parsed_result['input']}'")
            print(f"   Sentiment: {sentiment.upper()}")
            print(f"   Confidence: {confidence} ({score:.3f})")
            print(f"   Raw Label: {raw_label}")
        else:
            print(f"\n📄 Echo Result:")
            print(f"   Input: '{parsed_result['input']}'")
            print(f"   Output: '{parsed_result['output']}'")

    # Terminate the server
    proc.terminate()
    await proc.wait()

if __name__ == "__main__":
    user_input = input("Enter some text: ")
    asyncio.run(run_mcp_client(user_input))
