import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SizingDecision:
    approved_usd: float
    kelly_fraction: float
    vol_scale: float
    reason: str


class DynamicVolatilitySizer:
    """100% free stdlib-only volatility-adaptive position sizer (ATR + fractional Kelly)."""

    def __init__(
        self,
        max_risk_per_trade: float = 0.01,
        target_atr_pct: float = 0.02,
        kelly_multiplier: float = 0.25,
        max_allocation_pct: float = 0.25,
    ):
        self.max_risk_per_trade = max(0.001, min(0.05, max_risk_per_trade))
        self.target_atr_pct = max(0.002, target_atr_pct)
        self.kelly_multiplier = max(0.05, min(1.0, kelly_multiplier))
        self.max_allocation_pct = max(0.01, min(1.0, max_allocation_pct))

    def compute_size(
        self,
        equity_usd: float,
        atr_pct: float,
        win_prob: float = 0.55,
        payoff_ratio: float = 1.5,
    ) -> SizingDecision:
        if not (math.isfinite(equity_usd) and equity_usd > 0.0):
            return SizingDecision(0.0, 0.0, 0.0, "INVALID_EQUITY")

        safe_atr = atr_pct if (math.isfinite(atr_pct) and atr_pct > 0.0) else self.target_atr_pct * 2.0
        p = max(0.01, min(0.99, win_prob if math.isfinite(win_prob) else 0.50))
        b = max(0.1, payoff_ratio if (math.isfinite(payoff_ratio) and payoff_ratio > 0.0) else 1.0)

        raw_kelly = (p * b - (1.0 - p)) / b
        if raw_kelly <= 0.0:
            return SizingDecision(0.0, 0.0, 0.0, "NEGATIVE_EDGE_ZERO_SIZE")

        frac_kelly = min(self.max_allocation_pct, raw_kelly * self.kelly_multiplier)
        vol_scale = max(0.15, min(1.25, self.target_atr_pct / safe_atr))
        risk_cap_alloc = min(self.max_allocation_pct, self.max_risk_per_trade / safe_atr)

        final_alloc = min(frac_kelly * vol_scale, risk_cap_alloc, self.max_allocation_pct)
        approved = round(equity_usd * final_alloc, 2)
        return SizingDecision(approved, round(frac_kelly, 4), round(vol_scale, 4), "OK_VOL_KELLY_SIZED")
