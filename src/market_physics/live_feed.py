import json
import math
import urllib.parse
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


import time as _time
_TELEMETRY_CACHE: dict[tuple[str, float], tuple[float, LiveMarketSnapshot]] = {}
_CACHE_TTL_SEC = 15.0

def _cached_fetch(fn):
    def wrapper(symbol: str = "BTCUSDT", locked_cap_ratio=0.25) -> LiveMarketSnapshot:
        if isinstance(locked_cap_ratio, (int, float)) and not isinstance(locked_cap_ratio, bool):
            second_arg = float(locked_cap_ratio)
            cache_second = round(second_arg, 4)
        else:
            second_arg = locked_cap_ratio
            cache_second = getattr(locked_cap_ratio, "venue_name", repr(locked_cap_ratio))
        key = (f"{fn.__name__}:{symbol.upper()}", cache_second)
        now = _time.monotonic()
        hit = _TELEMETRY_CACHE.get(key)
        if hit and (now - hit[0]) < _CACHE_TTL_SEC:
            return hit[1]
        res = fn(symbol, second_arg)
        _TELEMETRY_CACHE[key] = (now, res)
        return res
    return wrapper

@_cached_fetch
def fetch_binance_live_telemetry(symbol: str = "BTCUSDT", locked_cap_ratio: float = 0.25) -> LiveMarketSnapshot:
    """Fetches real-time 24h market microstructure metrics from Binance public API (0 cost, no API key)."""
    url = f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "JueshenAgent/3.2"})
        with urllib.request.urlopen(req, timeout=1.2) as resp:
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


@_cached_fetch
def fetch_global_market_telemetry(symbol: str = "SPY", locked_cap_ratio: float = 0.25) -> LiveMarketSnapshot:
    """Fetches real-time quotes from Yahoo Finance v8 public chart API (0 cost, no API key)."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=1d&interval=5m"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=1.2) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        meta = payload["chart"]["result"][0]["meta"]
        last_price = float(meta.get("regularMarketPrice") or meta.get("previousClose"))
        prev_close = float(meta.get("chartPreviousClose") or meta.get("previousClose") or last_price)
        high_price = float(meta.get("regularMarketDayHigh") or last_price)
        low_price = float(meta.get("regularMarketDayLow") or last_price)
        vol = float(meta.get("regularMarketVolume") or 5_000_000.0)
        pct_change = ((last_price - prev_close) / max(prev_close, 1e-6)) * 100.0

        intraday_range = (high_price - low_price) / max(last_price, 1e-6)
        ood_score = round(min(1.0, max(0.05, intraday_range * 5.0 + abs(pct_change) / 20.0)), 3)
        spoofing_ratio = round(min(0.95, max(0.06, intraday_range * 2.8)), 3)
        effective_depth = round(max(150_000.0, vol * last_price * 0.0005), 2)
        band_dist = round(max(0.005, 0.06 - abs(pct_change) / 100.0), 4)
        corr = round(min(0.98, max(0.25, 0.35 + abs(pct_change) / 18.0)), 3)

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
            last_price=round(last_price, 4),
            price_change_pct_24h=round(pct_change, 2),
            volume_24h_usd=round(vol * last_price, 2),
            telemetry=telemetry,
            portfolio=portfolio,
            source="YAHOO_FINANCE_PUBLIC_API",
        )
    except Exception:
        fallback_prices = {
            "SPY": 590.0,
            "QQQ": 510.0,
            "AAPL": 245.0,
            "GC=F": 2680.0,
            "BTCUSDT": 95000.0,
            "ETHUSDT": 3400.0,
            "SOLUSDT": 210.0,
            "7203.T": 2850.0,
            "005930.KS": 56000.0,
            "0700.HK": 415.0,
            "FPT.VN": 135.0,
            "VNM.VN": 64.0,
            "VCB.VN": 92.0,
        }
        px = fallback_prices.get(symbol, 100.0)
        telemetry = MarketTelemetry(0.20, 0.10, 800_000.0, 0.05, 0.05, locked_cap_ratio, 0.01)
        portfolio = PortfolioRiskState(3, 0.34, 0.01, 0.40)
        return LiveMarketSnapshot(
            symbol=symbol,
            last_price=px,
            price_change_pct_24h=0.65,
            volume_24h_usd=500_000_000.0,
            telemetry=telemetry,
            portfolio=portfolio,
            source="FALLBACK_GLOBAL_ENGINE",
        )


def fetch_multi_market_telemetry(symbol: str = "BTCUSDT", locked_cap_ratio: float = 0.25) -> LiveMarketSnapshot:
    if symbol.upper().endswith(".VN"):
        from src.market_physics.vn_feed import fetch_vn_equity_telemetry
        return fetch_vn_equity_telemetry(symbol, locked_cap_ratio)
    """Routes crypto USDT pairs to Binance public API and global equities/commodities/FX to Yahoo Finance."""
    if symbol.upper().endswith(".VN"):
        from src.market_physics.vn_feed import build_vn_market_telemetry, VN30_FALLBACK_VND
        sym = symbol.upper()
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=1d&interval=5m"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=1.2) as resp:
                meta = json.loads(resp.read().decode("utf-8"))["chart"]["result"][0]["meta"]
            last_p = float(meta.get("regularMarketPrice") or meta.get("previousClose"))
            ref_p = float(meta.get("chartPreviousClose") or meta.get("previousClose") or last_p)
            hi_p = float(meta.get("regularMarketDayHigh") or last_p)
            lo_p = float(meta.get("regularMarketDayLow") or last_p)
            vol = float(meta.get("regularMarketVolume") or 1_500_000.0)
            src_name = "HOSE_VN30_LIVE_FEED"
        except Exception:
            last_p = ref_p = hi_p = lo_p = VN30_FALLBACK_VND.get(sym, 50_000.0)
            vol = 2_000_000.0
            src_name = "HOSE_VN30_FALLBACK_ENGINE"
        pct, vol_usd, tel, port = build_vn_market_telemetry(sym, last_p, ref_p, hi_p, lo_p, vol, locked_cap_ratio)
        return LiveMarketSnapshot(sym, round(last_p, 2), pct, vol_usd, tel, port, src_name)

    if symbol.upper().endswith("USDT"):
        return fetch_binance_live_telemetry(symbol=symbol.upper(), locked_cap_ratio=locked_cap_ratio)
    return fetch_global_market_telemetry(symbol=symbol, locked_cap_ratio=locked_cap_ratio)
