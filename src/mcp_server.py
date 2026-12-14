"""MCP server that offers the SQL tool to any MCP client.

Never print() in this file: with stdio, stdout carries the protocol messages.
"""
import sys
from pathlib import Path

# Claude Desktop starts this file from another folder, so add the project root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp.server import MCPServer

from src import export, metrics, tools
from src.schema import schema_text

mcp = MCPServer("store-analytics")

@mcp.tool()
def run_sql(query: str) -> dict:
    """Run one read-only SELECT query on the store warehouse (DuckDB).
    Returns at most 100 rows. Aggregate in SQL instead of fetching raw rows."""
    return tools.run_sql(query)

@mcp.tool()
def list_metrics() -> dict:
    """List the official business metrics and their definitions."""
    return metrics.list_metrics()

@mcp.tool()
def get_metric(name: str) -> dict:
    """Get one metric's official definition and SQL. Call this before calculating
    a business metric, then add any date filter or grouping to that SQL."""
    return metrics.get_metric(name)

@mcp.tool()
def export_csv(query: str, filename: str) -> dict:
    """Save the rows of a SELECT query to a CSV file (at most 5,000 rows). Use only when
    the user asks for a file, export, CSV or spreadsheet. Give a short filename, no extension."""
    return export.export_csv(query, filename)

@mcp.resource("schema://warehouse")
def warehouse_schema() -> str:
    return schema_text()


if __name__ == "__main__":
    mcp.run()  # stdio transport
