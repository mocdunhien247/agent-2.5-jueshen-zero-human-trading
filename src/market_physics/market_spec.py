from dataclasses import dataclass
import math


@dataclass(frozen=True)
class MarketSpec:
    """Market-agnostic physical and institutional specification."""
    venue_name: str
    settlement_days: float       # e.g., 2.5 for VN30 T+2.5, 0.0 for Crypto/Derivatives
    price_band_pct: float        # e.g., 0.07 for +/-7% floor/ceiling, 1.0 for unbounded
    max_order_rate_per_sec: int  # Exchange API rate quota
    tick_size: float
    taker_fee_bps: float
    dynamic_hose_ticks: bool = False

    @property
    def has_settlement_lockup(self) -> bool:
        return self.settlement_days > 0.0

    @property
    def has_price_bands(self) -> bool:
        return self.price_band_pct < 1.0

    def get_tick_size(self, price: float) -> float:
        """Return dynamic HOSE/VN30 tick size (in kVND or VND) or static tick_size."""
        if not self.dynamic_hose_ticks or price <= 0.0:
            return self.tick_size
        # Ho tro ca don vi nghin VND (vd: 25.5) va VND nguyen (vd: 25500)
        if price >= 1000.0:
            if price < 10_000.0:
                return 10.0
            if price < 50_000.0:
                return 50.0
            return 100.0
        if price < 10.0:
            return 0.01
        if price < 50.0:
            return 0.05
        return 0.1

    def round_price(self, price: float, mode: str = "nearest") -> float:
        """Snap a price to the nearest, floor, or ceil valid exchange tick."""
        tick = self.get_tick_size(price)
        if tick <= 0.0:
            return round(price, 4)
        scaled = price / tick
        if mode == "floor":
            ticks = math.floor(scaled + 1e-9)
        elif mode == "ceil":
            ticks = math.ceil(scaled - 1e-9)
        else:
            ticks = round(scaled)
        return round(ticks * tick, 4)

    def is_valid_tick(self, price: float, tol: float = 1e-6) -> bool:
        """Verify whether an order price strictly conforms to exchange tick size."""
        if price <= 0.0:
            return False
        tick = self.get_tick_size(price)
        if tick <= 0.0:
            return True
        rem = abs(price - round(price / tick) * tick)
        return rem <= tol


VN30_SPEC = MarketSpec(
    venue_name="HOSE_VN30",
    settlement_days=2.5,
    price_band_pct=0.07,
    max_order_rate_per_sec=10,
    tick_size=0.1,
    taker_fee_bps=15.0,
    dynamic_hose_ticks=True,
)

CRYPTO_PERP_SPEC = MarketSpec(
    venue_name="CRYPTO_PERP",
    settlement_days=0.0,
    price_band_pct=1.0,
    max_order_rate_per_sec=50,
    tick_size=0.01,
    taker_fee_bps=4.0,
    dynamic_hose_ticks=False,
)
