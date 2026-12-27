from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class AdversarialDebateVerdict:
    approved: bool
    net_conviction_score: float
    position_scale: float
    reason: str

def evaluate_adversarial_agent_quorum(
    proposed_action: str,
    bull_conviction: float,         # [0.0, 1.0] Alpha/Bull agent confidence
    bear_risk_veto_score: float,    # [0.0, 1.0] Risk/Bear critic objection score
    min_net_margin: float = 0.25,
    hard_veto_threshold: float = 0.65,
) -> AdversarialDebateVerdict:
    """
    TradingAgents & ContestTrade-inspired Adversarial Debate Quorum Gate (O(1), Fail-Closed):
    - Enforces an asymmetric veto: a high Bear/Risk critic score (>= 0.65) unconditionally blocks new entries.
    - Requires positive net conviction margin (bull - bear >= min_net_margin) before approving risk-on actions.
    """
    act = (proposed_action or "HOLD").strip().upper()
    if not all(math.isfinite(x) for x in (bull_conviction, bear_risk_veto_score, min_net_margin, hard_veto_threshold)):
        return AdversarialDebateVerdict(False, 0.0, 0.0, "CORRUPT_DEBATE_SCORES_FAIL_CLOSED")

    if not (0.0 <= bull_conviction <= 1.0) or not (0.0 <= bear_risk_veto_score <= 1.0):
        return AdversarialDebateVerdict(False, 0.0, 0.0, "OUT_OF_RANGE_DEBATE_SCORES_FAIL_CLOSED")

    if act in ("HOLD", "REDUCE_ONLY", "CLOSE"):
        return AdversarialDebateVerdict(True, 0.0, 1.0, "DEFENSIVE_ACTION_EXEMPT_FROM_VETO")

    if bear_risk_veto_score >= hard_veto_threshold:
        return AdversarialDebateVerdict(
            False, round(bull_conviction - bear_risk_veto_score, 4), 0.0,
            f"BEAR_RISK_CRITIC_HARD_VETO(veto={bear_risk_veto_score:.2f}>={hard_veto_threshold:.2f})"
        )

    net_margin = bull_conviction - bear_risk_veto_score
    if net_margin < min_net_margin:
        return AdversarialDebateVerdict(
            False, round(net_margin, 4), 0.0,
            f"INSUFFICIENT_DEBATE_QUORUM_MARGIN(net={net_margin:.2f}<{min_net_margin:.2f})"
        )

    scale = max(0.35, min(1.0, round(net_margin / 0.75, 4)))
    return AdversarialDebateVerdict(True, round(net_margin, 4), scale, "ADVERSARIAL_QUORUM_APPROVED")
