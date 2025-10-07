# client.py
import asyncio
from fastmcp import Client
from server import mcp  # import server instance (does not run the server process)

def unwrap_call_result(resp):
    """
    FastMCP may return different shapes depending on transport/version.
    This helper tries to find textual/json content in the result.
    """
    # If it's a plain str/int
    if isinstance(resp, (str, int, float)):
        return resp

    # Many FastMCP results expose `.content` (list) with first item having `.text` or `.json`
    try:
        if hasattr(resp, "content") and resp.content:
            first = resp.content[0]
            if hasattr(first, "text"):
                return first.text
            # JSON-serializable object
            if hasattr(first, "json"):
                return first.json()
            return str(first)
    except Exception:
        pass
    return str(resp)

async def main():
    # Create an in-memory client bound to our FastMCP server instance.
    client = Client(mcp)

    async with client:
        # 1) List tools
        tools = await client.list_tools()
        print("Available tools:", [t.name for t in tools])

        # 2) Call 'add'
        raw_add = await client.call_tool("add", {"a": 5, "b": 7})
        print("raw add result:", raw_add)
        print("unwrapped add result:", unwrap_call_result(raw_add))

        # 3) Call 'echo'
        raw_echo = await client.call_tool("echo", {"text": "hello MCP PoC"})
        print("raw echo result:", raw_echo)
        print("unwrapped echo:", unwrap_call_result(raw_echo))

        # 4) Call 'concat'
        raw_concat = await client.call_tool("concat", {"x": "Good Morning! ", "y": "Priya"})
        print("raw concat result", raw_concat)
        print("unwrapped concat:", unwrap_call_result(raw_concat))

        # 5) Call 'append'
        raw_append = await client.call_tool("append", {"l1": ["apple", "banana"], "l2": ["mango"]})
        print("raw append result", raw_append)
        print("unwrapped append:", unwrap_call_result(raw_append))

if __name__ == "__main__":
    asyncio.run(main())