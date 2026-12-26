from __future__ import annotations
import math

CORRELATION_CLUSTER_MAP: dict[str, str] = {
    "BTCUSDT": "HIGH_BETA_DIGITAL",
    "ETHUSDT": "HIGH_BETA_DIGITAL",
    "SOLUSDT": "HIGH_BETA_DIGITAL",
    "VN30": "VN_EQUITY_BETA",
    "VN30F1M": "VN_EQUITY_BETA",
    "E1VFVN30": "VN_EQUITY_BETA",
    "AAPL": "US_TECH_BETA",
    "NVDA": "US_TECH_BETA",
    "PAXGUSDT": "SAFE_HAVEN_GOLD",
    "US10Y": "SOVEREIGN_BOND",
}

def check_portfolio_correlation_concentration(
    symbol: str,
    proposed_size_usd: float,
    equity_usd: float,
    cluster_exposures_usd: dict[str, float] | None = None,
    max_cluster_share: float = 0.40,
    pairwise_corr: float = 0.82,
) -> tuple[bool, float, str]:
    eq = float(equity_usd or 0.0)
    sz = float(proposed_size_usd or 0.0)
    if not math.isfinite(eq) or eq <= 0 or not math.isfinite(sz) or sz < 0:
        return False, 1.0, 'BLOCKED_INVALID_CORRELATION_INPUT'
    sym = (symbol or '').strip().upper()
    cluster = CORRELATION_CLUSTER_MAP.get(sym, f'UNCLUSTERED_{sym}')
    existing = float((cluster_exposures_usd or {}).get(cluster, 0.0))
    new_share = (existing + sz) / eq
    if pairwise_corr >= 0.75 and new_share > max_cluster_share:
        return (
            False,
            round(new_share, 4),
            f'BLOCKED_CORRELATION_CONCENTRATION(cluster={cluster},share={new_share*100:.1f}%>{max_cluster_share*100:.0f}%,corr={pairwise_corr:.2f})',
        )
    return True, round(new_share, 4), f'CORRELATION_OK(cluster={cluster},share={new_share*100:.1f}%)'
