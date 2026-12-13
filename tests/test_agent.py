"""Test the loop with a fake model: no API key, no cost, same answer every time."""
from types import SimpleNamespace as NS

import pytest

from src import agent
from src.trace import Trace


def text(value):
    return NS(type="text", text=value)


def tool_use(id, query):
    return NS(type="tool_use", id=id, name="run_sql", input={"query": query})


def reply(stop_reason, *blocks):
    return NS(stop_reason=stop_reason, content=list(blocks),
              usage=NS(input_tokens=10, output_tokens=5))


class FakeClient:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []
        self.messages = NS(create=self.create)

    def create(self, **kwargs):
        self.calls.append([*kwargs["messages"]])
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


@pytest.fixture(autouse=True)
def no_database(monkeypatch):
    monkeypatch.setattr(agent, "system_prompt", lambda: "test")
    monkeypatch.setattr(agent, "execute_tool", lambda name, args: {"rows": [[1]]})


def run(client, tmp_path, **kwargs):
    return agent.run_agent("q", client=client, trace=Trace(tmp_path, echo=False), **kwargs)


def test_answers_without_tools(tmp_path):
    result = run(FakeClient(reply("end_turn", text("hi"))), tmp_path)
    assert (result["answer"], result["status"], result["steps"]) == ("hi", "done", 1)


def test_tool_results_go_back_in_one_message(tmp_path):
    client = FakeClient(
        reply("tool_use", tool_use("a", "select 1"), tool_use("b", "select 2")),
        reply("end_turn", text("done")),
    )
    result = run(client, tmp_path)
    last = client.calls[1][-1]
    assert last["role"] == "user"
    assert [b["tool_use_id"] for b in last["content"]] == ["a", "b"]
    assert client.calls[1][-2]["role"] == "assistant"
    assert (result["input_tokens"], result["output_tokens"]) == (20, 10)


def test_step_limit(tmp_path):
    client = FakeClient(reply("tool_use", tool_use("a", "select 1")))
    result = run(client, tmp_path, max_steps=3)
    assert (result["status"], result["steps"], len(client.calls)) == ("step_limit", 3, 3)


def test_unexpected_stop_reason_is_reported(tmp_path):
    result = run(FakeClient(reply("max_tokens", text("half an ans"))), tmp_path)
    assert result["status"] == "max_tokens"
