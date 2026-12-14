"""Save query results to a CSV file in exports/."""
import csv
import re
from pathlib import Path

from src.tools import run_sql

EXPORT_DIR = Path(__file__).resolve().parent.parent / "exports"
MAX_EXPORT_ROWS = 5000


def export_csv(query: str, filename: str) -> dict:
    """Run a guarded query and save the rows. The caller picks a name, never a folder."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", filename):
        return {"error": "filename may only use letters, numbers, _ and -, with no extension"}
    result = run_sql(query, max_rows=MAX_EXPORT_ROWS)
    if "error" in result:
        return result
    if not result["rows"]:
        return {"error": "the query returned no rows, so nothing was saved"}

    EXPORT_DIR.mkdir(exist_ok=True)
    path = EXPORT_DIR / f"{filename}.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(result["columns"])
        writer.writerows(result["rows"])
    return {"saved_to": str(path), "row_count": result["row_count"], "truncated": result["truncated"]}