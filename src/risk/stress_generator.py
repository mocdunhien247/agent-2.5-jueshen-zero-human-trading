from __future__ import annotations

import math
import random
from typing import List
from src.risk.hedge_engine import MicrostructureSnapshot

def generate_adversarial_stress_path(
    regime_mode: str = "LIMIT_DOWN_T25",
    steps: int = 30,
    seed: int = 42,
    initial_spot: float = 148_500.0,
    initial_future: float = 1486.0,
) -> List[MicrostructureSnapshot]:
    """
    Synthetic adversarial stress trajectory generator (ML4T Ch.21 style stylized facts:
    volatility clustering, bid-side liquidity evaporation, and VN30F1M basis blowout).
    """
    rng = random.Random(seed)
    snapshots: List[MicrostructureSnapshot] = []
    spot = initial_spot
    fut = initial_future
    prev_bid_px = spot / 100.0
    prev_ask_px = prev_bid_px + 0.2
    prev_bid_sz = 1000.0
    prev_ask_sz = 1000.0

    for t in range(max(1, steps)):
        progress = (t + 1) / max(1, steps)
        shock = rng.gauss(-0.0025, 0.0015)

        if regime_mode == "LIMIT_DOWN_T25":
            spot = max(1000.0, spot * (1.0 + shock - 0.002 * progress))
            fut = max(10.0, (spot / 100.0) * (1.0 - 0.032 * progress))
            bid_sz = max(10.0, 1000.0 * ((1.0 - progress) ** 2))
            ask_sz = 1000.0 + 3500.0 * progress
            dd = min(0.25, 0.15 * progress)
        elif regime_mode == "BASIS_BLOWOUT_VN30F":
            spot = max(1000.0, spot * (1.0 + shock * 0.5))
            fut = max(10.0, (spot / 100.0) * (1.0 - 0.045 * math.sin(progress * math.pi / 2.0)))
            bid_sz = max(50.0, 800.0 * (1.0 - 0.6 * progress))
            ask_sz = 1500.0 + 2000.0 * progress
            dd = min(0.15, 0.08 * progress)
        else:
            spot = max(1000.0, spot * (1.0 + rng.gauss(0.0, 0.001)))
            fut = spot / 100.0
            bid_sz = 900.0 + rng.uniform(-100.0, 100.0)
            ask_sz = 900.0 + rng.uniform(-100.0, 100.0)
            dd = 0.005

        bid_px = round(spot / 100.0, 2)
        ask_px = round(bid_px + 0.2, 2)
        snap = MicrostructureSnapshot(
            spot=round(spot, 2),
            future=round(fut, 2),
            bid_px=bid_px,
            ask_px=ask_px,
            bid_sz=round(bid_sz, 2),
            ask_sz=round(ask_sz, 2),
            prev_bid_px=prev_bid_px,
            prev_bid_sz=prev_bid_sz,
            prev_ask_px=prev_ask_px,
            prev_ask_sz=prev_ask_sz,
            drawdown=round(dd, 4),
            l2_stale_sec=0.1,
        )
        snapshots.append(snap)
        prev_bid_px, prev_bid_sz, prev_ask_px, prev_ask_sz = bid_px, bid_sz, ask_px, ask_sz

    return snapshots
