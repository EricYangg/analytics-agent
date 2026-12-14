"""Copy the metric definitions from the Google Sheet into data/metrics.json.

Run:  python scripts/sync_metrics.py
"""
import json
import os
import sys
from pathlib import Path

from google.auth.transport.requests import AuthorizedSession
from google.oauth2 import service_account

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.tools import run_sql

OUT = ROOT / "data" / "metrics.json"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
COLUMNS = ["name", "definition", "sql", "owner"]

def fetch_rows(sheet_id: str, key_path: str) -> list:
    """Read every row of the 'metrics' tab, as the service account."""
    credentials = service_account.Credentials.from_service_account_file(key_path, scopes=SCOPES)
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{sheet_id}/values/metrics"
    response = AuthorizedSession(credentials).get(url, timeout=30)
    response.raise_for_status()
    return response.json()["values"]

def to_metrics(rows: list) -> list:
    """Turn sheet rows into metrics. Raise if anything looks wrong."""
    header, *body = rows
    if header != COLUMNS:
        raise ValueError(f"expected columns {COLUMNS}, found {header}")

    metrics, seen = [], set()
    for row in body:
        if not row:
            continue
        row = row + [""] * (len(COLUMNS) - len(row))  # the API drops empty trailing cells
        metric = dict(zip(COLUMNS, row))
        name = metric["name"]
        if not (name and metric["definition"] and metric["sql"]):
            raise ValueError(f"row {name or '(no name)'} is missing a name, definition or sql")
        if name in seen:
            raise ValueError(f"{name} appears twice")
        result = run_sql(metric["sql"])  # same guardrails as the agent
        if "error" in result:
            raise ValueError(f"{name}: {result['error']}")
        seen.add(name)
        metrics.append(metric)
    return metrics

def main() -> None:
    sheet_id = os.environ.get("METRICS_SHEET_ID")
    key_path = os.environ.get("GOOGLE_SHEETS_KEY")
    if not (sheet_id and key_path):
        sys.exit("Set METRICS_SHEET_ID and GOOGLE_SHEETS_KEY first (run set_env.ps1).")
    metrics = to_metrics(fetch_rows(sheet_id, key_path))
    OUT.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"saved {len(metrics)} metrics to {OUT}")


if __name__ == "__main__":
    main()