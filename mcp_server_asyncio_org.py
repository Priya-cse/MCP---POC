import os
import sys
import json
import asyncio
from fastmcp import FastMCP

# Check the length of the command line arguments
if len(sys.argv) < 2:
    print("Please provide the path to the Python file to wrap.", file=sys.stderr)
    sys.exit(1)

# Get the path to the Python file to wrap
module_path = sys.argv[1]
if not os.path.isfile(module_path):
    print(f"Error: File not found: {module_path}", file=sys.stderr)
    sys.exit(1)

# Generate a unique server name
base_name = os.path.splitext(os.path.basename(module_path))[0]
server_name = f"{base_name}_mcp_server"

# Create the MCP app
app = FastMCP(server_name)

# Define the run tool
@app.tool()
async def run(args: list[str] = None, env: dict = None, stdin: str = ""):
    """
    Execute the provided Python file asynchronously.
    """
    try:
        # Handle None values
        if args is None:
            args = []
        if env is None:
            env = {}

        # Merge the environment variables
        merged_env = os.environ.copy()
        merged_env.update(env)

        # Construct the Python execution command using the module path and the arguments
        cmd = ["python", module_path] + args

        # Run the subprocess asynchronously
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=merged_env,
            text=True
        )

        # Communicate with the subprocess and capture the output
        stdout, stderr = await process.communicate(input=stdin)

        # Return the output as JSON string (FastMCP will wrap it in TextContent)
        result = {
            "stdout": stdout.strip(),
            "stderr": stderr.strip(),
            "exit_code": process.returncode
        }
        return json.dumps(result)

    except Exception as e:
        # Return the error as JSON string
        return json.dumps({"error": str(e), "exit_code": -1})

if __name__ == "__main__":
    try:
        app.run(
        transport="http",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000))
        )
    except KeyboardInterrupt:
        print("\nFastMCP Server stopped by user.")
