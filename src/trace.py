"""Write one JSON line per step, so you can see what the agent did and what it cost."""
import json
import time
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"

# USD per million tokens (input, output), checked 2026-12-13.
# Haiku 5.5 prices are for prompts up to 100,000 tokens.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
}


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float | None:
    if model not in PRICES:
        return None
    price_in, price_out = PRICES[model]
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000


class Trace:
    def __init__(self, log_dir: Path = LOG_DIR, echo: bool = True):
        log_dir.mkdir(exist_ok=True)
        self.path = log_dir / f"run_{time.time_ns()}.jsonl"
        self.echo = echo

    def log(self, event: str, **data) -> None:
        record = {"time": round(time.time(), 3), "event": event, **data}
        line = json.dumps(record, default=str)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
        if self.echo:
            print(line[:300])
