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
    if report.purged_embargo_bars < min_embargo_bars:
        return StrategyCertificationVerdict(False, 0.0, f"LOOKAHEAD_RISK_INSUFFICIENT_EMBARGO({report.purged_embargo_bars}<{min_embargo_bars})", "")
    if report.oos_trades_count < 30:
        return StrategyCertificationVerdict(False, 0.0, f"INSUFFICIENT_OOS_SAMPLE({report.oos_trades_count}<30)", "")
    if not math.isfinite(report.max_drawdown_pct) or report.max_drawdown_pct > max_allowed_dd:
        return StrategyCertificationVerdict(False, 0.0, f"EXCESSIVE_OOS_DRAWDOWN({report.max_drawdown_pct:.2f})", "")
    if report.is_sharpe > 0.0:
        degradation = (report.is_sharpe - report.oos_sharpe) / report.is_sharpe
        if degradation > max_degradation_ratio:
            return StrategyCertificationVerdict(False, 0.0, f"OVERFIT_IS_OOS_DEGRADATION({degradation:.2f}>{max_degradation_ratio:.2f})", "")

    dsr = compute_deflated_sharpe(report.oos_sharpe, report.num_trials, report.oos_trades_count)
    if dsr < min_deflated_sharpe:
        return StrategyCertificationVerdict(False, dsr, f"FAILED_DEFLATED_SHARPE({dsr:.2f}<{min_deflated_sharpe:.2f})", "")

    cert_payload = {
        "strategy_id": report.strategy_id,
        "deflated_sharpe": dsr,
        "oos_sharpe": report.oos_sharpe,
        "embargo_bars": report.purged_embargo_bars,
    }
    cert_hash = hashlib.sha256(json.dumps(cert_payload, sort_keys=True).encode("utf-8")).hexdigest()
    return StrategyCertificationVerdict(True, dsr, "CERTIFIED_PURGED_WALK_FORWARD", cert_hash)
