from __future__ import annotations

import math
from typing import Dict

def compute_risk_feature_attribution(
    ood_score: float,
    spoofing_ratio: float,
    locked_capital_ratio: float,
    drawdown_pct: float,
    posterior_uq: float = 0.0,
    tau_ood: float = 0.70,
    tau_spoof: float = 0.65,
    max_locked: float = 0.75,
    max_dd: float = 0.05,
) -> Dict[str, float]:
    """ML4T Ch.12 Deterministic Shapley-style Risk Attribution (O(1))."""
    raw_scores = {
        "ood_regime_shift": max(0.0, ood_score / max(1e-6, tau_ood)) if math.isfinite(ood_score) else 1.0,
        "microstructure_spoofing": max(0.0, spoofing_ratio / max(1e-6, tau_spoof)) if math.isfinite(spoofing_ratio) else 1.0,
        "t25_capital_lockup": max(0.0, locked_capital_ratio / max(1e-6, max_locked)) if math.isfinite(locked_capital_ratio) else 1.0,
        "portfolio_drawdown": max(0.0, drawdown_pct / max(1e-6, max_dd)) if math.isfinite(drawdown_pct) else 1.0,
        "bayesian_posterior_uq": max(0.0, posterior_uq / 0.70) if math.isfinite(posterior_uq) else 1.0,
    }
    total = sum(raw_scores.values())
    if total <= 1e-9:
        return {k: 0.0 for k in raw_scores}
    return {k: round((v / total) * 100.0, 2) for k, v in raw_scores.items()}
