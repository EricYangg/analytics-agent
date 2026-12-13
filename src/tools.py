"""The SQL tool the agent uses, with its guardrails."""
import json
import threading
from pathlib import Path

import duckdb

DB_PATH = str(Path(__file__).resolve().parent.parent / "data" / "warehouse.duckdb")


def check_query(query: str) -> str | None:
    """Return an error message if the query is not allowed, otherwise None."""
    try:
        statements = duckdb.extract_statements(query)
    except Exception as e:
        return str(e)

    if len(statements) != 1:
        return "send exactly one statement"
    
    if statements[0].type != duckdb.StatementType.SELECT:
        return "only SELECT statements are allowed"
    return None


def run_sql(query: str, db_path: str = DB_PATH, max_rows: int = 100, timeout_s: float = 10) -> dict:
    """Run a read-only SQL query and return JSON-safe results.

    Success: {"columns": [...], "rows": [...], "row_count": int, "truncated": bool}
    Failure: {"error": "<message>"}
    """
    if error := check_query(query):
        return {"error": error}
    
    try:
        config = {
            "enable_external_access": False,  # no reading or writing other files
            "lock_configuration": True,       # the query can't switch it back on
        }
        with duckdb.connect(db_path, read_only=True, config=config) as con:
            timer = threading.Timer(timeout_s, con.interrupt)
            timer.start()
            try:
                con.execute(query)
                columns = [col[0] for col in con.description]
                rows = con.fetchmany(max_rows + 1)
            finally:
                timer.cancel()
    except Exception as e:
        return {"error": str(e)}

    truncated = len(rows) > max_rows
    rows = rows[:max_rows]

    # Round trip through JSON: default=str turns Decimal and date into strings.
    safe_rows = json.loads(json.dumps(rows, default=str))

    return {
        "columns": columns,
        "rows": safe_rows,
        "row_count": len(safe_rows),
        "truncated": truncated,
    }
