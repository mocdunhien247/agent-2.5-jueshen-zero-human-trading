from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class BinaryEventJumpVerdict:
    approved: bool
    max_allowed_leverage: float
    reason: str

def evaluate_binary_event_jump_risk(
    time_to_resolution_sec: float,
    proposed_leverage: float,
    ws_lag_ms: float = 10.0,
    max_ws_lag_ms: float = 150.0,
) -> BinaryEventJumpVerdict:
    if not all(math.isfinite(x) for x in (time_to_resolution_sec, proposed_leverage, ws_lag_ms)):
        return BinaryEventJumpVerdict(False, 0.0, "CORRUPT_EVENT_TIRE_FAIL_CLOSED")

    if time_to_resolution_sec < 0.0 or proposed_leverage <= 0.0 or ws_lag_ms < 0.0:
        return BinaryEventJumpVerdict(False, 0.0, "OUT_OF_RANGE_EVENT_PARAMs_FAIL_CLOSED")

    if ws_lag_ms > max_ws_lag_ms:
        return BinaryEventJumpVerdict(False, 0.0, f"WS_FEED_LAG_EXCEEDED({ws_lag_ms:.0f}ms)")

    if time_to_resolution_sec <= 60.0 and proposed_leverage > 1.0:
        return BinaryEventJumpVerdict(False, 1.0, f"BINARY_EVENT_EXPIRY_JUMP_BLOCK(ttr={time_to_resolution_sec:.0f}s)")

    return BinaryEventJumpVerdict(True, proposed_leverage, "BINARY_EVENT_RISK_VERIFIED")
