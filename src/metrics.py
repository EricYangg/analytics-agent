"""Metric definitions synced from the Google Sheet (see scripts/sync_metrics.py)."""
import json
from pathlib import Path

METRICS_PATH = Path(__file__).resolve().parent.parent / "data" / "metrics.json"


def load_metrics() -> list:
    """Read the file on every call, so a new sync is picked up without a restart."""
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


def list_metrics() -> dict:
    """Names and definitions only. The SQL comes from get_metric."""
    return {"metrics": [{"name": m["name"], "definition": m["definition"]} for m in load_metrics()]}


def get_metric(name: str) -> dict:
    metrics = load_metrics()
    for metric in metrics:
        if metric["name"] == name:
            return metric
    known = ", ".join(m["name"] for m in metrics)
    return {"error": f"no metric called {name}. Known metrics: {known}"}