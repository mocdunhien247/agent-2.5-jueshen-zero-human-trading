from dataclasses import dataclass


@dataclass(frozen=True)
class BreakoutSignals:
    breakout_move_pct: float
    volume_ratio: float
    reversal_wick_ratio: float
    dist_to_ceiling_pct: float = 1.0
    dist_to_floor_pct: float = 1.0
    data_stale_sec: float = 0.0
    session_phase: str = "CONTINUOUS"


@dataclass(frozen=True)
class FalseBreakoutAssessment:
    score: float
    regime: str
    scale_multiplier: float
    reason: str


def evaluate_false_breakout(signals: BreakoutSignals) -> FalseBreakoutAssessment:
    """Compute a bounded [0.0, 1.0] false-breakout / liquidity-trap risk score."""
    move = max(0.0, float(signals.breakout_move_pct))
    vol_ratio = max(0.0, float(signals.volume_ratio))
    wick_ratio = max(0.0, float(signals.reversal_wick_ratio))
    ceil_dist = max(0.0, float(signals.dist_to_ceiling_pct))
    floor_dist = max(0.0, float(signals.dist_to_floor_pct))
    stale_sec = max(0.0, float(signals.data_stale_sec))
    phase = (signals.session_phase or "CONTINUOUS").upper()

    score = 0.0
    reasons = []

    # 1. Price pushes out without volume confirmation
    if move >= 0.015 and vol_ratio < 0.85:
        vol_gap = min(0.40, (0.85 - vol_ratio) * 0.65)
        score += vol_gap
        reasons.append(f"thin_volume_breakout(vol={vol_ratio:.2f})")

    # 2. Sharp wick / reversal rejection after breakout attempt
    if wick_ratio >= 0.45:
        wick_penalty = min(0.35, (wick_ratio - 0.40) * 0.55)
        score += wick_penalty
        reasons.append(f"rejection_wick({wick_ratio:.2f})")

    # 3. Proximity to asymmetric ceiling/floor (e.g., HOSE +-7% band)
    nearest_band = min(ceil_dist, floor_dist)
    if nearest_band <= 0.015 and move >= 0.01:
        band_penalty = min(0.25, (0.015 - nearest_band) * 14.0)
        score += band_penalty
        reasons.append(f"near_price_band({nearest_band*100:.2f}%)")

    # 4. Session transition or stale market feed
    if phase in {"ATO", "ATC", "AUCTION", "CLOSING"} and move >= 0.01:
        score += 0.15
        reasons.append(f"session_transition({phase})")

    if stale_sec > 3.0:
        stale_penalty = min(0.20, (stale_sec - 3.0) * 0.04)
        score += stale_penalty
        reasons.append(f"stale_feed({stale_sec:.1f}s)")

    score = round(min(1.0, max(0.0, score)), 4)

    if score >= 0.65:
        return FalseBreakoutAssessment(
            score=score,
            regime="FALSE_BREAKOUT_LOCK",
            scale_multiplier=0.0,
            reason="+".join(reasons) or "high_trap_score",
        )
    if score >= 0.35:
        return FalseBreakoutAssessment(
            score=score,
            regime="WATCH_TRAP",
            scale_multiplier=0.35,
            reason="+".join(reasons) or "moderate_trap_risk",
        )
    return FalseBreakoutAssessment(
        score=score,
        regime="CLEAN",
        scale_multiplier=1.0,
        reason="confirmed_flow",
    )
