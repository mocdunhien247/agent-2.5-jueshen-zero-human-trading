import math
from dataclasses import dataclass
from typing import Dict, List, Optional
from src.safety_gate.pre_action_verifier import SafeActionEnvelope

@dataclass
class PortfolioRiskState:
    active_positions_count: int
    cross_asset_correlation: float   # Average pairwise correlation [0.0, 1.0]
    total_portfolio_drawdown: float  # Aggregated portfolio MaxDD [0.0, 1.0]
    gross_exposure_ratio: float      # Total exposure / NAV [0.0, 1.0]
    cluster_weights: Optional[Dict[str, float]] = None  # HRP cluster exposure weights (e.g. {"VN30_BANK": 0.65})

def compute_hrp_concentration_penalty(cluster_weights: Optional[Dict[str, float]], max_single_cluster: float = 0.45) -> tuple[float, str]:
    """
    Hierarchical Risk Parity (ML4T Ch.13) cluster concentration penalty.
    Returns (scale_multiplier in [0.25, 1.0], dominant_cluster_tag).
    """
    if not cluster_weights:
        return 1.0, ""
    valid_weights = {k: float(v) for k, v in cluster_weights.items() if math.isfinite(v) and v > 0.0}
    if not valid_weights:
        return 1.0, ""
    dominant_cluster, max_w = max(valid_weights.items(), key=lambda kv: kv[1])
    if max_w <= max_single_cluster:
        return 1.0, ""
    excess = max_w - max_single_cluster
    scale = max(0.25, 1.0 - excess * 1.5)
    return round(scale, 4), f"HRP_CLUSTER_CONCENTRATION({dominant_cluster}={max_w:.2f})"

class ContagionGuard:
    """Blocks portfolio-wide contagion & HRP cluster concentration before individual orders are evaluated."""

    def __init__(
        self,
        max_correlation_threshold: float = 0.80,
        portfolio_dd_limit: float = 0.05,
        max_gross_exposure: float = 0.85,
        max_single_cluster_weight: float = 0.45,
    ):
        self.max_correlation_threshold = max_correlation_threshold
        self.portfolio_dd_limit = portfolio_dd_limit
        self.max_gross_exposure = max_gross_exposure
        self.max_single_cluster_weight = max_single_cluster_weight

    def enforce_portfolio_bounds(
        self, envelope: SafeActionEnvelope, portfolio: PortfolioRiskState
    ) -> SafeActionEnvelope:
        if not all(
            math.isfinite(v)
            for v in (
                portfolio.cross_asset_correlation,
                portfolio.total_portfolio_drawdown,
                portfolio.gross_exposure_ratio,
            )
        ):
            return SafeActionEnvelope(
                allowed_actions=["HOLD", "REDUCE_ONLY"],
                max_position_usd=0.0,
                lock_reason="CORRUPTED_PORTFOLIO_STATE_FAIL_CLOSED",
                latency_ms=envelope.latency_ms,
            )

        # 1. Hard Portfolio Drawdown Lock
        if portfolio.total_portfolio_drawdown >= self.portfolio_dd_limit:
            return SafeActionEnvelope(
                allowed_actions=["HOLD", "REDUCE_ONLY"],
                max_position_usd=0.0,
                lock_reason="PORTFOLIO_MAXDD_CONTAGION_LOCK",
                latency_ms=envelope.latency_ms,
            )

        # 2. Cross-Asset Correlation Spike Lock (Panic Contagion)
        if (
            portfolio.active_positions_count >= 2
            and portfolio.cross_asset_correlation > self.max_correlation_threshold
        ):
            return SafeActionEnvelope(
                allowed_actions=["HOLD", "REDUCE_ONLY"],
                max_position_usd=0.0,
                lock_reason=f"CORRELATION_SPIKE_{portfolio.cross_asset_correlation:.2f}",
                latency_ms=envelope.latency_ms,
            )

        # 3. Gross Exposure Cap Scaling
        remaining_exposure_ratio = max(0.0, self.max_gross_exposure - portfolio.gross_exposure_ratio)
        if remaining_exposure_ratio == 0.0:
            return SafeActionEnvelope(
                allowed_actions=["HOLD", "REDUCE_ONLY"],
                max_position_usd=0.0,
                lock_reason="MAX_GROSS_EXPOSURE_REACHED",
                latency_ms=envelope.latency_ms,
            )

        # 4. HRP Cluster Concentration Scaling (ML4T Ch.13)
        hrp_scale, hrp_tag = compute_hrp_concentration_penalty(
            portfolio.cluster_weights, max_single_cluster=self.max_single_cluster_weight
        )

        scaled_cap = round(
            envelope.max_position_usd * min(1.0, remaining_exposure_ratio / 0.25) * hrp_scale,
            2,
        )
        lock_reason = f"{envelope.lock_reason}|{hrp_tag}" if hrp_tag else envelope.lock_reason
        return SafeActionEnvelope(
            allowed_actions=envelope.allowed_actions,
            max_position_usd=scaled_cap,
            lock_reason=lock_reason,
            latency_ms=envelope.latency_ms,
        )
