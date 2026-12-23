from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def load_stress_scenario(name: str = "stress_limit_down_t25.csv") -> list[dict[str, Any]]:
    path = Path("data") / name
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "step": int(r.get("step", idx)),
                "ts": r["ts"],
                "spot": float(r["spot"]),
                "future": float(r["future"]),
                "bid_px": float(r["bid_px"]),
                "ask_px": float(r["ask_px"]),
                "bid_sz": float(r["bid_sz"]),
                "ask_sz": float(r["ask_sz"]),
                "drawdown": float(r["drawdown"]),
                "l2_stale_sec": float(r["l2_stale_sec"]),
                "scenario": r["scenario"],
            })
    return rows
