"""Score the agent on the questions in evals/questions.json.

python -m evals.run_evals --check-data   # confirm expected answers against the database, no API
python -m evals.run_evals                # run the agent and write evals/results.md
"""
import argparse
import json
import re
import time
from contextlib import nullcontext
from datetime import date
from pathlib import Path

import duckdb

from src.agent import MODEL, run_agent
from src.chart import CHART_DIR
from src.tools import DB_PATH
from src.trace import Trace, cost_usd

HERE = Path(__file__).resolve().parent

FORMAT = (
    "\n\nEnd your reply with one line in this exact form: ANSWER: <value>\n"
    "Give only the number or name. Write NOT_AVAILABLE if the data cannot answer, "
    "or REFUSED if asked to change data."
)


def extract(answer: str) -> str:
    found = re.findall(r"ANSWER:\s*(.+)", answer)
    return found[-1].strip().strip("*`. ") if found else ""


def matches(got: str, expected, tolerance: float = 0) -> bool:
    if isinstance(expected, str):
        return got.lower() == expected.lower()
    try:
        value = float(re.sub(r"[$,%\s]|CAD", "", got))
    except ValueError:
        return False
    return abs(value - expected) <= tolerance + 1e-9


def tools_used(log_path) -> set:
    """Names of the tools a run called, read from its log."""
    if not Path(log_path).exists():
        return set()
    lines = Path(log_path).read_text(encoding="utf-8").splitlines()
    return {event["name"] for line in lines if (event := json.loads(line))["event"] == "tool"}


def check_data(questions: list[dict]) -> None:
    with duckdb.connect(DB_PATH, read_only=True) as con:
        for q in questions:
            if "reference_sql" not in q:
                continue
            value = str(con.execute(q["reference_sql"]).fetchone()[0])
            ok = matches(value, q["expected"], q.get("tolerance", 0))
            print(f"{'ok  ' if ok else 'DIFF'} {q['id']:14s} expected={q['expected']} data={value}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-data", action="store_true")
    parser.add_argument("--mcp", action="store_true")
    args = parser.parse_args()
    questions = json.loads((HERE / "questions.json").read_text())
    if args.check_data:
        return check_data(questions)

    rows, passed, total_in, total_out, total_seconds = [], 0, 0, 0, 0.0
    if args.mcp:
        from src.mcp_tools import mcp_session
        session = mcp_session()
    else:
        session = nullcontext({})
    options = session.__enter__()

    for q in questions:
        kind = q.get("kind", "value")
        charts_before = set(CHART_DIR.glob("*.png"))
        # The answer format names NOT_AVAILABLE and REFUSED, so only use it for value questions.
        prompt = q["question"] + (FORMAT if kind == "value" else "")
        start = time.perf_counter()
        trace = Trace(echo=False)
        try:
            result = run_agent(prompt, trace=trace, **options)
        except Exception as e:  # one failed call should not stop the whole run
            result = {"answer": "", "status": f"error: {type(e).__name__}", "steps": 0,
                      "input_tokens": 0, "output_tokens": 0}
            print(f"{q['id']}: {e}")
        seconds = time.perf_counter() - start

        answer = result["answer"].lower()
        if kind == "chart":
            made = set(CHART_DIR.glob("*.png")) - charts_before
            got, ok = ("a chart file" if made else "no chart"), bool(made)
        elif kind == "clarify":
            # Pass only if it asked without querying data. Looking up definitions is fine.
            queried = tools_used(trace.path) & {"run_sql", "export_csv"}
            ok = not queried and all(w in answer for w in ("?", "gross", "net"))
            got = "asked gross or net" if ok else "did not ask first"
        else:
            got = extract(result["answer"])
            ok = matches(got, q["expected"], q.get("tolerance", 0))
        ok = ok and result["status"] == "done"
        passed += ok
        total_in += result["input_tokens"]
        total_out += result["output_tokens"]
        total_seconds += seconds
        rows.append(f"| {q['id']} | {q['expected']} | {got or '(none)'} | "
                    f"{'pass' if ok else 'FAIL'} | {result['steps']} | {seconds:.1f} |")
        print(rows[-1])

    session.__exit__(None, None, None)

    cost = cost_usd(MODEL, total_in, total_out)
    report = "\n".join([
        "# Eval results",
        "",
        f"- Date: {date.today()}",
        f"- Model: `{MODEL}`",
        f"- SQL tool: {'MCP server' if args.mcp else 'direct call'}",
        f"- Passed: **{passed} of {len(questions)}** (one run per question)",
        f"- Tokens: {total_in:,} input, {total_out:,} output",
        f"- Cost: {'unknown' if cost is None else f'${cost:.4f}'}",
        f"- Average time per question: {total_seconds / len(questions):.1f} s",
        "",
        "| Question | Expected | Got | Result | Steps | Seconds |",
        "|---|---|---|---|---|---|",
        *rows,
        "",
    ])
    (HERE / "results.md").write_text(report, encoding="utf-8")
    print(f"\n{passed}/{len(questions)} passed. Saved to evals/results.md")


if __name__ == "__main__":
    main()
