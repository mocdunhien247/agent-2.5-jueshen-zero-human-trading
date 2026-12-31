from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class StrategyBacktestReport:
    strategy_id: str
    is_sharpe: float
    oos_sharpe: float
    num_trials: int
    purged_embargo_bars: int
    oos_trades_count: int
    max_drawdown_pct: float

@dataclass(frozen=True)
class StrategyCertificationVerdict:
    certified: bool
    deflated_sharpe: float
    reason: str
    certificate_hash_sha256: str

def compute_deflated_sharpe(oos_sharpe: float, num_trials: int, oos_trades: int) -> float:
    """
    Penalizes Out-of-Sample Sharpe Ratio for multiple-testing bias (ML4T Ch.08 / Bailey & Lopez de Prado).
    """
    if not all(math.isfinite(x) for x in (oos_sharpe, float(num_trials), float(oos_trades))):
        return -999.0
    if oos_trades < 30 or num_trials < 1:
        return -999.0
    trial_penalty = math.sqrt(2.0 * math.log(max(1, num_trials)) / max(1, oos_trades))
    return round(oos_sharpe - trial_penalty, 4)

def certify_external_strategy(
    report: StrategyBacktestReport,
    min_deflated_sharpe: float = 0.75,
    max_degradation_ratio: float = 0.45,
    min_embargo_bars: int = 5,
    max_allowed_dd: float = 0.15,
) -> StrategyCertificationVerdict:
    """Deterministic admission gate preventing overfit / look-ahead biased AI agents from onboarding."""
    if not math.isfinite(max_allowed_dd) or max_allowed_dd < 0.0:
        return StrategyCertificationVerdict(False, 0.0, "INVALID_MAX_ALLOWED_DD", "")
    if not math.isfinite(max_degradation_ratio) or max_degradation_ratio < 0.0:
        return StrategyCertificationVerdict(False, 0.0, "INVALID_MAX_DEGRADATION_RATIO", "")
    if not math.isfinite(min_deflated_sharpe):
        return StrategyCertificationVerdict(False, 0.0, "INVALID_MIN_DEFLATED_SHARPE", "")

    if report.purged_embargo_bars < min_embargo_bars:
        return StrategyCertificationVerdict(
            False, 0.0, f"LOOKAHEAD_RISK_INSUFFICIENT_EMBARGO({report.purged_embargo_bars}<{min_embargo_bars})", ""
        )
    if report.oos_trades_count < 30:
        return StrategyCertificationVerdict(
            False, 0.0, f"INSUFFICIENT_OOS_SAMPLE({report.oos_trades_count}<30)", ""
        )
    if not math.isfinite(report.max_drawdown_pct) or report.max_drawdown_pct > max_allowed_dd:
        return StrategyCertificationVerdict(
            False, 0.0, f"EXCESSIVE_OOS_DRAWDOWN({report.max_drawdown_pct:.2f})", ""
        )

    if math.isfinite(report.is_sharpe) and report.is_sharpe > 0.0 and math.isfinite(report.oos_sharpe):
        degradation = (report.is_sharpe - report.oos_sharpe) / report.is_sharpe
        if not math.isfinite(degradation) or degradation > max_degradation_ratio:
            return StrategyCertificationVerdict(
                False, 0.0, f"OVERFIT_IS_OOS_DEGRADATION({degradation:.2f}>{max_degradation_ratio:.2f})", ""
            )

    if not math.isfinite(report.oos_sharpe):
        return StrategyCertificationVerdict(False, 0.0, "INVALID_OOS_SHARPE", "")

    dsr = compute_deflated_sharpe(report.oos_sharpe, report.num_trials, report.oos_trades_count)
    if not math.isfinite(dsr) or dsr < min_deflated_sharpe:
        return StrategyCertificationVerdict(
            False, dsr if math.isfinite(dsr) else 0.0, f"FAILED_DEFLATED_SHARPE({dsr:.2f}<{min_deflated_sharpe:.2f})", ""
        )

    payload = json.dumps(
        {
            "strategy_id": getattr(report, "strategy_id", ""),
            "is_sharpe": float(report.is_sharpe),
            "oos_sharpe": float(report.oos_sharpe),
            "num_trials": int(report.num_trials),
            "purged_embargo_bars": int(report.purged_embargo_bars),
            "oos_trades_count": int(report.oos_trades_count),
            "max_drawdown_pct": float(report.max_drawdown_pct),
            "dsr": float(dsr),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    cert_hash = hashlib.sha256(payload).hexdigest()
    return StrategyCertificationVerdict(True, dsr, "CERTIFIED_PURGED_WALK_FORWARD", cert_hash)
