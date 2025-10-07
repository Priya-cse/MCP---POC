# mcp_server.py
from mcp.server import Server
from mcp.types import Tool, TextContent
from transformers import pipeline
import asyncio
import json

# Create MCP server
server = Server("bert-micro-mcp")

# Load reliable sentiment analysis model
print("Loading sentiment analysis model...")
pipe = pipeline(
    "sentiment-analysis",
    model="cardiffnlp/twitter-roberta-base-sentiment-latest",
    device_map="auto"
)
print("Model loaded successfully!")

@server.list_tools()
async def handle_list_tools():
    """List available tools."""
    return [
        Tool(
            name="bert_micro_analyze",
            description="Analyze sentiment using RoBERTa model (positive/negative/neutral).",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {  # ✅ matches client argument key
                        "type": "string",
                        "description": "Text to analyze"
                    }
                },
                "required": ["text"]
            }
        ),
        Tool(
            name="echo_text",
            description="A simple echo tool that returns your input text.",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to echo back"}
                },
                "required": ["text"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict):
    """Handle tool execution."""
    if name == "bert_micro_analyze":
        text = arguments["text"]
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, lambda: pipe(text))
        
        # Convert raw prediction to human-readable sentiment
        prediction = result[0]  # Get the first (and typically only) prediction
        label = prediction["label"]
        score = prediction["score"]
        
        # Map labels for twitter-roberta-base-sentiment-latest model:
        # LABEL_0 = negative, LABEL_1 = neutral, LABEL_2 = positive
        if label == "LABEL_0" or "negative":
            sentiment = "negative"
        elif label == "LABEL_1" or "neutral":
            sentiment = "neutral"
        elif label == "LABEL_2" or "positive":
            sentiment = "positive"
        else:
            sentiment = "unknown"
        
        # Determine confidence level
        confidence = "high" if score > 0.8 else "medium" if score > 0.6 else "low"
        
        return [
            TextContent(
                type="text",
                text=json.dumps({
                    "tool": name,
                    "input": text,
                    "sentiment": sentiment,
                    "confidence": confidence,
                    "score": score,
                    "raw_label": label,
                    "raw_prediction": result
                }, indent=2)
            )
        ]

    elif name == "echo_text":
        text = arguments["text"]
        return [
            TextContent(
                type="text",
                text=json.dumps({
                    "tool": name,
                    "input": text,
                    "output": text
                }, indent=2)
            )
        ]

    else:
        raise ValueError(f"Unknown tool: {name}")

async def main():
    """Run the MCP server over stdio."""
    from mcp.server.stdio import stdio_server
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())
