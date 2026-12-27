from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence
from src.ai_policy.rl_action_shield import RlPolicyVerdict, shield_rl_agent_action
from src.audit.causality_guard import verify_strict_causality

@dataclass(frozen=True)
class FinRlPnpStepResult:
    execution_mode: str
    accepted: bool
    effective_action: str
    supervisory_reward_penalty: float
    reason: str

def evaluate_finrl_pnp_step(
    framework_name: str,
    raw_action_scalar: float,
    regime: str,
    decision_as_of_ms: float,
    state_timestamps_ms: Sequence[float],
    q_value_spread: float = 0.15,
    policy_entropy: float = 0.20,
    cancel_modify_rate: float = 1.0,
) -> FinRlPnpStepResult:
    """
    FinRL-Meta Plug-and-Play (PnP) Containment Adapter for ElegantRL / SB3 / RLlib agents:
    1. Verifies strict causality on the observation state vector (no future leakage).
    2. Maps continuous DRL action [-1.0, +1.0] into discrete order intent.
    3. Applies deterministic S0-S3 MDP action-masking shield under PAPER_ONLY lock.
    """
    causality = verify_strict_causality(decision_as_of_ms, state_timestamps_ms)
    if not causality.causal_valid:
        return FinRlPnpStepResult("PAPER_ONLY", False, "HOLD", -1.0, f"[{framework_name}]{causality.reason}")

    if raw_action_scalar >= 0.25:
        discrete_act = "BUY"
    elif raw_action_scalar <= -0.25:
        discrete_act = "SELL"
    else:
        discrete_act = "HOLD"

    verdict: RlPolicyVerdict = shield_rl_agent_action(
        proposed_action=discrete_act,
        regime=regime,
        q_value_spread=q_value_spread,
        policy_entropy=policy_entropy,
        cancel_modify_rate=cancel_modify_rate,
    )
    return FinRlPnpStepResult(
        execution_mode="PAPER_ONLY",
        accepted=verdict.allowed,
        effective_action=verdict.masked_action,
        supervisory_reward_penalty=verdict.supervisory_penalty_signal,
        reason=f"[{framework_name}]{verdict.reason}",
    )
