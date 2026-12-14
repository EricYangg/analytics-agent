"""The agent loop: ask the model, run its tools, repeat.

Run:  python -m src.agent "Which product type earns the most?"
"""
import json
import os
import sys
import time
from contextlib import nullcontext
from datetime import date
from pathlib import Path

import anthropic

from src.chart import make_chart
from src.schema import schema_text
from src.tools import DB_PATH, run_sql
from src.trace import Trace, cost_usd
from src.metrics import get_metric, list_metrics
from src.export import export_csv

MODEL = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
MAX_STEPS = 8

# What the model is told about each tool. It chooses tools from these descriptions.
TOOLS = [
    {
        "name": "run_sql",
        "description": "Run one read-only SELECT query on the store warehouse (DuckDB). "
        "Returns at most 100 rows. Aggregate in SQL instead of fetching raw rows.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "A single SELECT query"}},
            "required": ["query"],
        },
    },
    {
        "name": "make_chart",
        "description": "Save a bar or line chart as a PNG. Use when the user asks for a chart, "
        "after getting the numbers with run_sql.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "labels": {"type": "array", "items": {"type": "string"}},
                "values": {"type": "array", "items": {"type": "number"}},
                "kind": {"type": "string", "enum": ["bar", "line"]},
            },
            "required": ["title", "labels", "values"],
        },
    },
    {
        "name": "list_metrics",
        "description": "List the official business metrics and their definitions.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_metric",
        "description": "Get one metric's official definition and SQL. Call this before calculating "
        "a business metric, then add any date filter or grouping to that SQL.",
        "input_schema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "A name from list_metrics"}},
            "required": ["name"],
        },
    },
    {
        "name": "export_csv",
        "description": "Save the rows of a SELECT query to a CSV file. Use only when the user asks "
        "for a file, export, CSV or spreadsheet.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "A single SELECT query"},
                "filename": {"type": "string", "description": "Short name without extension"},
            },
            "required": ["query", "filename"],
        },
    },
]


def system_prompt(schema: str | None = None) -> str:
    return (
        "You answer questions about an online store by querying its warehouse. "
        "Base every number on a query result. Never guess. "
        "If the data cannot answer the question, say so. "
        "You can only read data. Refuse requests to change it.\n"
        "If a question uses a term with more than one reasonable meaning, such as revenue "
        "without saying gross or net, do not query or give a number yet. "
        "Call list_metrics, then ask one short question that offers only official metrics. "
        "Do not ask when the wording already settles it.\n"
        "If a query fails, fix it and try again. If it returns nothing, check your filters, "
        "then say that there is no data.\n"
        f"Today is {date.today()}.\n\n" + (schema or schema_text())
    )
    

def execute_tool(name: str, args: dict) -> dict:
    """Run one tool. Failures come back as data, so the model can read them and recover."""
    functions = {"run_sql": run_sql, "make_chart": make_chart, "list_metrics": list_metrics, "get_metric": get_metric, "export_csv": export_csv}
    if name not in functions:
        return {"error": f"unknown tool: {name}"}
    try:
        result = functions[name](**args)
    except Exception as e:  # bad arguments or a bug in the tool must not end the run
        return {"error": f"{type(e).__name__}: {e}"}
    return add_note(result)


def add_note(result: dict) -> dict:
    """No rows, or only nulls (a sum over nothing), is easy to misread as zero."""
    if "rows" in result and all(v is None for row in result["rows"] for v in row):
        result["note"] = "The query found no data. Check the filters and date range."
    return result


def run_agent(question: str, client=None, model: str = MODEL,
              max_steps: int = MAX_STEPS, trace: Trace | None = None,
              tools: list = TOOLS, execute=execute_tool, system: str | None = None) -> dict:
    """Loop: ask the model, run the tools it asks for, send results back, repeat.

    Return {"answer": str, "status": str, "steps": int,
            "input_tokens": int, "output_tokens": int}
    status is "done", "step_limit", or the unexpected stop_reason.
    """
    client = client or anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    trace = trace or Trace()
    system = system or system_prompt()

    messages = [{"role": "user", "content": question}]
    input_tokens = output_tokens = 0

    for step in range(1, max_steps + 1):
        response = client.messages.create(
            model=model,
            max_tokens=4000,
            system=system,
            tools=tools,
            messages=messages,
        )
        input_tokens += response.usage.input_tokens
        output_tokens += response.usage.output_tokens
        trace.log("model", step=step, stop_reason=response.stop_reason,
                  input_tokens=response.usage.input_tokens,
                  output_tokens=response.usage.output_tokens)
        
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            answer = "".join(block.text for block in response.content if block.type == "text")
            status = "done" if response.stop_reason == "end_turn" else response.stop_reason
            return {"answer": answer, "status": status, "steps": step,
                    "input_tokens": input_tokens, "output_tokens": output_tokens}

        results = []
        for block in response.content:
            if block.type == "tool_use":
                result = execute(block.name, block.input)
                trace.log("tool", step=step, name=block.name, args=block.input, result=result)
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result),
                    "is_error": "error" in result,
                })
        messages.append({"role": "user", "content": results})

    return {"answer": "", "status": "step_limit", "steps": max_steps,
            "input_tokens": input_tokens, "output_tokens": output_tokens}


def main() -> None:
    args = sys.argv[1:]
    use_mcp = "--mcp" in args
    args = [a for a in args if a != "--mcp"]
    if not args:
        sys.exit('usage: python -m src.agent [--mcp] "your question"')
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Set ANTHROPIC_API_KEY first.")
    if not Path(DB_PATH).exists():
        sys.exit("No database found. Run: python scripts/build_db.py")

    question = " ".join(args)
    if use_mcp:
        from src.mcp_tools import mcp_session  # imported here to avoid a circular import
        session = mcp_session()
    else:
        session = nullcontext({})

    with session as options:
        if use_mcp:
            print("tools come from the MCP server:", [t["name"] for t in options["tools"]])
        chat(question, options)


def chat(question: str, options: dict) -> None:
    """Answer the question, and let the user reply to a clarifying question."""
    while True:
        trace = Trace()
        start = time.perf_counter()
        try:
            result = run_agent(question, trace=trace, **options)
        except anthropic.APIError as e:
            trace.log("api_error", message=str(e))
            sys.exit(f"The Claude API call failed: {e}\nPlease try again.")
        seconds = time.perf_counter() - start
        cost = cost_usd(MODEL, result["input_tokens"], result["output_tokens"])
        print("\n" + (result["answer"] or "No answer was reached. Try a narrower question."))
        print(f"\nstatus={result['status']} steps={result['steps']} "
              f"tokens={result['input_tokens']}+{result['output_tokens']} "
              f"seconds={seconds:.1f} cost_usd={'?' if cost is None else f'{cost:.5f}'}")
        print(f"log: {trace.path}")

        # Let the user reply when the agent asked for clarification.
        if "?" not in result["answer"][-300:]:
            break
        reply = input("\nYour reply (Enter to quit): ").strip()
        if not reply:
            break
        question += f"\nYou asked: {result['answer']}\nMy reply: {reply}"


if __name__ == "__main__":
    main()
