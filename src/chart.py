"""A very small charting tool: one bar or line chart saved as a PNG."""
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to a file, no window
import matplotlib.pyplot as plt

CHART_DIR = Path(__file__).resolve().parent.parent / "charts"


def make_chart(title: str, labels: list, values: list, kind: str = "bar") -> dict:
    if kind not in ("bar", "line"):
        return {"error": "kind must be 'bar' or 'line'"}
    if not labels or len(labels) != len(values) or len(labels) > 60:
        return {"error": "labels and values must be the same length, between 1 and 60"}

    CHART_DIR.mkdir(exist_ok=True)
    path = CHART_DIR / f"chart_{time.time_ns()}.png"
    fig, ax = plt.subplots(figsize=(9, 5))
    try:
        x = [str(label) for label in labels]
        y = [float(v) for v in values]
        (ax.bar if kind == "bar" else ax.plot)(x, y)
        ax.set_title(title)
        ax.tick_params(axis="x", rotation=45)
        fig.tight_layout()
        fig.savefig(path)
    except Exception as e:
        return {"error": str(e)}
    finally:
        plt.close(fig)
    return {"saved_to": str(path)}
