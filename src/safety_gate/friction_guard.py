from __future__ import annotations
import math

def compute_total_friction_bps(
    commission_bps: float = 1.5,
    spread_bps: float = 2.0,
    slippage_bps: float = 1.0,
) -> float:
    c = max(0.0, float(commission_bps or 0.0))
    s = max(0.0, float(spread_bps or 0.0))
    sl = max(0.0, float(slippage_bps or 0.0))
    if not all(math.isfinite(x) for x in (c, s, sl)):
        return float('inf')
    return round(c + 0.5 * s + sl, 4)

def check_net_edge_above_friction(
    expected_edge_bps: float | None,
    commission_bps: float = 1.5,
    spread_bps: float = 2.0,
    slippage_bps: float = 1.0,
) -> tuple[bool, float, str]:
    total_friction = compute_total_friction_bps(commission_bps, spread_bps, slippage_bps)
    if not math.isfinite(total_friction):
        return False, total_friction, 'BLOCKED_INVALID_FRICTION_INPUT'
    if expected_edge_bps is None:
        return True, total_friction, f'FRICTION_OK({total_friction:.2f}bps)'
    edge = float(expected_edge_bps)
    if not math.isfinite(edge) or edge <= total_friction:
        return (
            False,
            total_friction,
            f'BLOCKED_NEGATIVE_NET_EDGE_FRICTION(edge={edge:.2f}bps<=friction={total_friction:.2f}bps)',
        )
    return True, total_friction, f'NET_EDGE_OK(+{edge - total_friction:.2f}bps)'
