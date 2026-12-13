"""A tiny MCP client: starts the server, lists what it offers, calls the SQL tool.

Run:  python -m src.mcp_client
"""
import asyncio
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

ROOT = Path(__file__).resolve().parent.parent


async def main() -> None:
    server = StdioServerParameters(
        command=sys.executable, args=[str(ROOT / "src" / "mcp_server.py")]
    )
    async with Client(server) as client:
        tools = await client.list_tools()
        print("tools:", [t.name for t in tools.tools])

        resources = await client.list_resources()
        print("resources:", [str(r.uri) for r in resources.resources])

        schema = await client.read_resource("schema://warehouse")
        print("\nschema (first 200 characters):\n", schema.contents[0].text[:200])

        query = "select count(*) as orders from fct_orders"
        result = await client.call_tool("run_sql", {"query": query})
        print("\nrun_sql:", result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
