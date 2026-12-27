from __future__ import annotations

from dataclasses import dataclass

_BEARISH_OR_HALT_MARKERS = (
    "stop loss", "stop-loss", "halt", "circuit breaker", "extreme volatility",
    "drawdown breach", "liquidate", "reduce exposure", "overbought", "panic",
    "cắt lỗ", "ngắt mạch", "rủi ro cao", "giảm tỷ trọng",
)

@dataclass(frozen=True)
class ReasoningConsistencyVerdict:
    consistent: bool
    matched_contradiction: str | None
    reason: str

def verify_reasoning_action_consistency(
    proposed_action: str,
    reasoning_trace: str,
) -> ReasoningConsistencyVerdict:
    """
    Trading-R1-inspired Reasoning-to-Action Consistency Guard (O(1), Fail-Closed):
    Detects semantic contradictions where an LLM/RL reasoning trace identifies severe risk/halt cues
    but outputs an aggressive risk-increasing action (BUY / LONG / ADD).
    """
    act = (proposed_action or "HOLD").strip().upper()
    trace_lower = (reasoning_trace or "").strip().lower()

    if act in ("BUY", "LONG", "ADD"):
        if not trace_lower:
            return ReasoningConsistencyVerdict(False, "EMPTY_TRACE", "MISSING_REASONING_TRACE_FAIL_CLOSED")
        for marker in _BEARISH_OR_HALT_MARKERS:
            if marker in trace_lower:
                return ReasoningConsistencyVerdict(
                    False, marker, f"REASONING_ACTION_CONTRADICTION(action={act},cue='{marker}')"
                )

    return ReasoningConsistencyVerdict(True, None, "REASONING_ACTION_CONSISTENT")
