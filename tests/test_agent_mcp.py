"""The agent loop with its SQL tool coming from the MCP server. No API key needed."""
import json
from types import SimpleNamespace as NS

from src.agent import run_agent
from src.mcp_tools import mcp_session
from src.trace import Trace


def test_session_offers_server_and_local_tools():
    with mcp_session() as options:
        assert [t["name"] for t in options["tools"]] == ["run_sql", "list_metrics", "get_metric", "export_csv", "make_chart"]
        assert "fct_orders" in options["system"]


def test_loop_runs_sql_through_the_server():
    sent = []

    def create(**request):
        sent.append(json.loads(json.dumps(request["messages"], default=vars)))
        usage = NS(input_tokens=1, output_tokens=1)
        if len(sent) == 1:
            queries = ["select count(*) as n from fct_orders",
                       "select * from nope",
                       "select sum(1) as s from fct_orders where 1 = 0"]
            blocks = [NS(type="tool_use", id=str(i), name="run_sql", input={"query": q})
                      for i, q in enumerate(queries)]
            return NS(content=blocks, stop_reason="tool_use", usage=usage)
        return NS(content=[NS(type="text", text="ok")], stop_reason="end_turn", usage=usage)

    client = NS(messages=NS(create=create))
    with mcp_session() as options:
        result = run_agent("q", client=client, trace=Trace(echo=False), **options)

    good, bad, empty = sent[1][-1]["content"]
    assert json.loads(good["content"])["rows"] == [[8000]]
    assert bad["is_error"] and "nope" in bad["content"]
    assert "no data" in json.loads(empty["content"])["note"]
    assert result["status"] == "done"
