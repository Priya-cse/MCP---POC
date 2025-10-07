import os
import json
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Initialize OpenAI client
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

class MCPChatbot:
    def __init__(self):
        self.conversation_history = []
        self.mcp_session = None
        self.available_tools = []
        self.stdio_context = None
        
    async def connect_mcp_server(self, command, args):
        """Connect to an MCP server"""
        server_params = StdioServerParameters(
            command=command,
            args=args,
            env=None
        )
        
        # Create stdio client connection using context manager
        self.stdio_context = stdio_client(server_params)
        stdio, write = await self.stdio_context.__aenter__()
        
        # Create MCP session
        self.mcp_session = ClientSession(stdio, write)
        
        # Initialize the session
        await self.mcp_session.__aenter__()
        await self.mcp_session.initialize()
        
        # Get available tools from MCP server
        tools_list = await self.mcp_session.list_tools()
        self.available_tools = tools_list.tools
        
        print(f"Connected to MCP server. Available tools: {[t.name for t in self.available_tools]}")
        
    def convert_mcp_tools_to_openai(self):
        """Convert MCP tools to OpenAI function format"""
        openai_tools = []
        for tool in self.available_tools:
            openai_tool = {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema
                }
            }
            openai_tools.append(openai_tool)
        return openai_tools
    
    async def call_mcp_tool(self, tool_name, arguments):
        """Call an MCP tool"""
        result = await self.mcp_session.call_tool(tool_name, arguments)
        return result
    
    async def chat(self, user_message):
        """Main chat function that integrates OpenAI with MCP tools"""
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        # Convert MCP tools to OpenAI format
        openai_tools = self.convert_mcp_tools_to_openai()
        
        # Call OpenAI API with tools
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=self.conversation_history,
            tools=openai_tools if openai_tools else None,
            tool_choice="auto"
        )
        
        assistant_message = response.choices[0].message
        
        # Check if the model wants to call tools
        if assistant_message.tool_calls:
            # Add assistant's tool call request to history
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    } for tc in assistant_message.tool_calls
                ]
            })
            
            # Execute each tool call via MCP
            for tool_call in assistant_message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)
                
                print(f"\n🔧 Calling MCP tool: {func_name} with args: {func_args}")
                
                # Call the MCP tool
                tool_result = await self.call_mcp_tool(func_name, func_args)
                
                # Add tool response to history
                self.conversation_history.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(tool_result.content)
                })
            
            # Get final response from OpenAI with tool results
            final_response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=self.conversation_history
            )
            
            final_message = final_response.choices[0].message.content
            self.conversation_history.append({
                "role": "assistant",
                "content": final_message
            })
            
            return final_message
        else:
            # No tool calls, just return the response
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message.content
            })
            return assistant_message.content
    
    async def close(self):
        """Close MCP session"""
        if self.mcp_session:
            await self.mcp_session.__aexit__(None, None, None)
        if self.stdio_context:
            await self.stdio_context.__aexit__(None, None, None)


# Usage example
async def main():
    chatbot = MCPChatbot()
    
    # Connect to your MCP server (adjust command/args as needed)
    await chatbot.connect_mcp_server(
        command="python",
        args=["openai_mcp_server.py"]
    )
    
    # Start chatting
    print("\n💬 OpenAI + MCP Chatbot started!")
    print("=" * 50)
    
    # Example conversations
    queries = [
        "What's the weather like in Bangalore?",
        "Explain me the history of Hampi, Karnataka?"
    ]
    
    for query in queries:
        print(f"\n👤 User: {query}")
        response = await chatbot.chat(query)
        print(f"🤖 Assistant: {response}")
        print("-" * 50)
    
    await chatbot.close()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())