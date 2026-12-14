"""The metric tools. Uses the synced data/metrics.json and the warehouse."""
from src.agent import execute_tool
from src.metrics import get_metric, list_metrics, load_metrics
from src.tools import run_sql


def test_list_hides_sql_and_get_returns_it():
    assert all(set(m) == {"name", "definition"} for m in list_metrics()["metrics"])
    assert get_metric("net_revenue")["sql"].lower().startswith("select")


def test_unknown_metric_lists_the_known_ones():
    assert "net_revenue" in get_metric("profit")["error"]


def test_every_metric_runs():
    for metric in load_metrics():
        assert "error" not in run_sql(metric["sql"]), metric["name"]


def test_agent_can_call_the_metric_tools():
    assert execute_tool("list_metrics", {})["metrics"]
    assert execute_tool("get_metric", {"name": "net_revenue"})["name"] == "net_revenue"
