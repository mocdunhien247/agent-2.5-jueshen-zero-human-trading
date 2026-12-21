#!/usr/bin/env python3
"""Local autonomous learn -> gate -> promote loop (100% free, offline-safe)."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts"
BEST_FILE = ARTIFACTS / "best_candidate.json"
PROMOTED_FILE = ARTIFACTS / "promoted_config.json"
HISTORY_FILE = ARTIFACTS / "autolearn_history.jsonl"


def run_step(cmd: list[str]) -> tuple[int, str]:
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = (p.stdout or "") + (p.stderr or "")
    return p.returncode, out.strip()


def promote_if_safe() -> dict:
    if not BEST_FILE.exists():
        return {"promoted": False, "reason": "missing best_candidate.json"}

    data = json.loads(BEST_FILE.read_text(encoding="utf-8"))
    best = data.get("best_validation") or data.get("best_candidate") or {}
    params = best.get("params") or (best.get("candidate") if isinstance(best.get("candidate"), dict) else {}) or {}

    gate_pass = bool(best.get("gate_pass", False))
    ret_pct = float(best.get("return_pct", -999.0))
    dd_pct = float(best.get("max_dd_pct", 999.0))
    fc_rate = float(best.get("fail_closed_rate", 0.0))

    safe = gate_pass and (ret_pct > 0.0) and (dd_pct <= 10.0) and (fc_rate >= 100.0)
    record = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "source_mode": data.get("source_mode", "evolution"),
        "promoted": safe,
        "metrics": {
            "return_pct": ret_pct,
            "max_dd_pct": dd_pct,
            "fail_closed_rate": fc_rate,
            "gate_pass": gate_pass,
        },
        "params": params,
    }

    ARTIFACTS.mkdir(exist_ok=True)
    if safe:
        PROMOTED_FILE.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        record["reason"] = "failed promotion gate"
    return record


def cycle() -> dict:
    rc, out = run_step([sys.executable, "scripts/evolve_real.py"])
    if rc != 0:
        return {"ok": False, "error": out[-500:]}
    promo = promote_if_safe()
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "ok": True,
        "evolve_summary": out.splitlines()[-1] if out else "",
        "promotion": promo,
    }
    ARTIFACTS.mkdir(exist_ok=True)
    with HISTORY_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def main() -> None:
    interval_sec = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    if interval_sec <= 0:
        print(json.dumps(cycle(), ensure_ascii=False))
        return
    while True:
        print(json.dumps(cycle(), ensure_ascii=False), flush=True)
        time.sleep(interval_sec)


if __name__ == "__main__":
    main()