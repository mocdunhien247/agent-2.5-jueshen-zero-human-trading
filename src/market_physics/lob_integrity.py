from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class LobToxicityReport:
    vpin_score: float         # [0.0, 1.0] Volume-Synchronized Probability of Informed Trading
    churn_ratio: float        # Cancel-to-Fill message ratio
    toxic_flow_detected: bool
    reason: str

def evaluate_lob_toxicity(
    buy_volume: float,
    sell_volume: float,
    canceled_volume: float,
    executed_volume: float,
    vpin_threshold: float = 0.75,
    churn_threshold: float = 5.0,
) -> LobToxicityReport:
    """
    ML4T Ch.02 Limit Order Book Toxicity & Spoofing Churn Detector (O(1) hot-path).
    Measures order flow toxicity (VPIN approximation) and cancel-to-trade spoofing churn.
    """
    vals = (buy_volume, sell_volume, canceled_volume, executed_volume)
    if any(not math.isfinite(v) or v < 0.0 for v in vals):
        return LobToxicityReport(1.0, 999.0, True, "INVALID_LOB_VOLUME_FAIL_CLOSED")

    total_vol = buy_volume + sell_volume
    vpin = abs(buy_volume - sell_volume) / total_vol if total_vol > 0.0 else 0.0
    churn = canceled_volume / max(1.0, executed_volume)

    if vpin >= vpin_threshold:
        return LobToxicityReport(round(vpin, 4), round(churn, 4), True, f"HIGH_VPIN_TOXIC_FLOW({vpin:.2f})")
    if churn >= churn_threshold and canceled_volume > 0.0:
        return LobToxicityReport(round(vpin, 4), round(churn, 4), True, f"SPOOFING_CHURN_ANOMALY({churn:.2f})")
    return LobToxicityReport(round(vpin, 4), round(churn, 4), False, "CLEAN_LOB_FLOW")
