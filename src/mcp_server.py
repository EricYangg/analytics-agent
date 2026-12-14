"""MCP server that offers the SQL tool to any MCP client.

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

@mcp.tool()
def run_sql(query: str) -> dict:
    """Run one read-only SELECT query on the store warehouse (DuckDB).
    Returns at most 100 rows. Aggregate in SQL instead of fetching raw rows."""
    return tools.run_sql(query)

@mcp.resource("schema://warehouse")
def warehouse_schema() -> str:
    return schema_text()


if __name__ == "__main__":
    mcp.run()  # stdio transport
