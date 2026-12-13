"""Failures must come back as data, not crash the run."""
from src import agent, chart


def test_tool_crash_becomes_an_error(monkeypatch):
    def boom(query):
        raise RuntimeError("disk on fire")

    monkeypatch.setattr(agent, "run_sql", boom)
    assert "disk on fire" in agent.execute_tool("run_sql", {"query": "select 1"})["error"]


def test_missing_argument_and_unknown_tool():
    assert "error" in agent.execute_tool("run_sql", {})
    assert "error" in agent.execute_tool("nope", {})


def test_empty_result_gets_a_note(monkeypatch):
    for rows in ([], [[None]]):
        monkeypatch.setattr(agent, "run_sql", lambda query, rows=rows: {"rows": rows})
        assert "note" in agent.execute_tool("run_sql", {"query": "q"})
    monkeypatch.setattr(agent, "run_sql", lambda query: {"rows": [[0]]})
    assert "note" not in agent.execute_tool("run_sql", {"query": "q"})


def test_chart_is_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(chart, "CHART_DIR", tmp_path)
    result = chart.make_chart("t", ["a", "b"], [1, 2])
    assert result["saved_to"].endswith(".png") and len(list(tmp_path.iterdir())) == 1


def test_bad_chart_input_is_an_error():
    assert "error" in chart.make_chart("t", ["a"], [1, 2])
    assert "error" in chart.make_chart("t", ["a"], ["not a number"])
