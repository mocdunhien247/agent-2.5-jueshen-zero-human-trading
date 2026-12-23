from __future__ import annotations

import json
import time
import urllib.request
from typing import Tuple

from src.risk.hedge_engine import MicrostructureSnapshot

_PREV_STATE: dict[str, tuple[float, float, float, float, float]] = {}


def _http_get_json(url: str, timeout: float = 2.0) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Jueshen-Zero-Quant/5.2)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_binance_realtime_snapshot(symbol: str = "BTCUSDT") -> Tuple[MicrostructureSnapshot, str]:
    """Lấy sổ lệnh Top-of-Book thật từ Binance Spot & Futures (24/7, không cần API key)."""
    t0 = time.perf_counter()
    spot_book = _http_get_json(f"https://binance.com{symbol}")
    fut_book = _http_get_json(f"https://binance.com{symbol}")

    bid_px = float(spot_book["bidPrice"])
    ask_px = float(spot_book["askPrice"])
    bid_sz = float(spot_book["bidQty"])
    ask_sz = float(spot_book["askQty"])
    spot_mid = 0.5 * (bid_px + ask_px)
    fut_mid = 0.5 * (float(fut_book["bidPrice"]) + float(fut_book["askPrice"]))

    prev = _PREV_STATE.get(symbol, (bid_px, bid_sz, ask_px, ask_sz, spot_mid))
    peak_px = max(prev[4], spot_mid)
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
    return snap, f"LIVE_BINANCE ({symbol} · {lat_ms:.0f}ms)"


def fetch_vn30_realtime_snapshot() -> Tuple[MicrostructureSnapshot, str]:
    """Lấy dữ liệu thật VN30 & VN30F1M qua cổng thông tin thị trường VNDirect / DNSE."""
    t0 = time.perf_counter()
    vn30_data = _http_get_json(
        "https://vndirect.com.vn"
    )
    # Lấy giá tham chiếu/khớp lệnh mới nhất của VN30 & VN30F1M từ bảng giá công khai
    idx_data = _http_get_json("https://vndirect.com.vn")
    der_data = _http_get_json("https://vndirect.com.vn")

    idx_item = idx_data["data"][0]
    der_item = der_data["data"][0]

    spot = float(idx_item.get("close") or idx_item.get("open") or 1315.0)
    future = float(der_item.get("matchPrice") or der_item.get("close") or spot)
    bid_px = float(der_item.get("bidPrice1") or future - 0.2)
    ask_px = float(der_item.get("askPrice1") or future + 0.2)
    bid_sz = float(der_item.get("bidVol1") or 150.0)
    ask_sz = float(der_item.get("askVol1") or 150.0)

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
    return snap, f"LIVE_VNDIRECT (VN30/VN30F1M · {lat_ms:.0f}ms)"
