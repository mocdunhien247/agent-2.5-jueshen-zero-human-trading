from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class RlPolicyVerdict:
    allowed: bool
    masked_action: str
    supervisory_penalty_signal: float
    reason: str

def shield_rl_agent_action(
    proposed_action: str,
    regime: str,
    q_value_spread: float,
    policy_entropy: float,
    cancel_modify_rate: float,
    late_session_skew_ratio: float = 0.0,
    band_or_margin_breach: bool = False,
    max_cancel_modify_rate: float = 4.0,
    max_late_session_skew: float = 0.70,
) -> RlPolicyVerdict:
    """
    Supervisory RL Policy Action-Masking & Constraint Guard (O(1)):
    - Enforces deterministic MDP action masks under S0-S3 stress regimes.
    - Blocks action proposals violating operational constraints (abnormal cancel/modify rate,
      late-session phase skew, or price-band/margin breaches) and emits a supervisory
      penalization signal for offline RL policy shaping.
    """
    act = (proposed_action or "HOLD").strip().upper()
    reg = (regime or "S3").strip().upper()

    if not all(math.isfinite(v) for v in (q_value_spread, policy_entropy, cancel_modify_rate, late_session_skew_ratio)):
        return RlPolicyVerdict(False, "HOLD", -1.0, "CORRUPTED_RL_STATE_FAIL_CLOSED")

    if band_or_margin_breach:
        return RlPolicyVerdict(False, "HOLD", -1.0, "RL_BAND_OR_MARGIN_CONSTRAINT_VIOLATION")

    if reg in ("S2", "S3") and act in ("BUY", "LONG", "ADD"):
        return RlPolicyVerdict(False, "REDUCE_ONLY", -0.75, f"MDP_REGIME_ACTION_MASK({reg})")

    if reg == "S1" and act == "ADD":
        return RlPolicyVerdict(False, "HOLD", -0.40, "MDP_S1_PYRAMIDING_MASKED")

    if policy_entropy > 0.85 or q_value_spread < 0.02:
        return RlPolicyVerdict(False, "HOLD", -0.30, f"RL_HIGH_POLICY_ENTROPY_BLOCK(H={policy_entropy:.2f})")

    if cancel_modify_rate > max_cancel_modify_rate:
        return RlPolicyVerdict(False, "HOLD", -0.80, f"RL_ABNORMAL_CANCEL_MODIFY_RATE({cancel_modify_rate:.1f}x)")

    if late_session_skew_ratio > max_late_session_skew and act in ("BUY", "SELL", "LONG", "SHORT"):
        return RlPolicyVerdict(False, "HOLD", -0.60, f"RL_LATE_SESSION_SKEW_BLOCK({late_session_skew_ratio:.2f})")

    return RlPolicyVerdict(True, act, 0.0, "RL_POLICY_VERIFIED")
