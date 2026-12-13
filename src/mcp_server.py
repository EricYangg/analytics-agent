"""MCP server that offers the SQL tool to any MCP client. YOU WRITE the TODOs.

Never print() in this file: with stdio, stdout carries the protocol messages.
"""
import sys
from pathlib import Path

# Claude Desktop starts this file from another folder, so add the project root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp.server import MCPServer

from src import tools
from src.schema import schema_text

mcp = MCPServer("store-analytics")

# TODO 1: a tool. Decorate a function with @mcp.tool()
#         def run_sql(query: str) -> dict:
#         Its docstring is the description the model reads. Return tools.run_sql(query).

# TODO 2: a resource. Decorate with @mcp.resource("schema://warehouse")
#         def warehouse_schema() -> str:  return schema_text()

if __name__ == "__main__":
    mcp.run()  # stdio transport
