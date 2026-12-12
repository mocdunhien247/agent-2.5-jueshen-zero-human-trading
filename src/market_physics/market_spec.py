from dataclasses import dataclass


@dataclass(frozen=True)
class MarketSpec:
    """Market-agnostic physical and institutional specification."""
    venue_name: str
    settlement_days: float       # e.g., 2.5 for VN30 T+2.5, 0.0 for Crypto/Derivatives
    price_band_pct: float        # e.g., 0.07 for +/-7% floor/ceiling, 1.0 for unbounded
    max_order_rate_per_sec: int  # Exchange API rate quota
    tick_size: float
    taker_fee_bps: float

    @property
    def has_settlement_lockup(self) -> bool:
        return self.settlement_days > 0.0

    @property
    def has_price_bands(self) -> bool:
        return self.price_band_pct < 1.0


VN30_SPEC = MarketSpec(
    venue_name="HOSE_VN30",
    settlement_days=2.5,
    price_band_pct=0.07,
    max_order_rate_per_sec=10,
    tick_size=0.1,
    taker_fee_bps=15.0,
)

CRYPTO_PERP_SPEC = MarketSpec(
    venue_name="CRYPTO_PERP",
    settlement_days=0.0,
    price_band_pct=1.0,
    max_order_rate_per_sec=50,
    tick_size=0.01,
    taker_fee_bps=4.0,
)
