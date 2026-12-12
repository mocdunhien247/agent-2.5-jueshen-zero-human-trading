from dataclasses import dataclass
from typing import List
from src.safety_gate.pre_action_verifier import SafeActionEnvelope


@dataclass
class PortfolioRiskState:
    active_positions_count: int
    cross_asset_correlation: float   # Average pairwise correlation [0.0, 1.0]
    total_portfolio_drawdown: float  # Aggregated portfolio MaxDD [0.0, 1.0]
    gross_exposure_ratio: float      # Total exposure / NAV [0.0, 1.0]


class ContagionGuard:
    """Blocks portfolio-wide contagion before individual asset orders are evaluated."""

    def __init__(
        self,
        max_correlation_threshold: float = 0.80,
        portfolio_dd_limit: float = 0.05,
        max_gross_exposure: float = 0.85,
    ):
        self.max_correlation_threshold = max_correlation_threshold
        self.portfolio_dd_limit = portfolio_dd_limit
        self.max_gross_exposure = max_gross_exposure

    def enforce_portfolio_bounds(
        self, envelope: SafeActionEnvelope, portfolio: PortfolioRiskState
    ) -> SafeActionEnvelope:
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

        scaled_cap = round(envelope.max_position_usd * min(1.0, remaining_exposure_ratio / 0.25), 2)
        return SafeActionEnvelope(
            allowed_actions=envelope.allowed_actions,
            max_position_usd=scaled_cap,
            lock_reason=envelope.lock_reason,
            latency_ms=envelope.latency_ms,
        )
