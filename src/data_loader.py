from __future__ import annotations
import csv, math
from pathlib import Path

def load_prices(path: str | Path) -> list[tuple[int, float]]:
    p = Path(path)
    rows: list[tuple[int, float]] = []
    with p.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for idx, r in enumerate(reader):
            raw_close = r.get("close") or r.get("Close") or r.get("price")
            if raw_close is None:
                continue
            val = float(raw_close)
            if not math.isfinite(val) or val <= 0:
                continue
            ts = int(float(r["timestamp"])) if r.get("timestamp") else idx
            rows.append((ts, val))
    if len(rows) < 100:
        raise ValueError(f"Insufficient valid rows ({len(rows)}) in {p}")
    return rows