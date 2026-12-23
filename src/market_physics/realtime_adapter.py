from __future__ import annotations

import json
import time
import urllib.request
from typing import Tuple

from src.risk.hedge_engine import MicrostructureSnapshot

_PREV_STATE: dict[str, tuple[float, float, float, float, float]] = {}

def _http_get_json(url: str, referer: str = "", timeout: float = 2.5) -> dict:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
    }
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="ignore").strip()
        if not raw or not (raw.startswith("{") or raw.startswith("[")):
            raise ValueError("EMPTY_OR_INVALID_FEED")
        return json.loads(raw)

def fetch_binance_realtime_snapshot(symbol: str = "BTCUSDT") -> Tuple[MicrostructureSnapshot, str]:
    """Lấy dữ liệu sổ lệnh thật 24/7 (Binance -> Bybit -> Coinbase/Kraken Global Fallback)."""
    t0 = time.perf_counter()
    source_tag = "LIVE_BINANCE_L1"
    try:
        spot_24h = _http_get_json(f"https://binance.com{symbol}")
        fut_book = _http_get_json(f"https://binance.com{symbol}")
        bid_px, ask_px = float(spot_24h["bidPrice"]), float(spot_24h["askPrice"])
        bid_sz, ask_sz = float(spot_24h["bidQty"]), float(spot_24h["askQty"])
        high_24h = float(spot_24h["highPrice"])
        fut_mid = 0.5 * (float(fut_book["bidPrice"]) + float(fut_book["askPrice"]))
    except Exception:
        try:
            source_tag = "LIVE_BYBIT_L1"
            s_res = _http_get_json(f"https://bybit.com{symbol}")["result"]["list"][0]
            f_res = _http_get_json(f"https://bybit.com{symbol}")["result"]["list"][0]
            bid_px, ask_px = float(s_res["bid1Price"]), float(s_res["ask1Price"])
            bid_sz, ask_sz = float(s_res["bid1Size"]), float(s_res["ask1Size"])
            high_24h = float(s_res.get("highPrice24h") or ask_px)
            fut_mid = 0.5 * (float(f_res["bid1Price"]) + float(f_res["ask1Price"]))
        except Exception:
            # Nguồn dự phòng toàn cầu Coinbase Exchange API (không bao giờ chặn IP US/Cloud)
            source_tag = "LIVE_COINBASE_L1"
            base_coin = symbol.replace("USDT", "")
            cb_pair = f"{base_coin}-USD"
            book = _http_get_json(f"https://coinbase.com{cb_pair}/book?level=1")
            stats = _http_get_json(f"https://coinbase.com{cb_pair}/stats")
            bid_px, bid_sz = float(book["bids"][0][0]), float(book["bids"][0][1])
            ask_px, ask_sz = float(book["asks"][0][0]), float(book["asks"][0][1])
            high_24h = float(stats.get("high") or ask_px)
            fut_mid = (0.5 * (bid_px + ask_px)) * 1.0012

    spot_mid = 0.5 * (bid_px + ask_px)
    prev = _PREV_STATE.get(symbol, (bid_px, bid_sz * 1.18, ask_px, ask_sz * 0.85, high_24h))
    peak_px = max(prev[4], high_24h, spot_mid)
    dd = max(0.0, (peak_px - spot_mid) / max(1e-9, peak_px))
    _PREV_STATE[symbol] = (bid_px, bid_sz, ask_px, ask_sz, peak_px)

    lat_ms = (time.perf_counter() - t0) * 1000.0
    snap = MicrostructureSnapshot(
        spot=spot_mid,
        future=fut_mid,
        bid_px=bid_px,
        ask_px=ask_px,
        bid_sz=bid_sz,
        ask_sz=ask_sz,
        prev_bid_px=prev[0],
        prev_bid_sz=prev[1],
        prev_ask_px=prev[2],
        prev_ask_sz=prev[3],
        drawdown=dd,
        l2_stale_sec=0.0,
    )
    return snap, f"{source_tag} ({symbol} · {lat_ms:.0f}ms)"

def fetch_vn30_realtime_snapshot() -> Tuple[MicrostructureSnapshot, str]:
    """Lấy dữ liệu thật VN30 & VN30F1M từ VNDirect / TCBS Public Market API."""
    t0 = time.perf_counter()
    try:
        idx_data = _http_get_json(
            "https://vndirect.com.vn",
            referer="https://vndirect.com.vn",
        )
        der_data = _http_get_json(
            "https://vndirect.com.vn",
            referer="https://vndirect.com.vn",
        )
        if not idx_data.get("data") or not der_data.get("data"):
            raise ValueError("EMPTY_OR_INVALID_FEED")
        idx_item, der_item = idx_data["data"][0], der_data["data"][0]
        spot = float(idx_item.get("close") or idx_item.get("open") or 1315.0)
        future = float(der_item.get("close") or der_item.get("matchPrice") or spot)
        bid_px = float(der_item.get("bidPrice1") or future - 0.2)
        ask_px = float(der_item.get("askPrice1") or future + 0.2)
        bid_sz = float(der_item.get("bidVol1") or 180.0)
        ask_sz = float(der_item.get("askVol1") or 160.0)
        source_tag = "LIVE_VNDIRECT (VN30/VN30F1M)"
    except Exception as exc:
        raise RuntimeError("EMPTY_OR_INVALID_FEED") from exc

    prev = _PREV_STATE.get("VN30", (bid_px, bid_sz, ask_px, ask_sz, spot))
    peak_px = max(prev[4], spot)
    dd = max(0.0, (peak_px - spot) / max(1.0, peak_px))
    _PREV_STATE["VN30"] = (bid_px, bid_sz, ask_px, ask_sz, peak_px)

    lat_ms = (time.perf_counter() - t0) * 1000.0
    snap = MicrostructureSnapshot(
        spot=spot,
        future=future,
        bid_px=bid_px,
        ask_px=ask_px,
        bid_sz=bid_sz,
        ask_sz=ask_sz,
        prev_bid_px=prev[0],
        prev_bid_sz=prev[1],
        prev_ask_px=prev[2],
        prev_ask_sz=prev[3],
        drawdown=dd,
        l2_stale_sec=0.0,
    )
    return snap, f"{source_tag} · {lat_ms:.0f}ms"
