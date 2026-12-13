import json
import math
import urllib.request
from dataclasses import dataclass
from typing import Tuple
from src.safety_gate.pre_action_verifier import MarketTelemetry
from src.safety_gate.contagion_guard import PortfolioRiskState


@dataclass
class LiveMarketSnapshot:
    symbol: str
    last_price: float
    price_change_pct_24h: float
    volume_24h_usd: float
    telemetry: MarketTelemetry
    portfolio: PortfolioRiskState
    source: str


def fetch_binance_live_telemetry(symbol: str = "BTCUSDT", locked_cap_ratio: float = 0.25) -> LiveMarketSnapshot:
    """Fetches real-time 24h market microstructure metrics from Binance public API (0 cost, no API key)."""
    url = f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "JueshenAgent/3.2"})
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        last_price = float(data["lastPrice"])
        high_price = float(data["highPrice"])
        low_price = float(data["lowPrice"])
        quote_vol = float(data["quoteVolume"])
        pct_change = float(data["priceChangePercent"])

        intraday_range = (high_price - low_price) / max(last_price, 1e-6)
        ood_score = round(min(1.0, max(0.05, intraday_range * 5.5 + abs(pct_change) / 25.0)), 3)
        spoofing_ratio = round(min(0.95, max(0.08, intraday_range * 3.2)), 3)
        effective_depth = round(max(100_000.0, quote_vol * 0.0015), 2)
        band_dist = round(max(0.005, 0.07 - abs(pct_change) / 100.0), 4)
        corr = round(min(0.98, max(0.25, 0.35 + abs(pct_change) / 20.0)), 3)

        telemetry = MarketTelemetry(
            ood_score=ood_score,
            spoofing_ratio=spoofing_ratio,
            effective_depth_usd=effective_depth,
            up_band_distance=band_dist,
            down_band_distance=band_dist,
            locked_capital_ratio=locked_cap_ratio,
            recent_drawdown=round(max(0.0, -pct_change / 200.0), 4),
        )
        portfolio = PortfolioRiskState(
            active_positions_count=3,
            cross_asset_correlation=corr,
            total_portfolio_drawdown=round(max(0.0, -pct_change / 250.0), 4),
            gross_exposure_ratio=0.45,
        )
        return LiveMarketSnapshot(
            symbol=symbol,
            last_price=last_price,
            price_change_pct_24h=round(pct_change, 2),
            volume_24h_usd=round(quote_vol, 2),
            telemetry=telemetry,
            portfolio=portfolio,
            source="BINANCE_LIVE_PUBLIC_API",
        )
    except Exception:
        # Fallback deterministic telemetry if network restricted
        telemetry = MarketTelemetry(0.24, 0.14, 750_000.0, 0.05, 0.05, locked_cap_ratio, 0.01)
        portfolio = PortfolioRiskState(3, 0.38, 0.01, 0.42)
        return LiveMarketSnapshot(
            symbol=symbol,
            last_price=95000.0,
            price_change_pct_24h=1.25,
            volume_24h_usd=1_200_000_000.0,
            telemetry=telemetry,
            portfolio=portfolio,
            source="FALLBACK_TELEMETRY_ENGINE",
        )
