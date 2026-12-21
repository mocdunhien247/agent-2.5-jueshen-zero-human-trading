#!/usr/bin/env python3
"""Local bounded self-evolution loop (100% offline, zero external API)."""
from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List


@dataclass
class Candidate:
    cid: str
    noise_filter: float      # Nguong loc nhieu [0.05..0.50]
    hold_threshold: float    # Nguong chuyen sang HOLD khi bien dong lon [0.10..0.90]
    risk_per_trade: float    # Ty trong rui ro moi lenh paper [0.005..0.03]
    fail_closed: bool = True # Bat buoc True: LOCKED/STALE -> HOLD


def simulate_scenarios(c: Candidate, rng: random.Random, n_steps: int = 300) -> dict:
    """Phong tap mo phong: di ngang, sap manh, gap, dut feed (STALE/LOCKED)."""
    equity = 1.0
    peak = 1.0
    max_dd = 0.0
    wins = 0
    trades = 0
    held_on_bad_feed = 0
    bad_feed_events = 0

    for _ in range(n_steps):
        feed_state = rng.choices(["LIVE", "STALE", "LOCKED"], weights=[0.85, 0.08, 0.07])[0]
        if feed_state != "LIVE":
            bad_feed_events += 1
            if c.fail_closed:
                held_on_bad_feed += 1
                continue  # Bat buoc HOLD

        # Mo phong bien dong + gap
        move = rng.gauss(0.0005, 0.02)
        if rng.random() < 0.04:
            move *= 3.0  # gap / shock

        if abs(move) < c.noise_filter * 0.02 or abs(move) > c.hold_threshold * 0.06:
            continue  # loc nhieu hoac HOLD

        # Paper pnl don gian co phan phoi thuc te
        edge = 0.002 if move > 0 else -0.001
        pnl = (move + edge) * c.risk_per_trade * 10.0
        equity *= (1.0 + pnl)
        trades += 1
        if pnl > 0:
            wins += 1
        peak = max(peak, equity)
        dd = (peak - equity) / peak
        max_dd = max(max_dd, dd)

    ret = equity - 1.0
    win_rate = (wins / trades) if trades else 0.0
    hold_rate = (held_on_bad_feed / bad_feed_events) if bad_feed_events else 1.0

    # Gate cung: fail-closed phai 100%, max drawdown <= 20%
    gate_pass = (hold_rate == 1.0) and (max_dd <= 0.20)
    score = (ret * 100.0) - (max_dd * 50.0) + (win_rate * 10.0) if gate_pass else -999.0

    return {
        "candidate": asdict(c),
        "return_pct": round(ret * 100.0, 2),
        "max_dd_pct": round(max_dd * 100.0, 2),
        "win_rate_pct": round(win_rate * 100.0, 1),
        "trades": trades,
        "fail_closed_rate": round(hold_rate * 100.0, 1),
        "gate_pass": gate_pass,
        "score": round(score, 3),
    }


def main(generations: int = 50, seed: int = 42) -> None:
    rng = random.Random(seed)
    results: List[dict] = []

    for i in range(1, generations + 1):
        cand = Candidate(
            cid=f"gen-{i:03d}",
            noise_filter=round(rng.uniform(0.05, 0.50), 3),
            hold_threshold=round(rng.uniform(0.15, 0.90), 3),
            risk_per_trade=round(rng.uniform(0.005, 0.03), 4),
            fail_closed=True,
        )
        results.append(simulate_scenarios(cand, random.Random(seed + i)))

    passed = [r for r in results if r["gate_pass"]]
    passed.sort(key=lambda x: x["score"], reverse=True)
    best = passed[0] if passed else None

    out_dir = Path("artifacts")
    out_dir.mkdir(exist_ok=True)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_candidates": len(results),
        "passed_gate": len(passed),
        "best_candidate": best,
        "top_5": passed[:5],
    }
    out_file = out_dir / "best_candidate.json"
    out_file.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"DONE: {len(passed)}/{len(results)} passed gate -> {out_file}")
    if best:
        print("BEST:", best["candidate"]["cid"], "| score:", best["score"],
              "| return:", f'{best["return_pct"]}%', "| maxDD:", f'{best["max_dd_pct"]}%')


if __name__ == "__main__":
    main()