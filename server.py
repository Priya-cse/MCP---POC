# server.py
from fastmcp import FastMCP

# create the server instance (name it whatever you like)
mcp = FastMCP("poc-server")

# A tiny tool that adds two integers
@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two integers and return the sum."""
    return a + b

# Another small tool that echoes text back (or manipulates it)
@mcp.tool()
def echo(text: str) -> str:
    """Return the received text (simple echo)."""
    return f"echo: {text}"

# Another tool to concatenate strings
@mcp.tool()
def concat(x: str, y: str) -> str:
    "Return the string after concatenation"
    return x + y

#Another tool to append the string to the existing list
@mcp.tool()
def append(l1: list[str], l2:list[str]) -> list[str]:
    "return the list after appending the string l2 to the l1 list"
    l3 = l1 + l2
    return l3

# NOTE: leaving run() behind an if __name__ guard so importing server.py
# from a client won't auto-run the STDIO server.
if __name__ == "__main__":
    # default transport is STDIO; you can use transport="http" to expose HTTP
    mcp.run()
