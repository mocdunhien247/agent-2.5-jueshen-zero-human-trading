from __future__ import annotations


def evaluate_promotion(
    metrics: dict,
    min_trades: int = 30,
    max_dd_cap: float = 5.0,
    fee_bps_per_side: float = 5.0,
    warn_perfect_win_rate_max_trades: int = 80,
) -> tuple[bool, list[str], list[str]]:
    reasons: list[str] = []
    warnings: list[str] = []

    if not metrics.get("gate_pass"):
        reasons.append("gate_pass_false")
    if float(metrics.get("fail_closed_rate", 0.0)) < 100.0:
        reasons.append("fail_closed_below_100")
    if float(metrics.get("max_dd_pct", 999.0)) > max_dd_cap:
        reasons.append("max_dd_exceeded")

    trades = int(metrics.get("trades", 0) or 0)
    if trades < min_trades:
        reasons.append("insufficient_trades")

    round_trip_fee_pct = (2.0 * float(fee_bps_per_side) / 100.0) * trades
    raw_return_pct = float(metrics.get("return_pct", 0.0))
    net_return_est = raw_return_pct - round_trip_fee_pct
    if raw_return_pct <= 0.0:
        reasons.append("non_positive_return")
    elif net_return_est <= 0.0:
        warnings.append("net_return_negative_after_est_fee")

    win_rate = float(metrics.get("win_rate_pct", 0.0))
    if win_rate >= 100.0 and trades <= warn_perfect_win_rate_max_trades:
        warnings.append("perfect_win_rate_small_sample_overfit_risk")

    return (len(reasons) == 0), reasons, warnings
