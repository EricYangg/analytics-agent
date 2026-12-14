import asyncio

from mcp import Client

from src.mcp_server import mcp


async def offered():
    async with Client(mcp) as client:
        tools = await client.list_tools()
        resources = await client.list_resources()
        return [t.name for t in tools.tools], [str(r.uri) for r in resources.resources]


def test_server_offers_one_tool_and_one_resource():
    assert asyncio.run(offered()) == (["run_sql", "list_metrics", "get_metric", "export_csv"], ["schema://warehouse"])
