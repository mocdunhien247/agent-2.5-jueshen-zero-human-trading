from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def load_stress_scenario(csv_path: str = "data/stress_limit_down_t25.csv") -> list[dict[str, Any]]:
    p = Path(csv_path)
    if not p.exists():
        return []
    rows: list[dict[str, Any]] = []
    with p.open("r", encoding="utf-8") as f:
        for idx, r in enumerate(csv.DictReader(f), start=1):
            rows.append(
                {
                    "step": int(r["step"]) if r.get("step") else idx,
                    "timestamp": str(r.get("timestamp", f"T+{idx}")),
                    "spot": float(r.get("spot") or r.get("price") or 1315.0),
                    "future": float(r.get("future") or 1310.0),
                    "bid_px": float(r.get("bid_px") or 1314.5),
                    "ask_px": float(r.get("ask_px") or 1315.5),
                    "bid_sz": float(r.get("bid_sz") or 100.0),
                    "ask_sz": float(r.get("ask_sz") or 100.0),
                    "drawdown": float(r.get("drawdown") or 0.0),
                    "l2_stale_sec": float(r.get("l2_stale_sec") or 0.0),
                }
            )
    return rows
