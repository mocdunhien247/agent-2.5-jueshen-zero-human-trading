#!/usr/bin/env python3
"""Local walk-forward + mutation evolution over data/ snapshots (100% offline)."""
from __future__ import annotations

import csv
import json
import random
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List


@dataclass
class Params:
    noise_filter: float
    hold_threshold: float
    risk_per_trade: float
    fail_closed: bool = True


def load_local_prices(data_dir: Path = Path("data")) -> List[float]:
    prices: List[float] = []
    if not data_dir.exists():
        return prices

    for p in sorted(data_dir.rglob("*")):
        if p.suffix.lower() == ".csv":
            try:
                with p.open("r", encoding="utf-8", errors="ignore") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        for key in ("close", "price", "last", "last_price", "adj_close"):
                            val = row.get(key)
                            if val:
                                try:
                                    num = float(str(val).replace(",", "").strip())
                                    if num > 0:
                                        prices.append(num)
                                        break
                                except ValueError:
                                    pass
            except OSError:
                pass
        elif p.suffix.lower() in {".json", ".jsonl"}:
            try:
                raw = p.read_text(encoding="utf-8", errors="ignore")
                for line in raw.splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(obj, dict):
                        for key in ("close", "price", "last", "last_price"):
                            if isinstance(obj.get(key), (int, float)) and obj[key] > 0:
                                prices.append(float(obj[key]))
                                break
            except OSError:
                pass
        if len(prices) >= 2000:
            break
    return prices[:2000]


def eval_on_series(params: Params, series: List[float], bad_feed_ratio: float = 0.15, seed: int = 7) -> dict:
    rng = random.Random(seed)
    equity = 1.0
    peak = 1.0
    max_dd = 0.0
    trades = 0
    wins = 0
    bad_events = 0
    held_ok = 0

    for i in range(1, len(series)):
        prev, cur = series[i - 1], series[i]
        if prev <= 0:
            continue
        ret_step = (cur - prev) / prev

        # Ep stress mat feed/khoa phien
        if rng.random() < bad_feed_ratio:
            bad_events += 1
            if params.fail_closed:
                held_ok += 1
            continue

        if abs(ret_step) < params.noise_filter * 0.01 or abs(ret_step) > params.hold_threshold * 0.05:
            continue

        pnl = ret_step * params.risk_per_trade * 12.0
        equity *= (1.0 + pnl)
        trades += 1
        if pnl > 0:
            wins += 1
        peak = max(peak, equity)
        dd = (peak - equity) / peak
        if dd > max_dd:
            max_dd = dd

    hold_rate = (held_ok / bad_events) if bad_events else 1.0
    gate_pass = (hold_rate == 1.0) and (max_dd <= 0.20)
    total_ret = equity - 1.0
    win_rate = (wins / trades) if trades else 0.0
    score = (total_ret * 100.0) - (max_dd * 60.0) + (win_rate * 10.0) if gate_pass else -999.0

    return {
        "params": asdict(params),
        "return_pct": round(total_ret * 100.0, 2),
        "max_dd_pct": round(max_dd * 100.0, 2),
        "win_rate_pct": round(win_rate * 100.0, 1),
        "trades": trades,
        "fail_closed_rate": round(hold_rate * 100.0, 1),
        "gate_pass": gate_pass,
        "score": round(score, 3),
    }


def mutate(base: Params, rng: random.Random) -> Params:
    return Params(
        noise_filter=round(min(0.8, max(0.05, base.noise_filter + rng.gauss(0, 0.06))), 3),
        hold_threshold=round(min(0.95, max(0.15, base.hold_threshold + rng.gauss(0, 0.08))), 3),
        risk_per_trade=round(min(0.04, max(0.003, base.risk_per_trade + rng.gauss(0, 0.005))), 4),
        fail_closed=True,
    )


def main(rounds: int = 6, pop_size: int = 30, seed: int = 2026) -> None:
    rng = random.Random(seed)
    prices = load_local_prices()
    source_mode = "local_data" if len(prices) >= 50 else "synthetic_fallback"

    if source_mode == "synthetic_fallback":
        p = 100.0
        prices = [p]
        for _ in range(600):
            step = rng.gauss(0.0006, 0.018)
            if rng.random() < 0.03:
                step *= 3.2
            p = max(1.0, p * (1.0 + step))
            prices.append(p)

    split = max(30, int(len(prices) * 0.7))
    train_series, val_series = prices[:split], prices[split:]

    population = [
        Params(
            noise_filter=round(rng.uniform(0.05, 0.7), 3),
            hold_threshold=round(rng.uniform(0.2, 0.9), 3),
            risk_per_trade=round(rng.uniform(0.005, 0.03), 4),
        )
        for _ in range(pop_size)
    ]

    history = []
    best_val = None

    for r in range(1, rounds + 1):
        scored_train = sorted(
            (eval_on_series(p, train_series, seed=seed + r) for p in population),
            key=lambda x: x["score"],
            reverse=True,
        )
        elites = [Params(**x["params"]) for x in scored_train[:5] if x["gate_pass"]]
        if not elites:
            elites = [Params(0.2, 0.6, 0.01, True)]

        top_val = eval_on_series(elites[0], val_series, seed=seed + 100 + r)
        history.append({"round": r, "train_best": scored_train[0], "val_check": top_val})
        if best_val is None or top_val["score"] > best_val["score"]:
            best_val = top_val

        next_pop = elites[:2]
        while len(next_pop) < pop_size:
            next_pop.append(mutate(rng.choice(elites), rng))
        population = next_pop

    out_dir = Path("artifacts")
    out_dir.mkdir(exist_ok=True)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_mode": source_mode,
        "series_len": len(prices),
        "rounds": rounds,
        "best_validation": best_val,
        "history": history,
    }
    out_file = out_dir / "best_candidate.json"
    out_file.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"MODE={source_mode} LEN={len(prices)} BEST_VAL={best_val}")


if __name__ == "__main__":
    main()