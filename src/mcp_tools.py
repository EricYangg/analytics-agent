"""Lets the agent use run_sql through the MCP server instead of calling it directly."""
import json
import sys
from contextlib import contextmanager
from pathlib import Path

from anyio.from_thread import start_blocking_portal
from mcp import Client, StdioServerParameters

from src.agent import TOOLS, add_note, execute_tool, system_prompt

SERVER = StdioServerParameters(
    command=sys.executable, args=[str(Path(__file__).resolve().parent / "mcp_server.py")]
)

@contextmanager
def mcp_session():
    """Start the server and yield the three things run_agent needs from it."""
    with start_blocking_portal() as portal:
        with portal.wrap_async_context_manager(Client(SERVER)) as client:
            listed = portal.call(client.list_tools)
            served = [
                {"name": t.name, "description": t.description, "input_schema": t.input_schema}
                for t in listed.tools
            ]
            served_names = {t["name"] for t in served}
            schema = portal.call(client.read_resource, "schema://warehouse").contents[0].text

            def execute(name: str, args: dict) -> dict:
                if name not in served_names:
                    return execute_tool(name, args)  # make_chart stays in the app
                try:
                    reply = portal.call(client.call_tool, name, args)
                    text = reply.content[0].text
                    if reply.is_error:
                        return {"error": text}
                    return add_note(json.loads(text))
                except Exception as e:  # a broken server must not end the run
                    return {"error": f"{type(e).__name__}: {e}"}

            local = [t for t in TOOLS if t["name"] not in served_names]
            yield {"tools": served + local, "execute": execute, "system": system_prompt(schema)}