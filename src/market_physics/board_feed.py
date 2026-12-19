from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from src.market_physics.false_breakout_detector import BreakoutSignals
from src.market_physics.live_feed import MarketTelemetry


@dataclass(frozen=True)
class PriceLevel:
    price: float
    volume: float


@dataclass(frozen=True)
class ElectronicBoardRow:
    symbol: str
    exchange: str
    tc: float
    ceiling: float
    floor: float
    bids: List[PriceLevel]   # [level1, level2, level3]
    asks: List[PriceLevel]   # [level1, level2, level3]
    match_price: float
    match_vol: float
    change: float
    pct_change: float
    total_vol: float
    high: float
    low: float
    avg_price: float
    foreign_buy: float = 0.0
    foreign_sell: float = 0.0
    session_phase: str = "CONTINUOUS"

    def bid_ask_imbalance(self) -> float:
        bid_sum = sum(lvl.volume for lvl in self.bids)
        ask_sum = sum(lvl.volume for lvl in self.asks)
        denom = bid_sum + ask_sum
        if denom <= 0.0:
            return 0.0
        return (bid_sum - ask_sum) / denom

    def dist_to_ceiling_pct(self) -> float:
        if self.match_price <= 0.0 or self.ceiling <= 0.0:
            return 0.07
        return max(0.0, (self.ceiling - self.match_price) / self.match_price * 100.0)

    def dist_to_floor_pct(self) -> float:
        if self.match_price <= 0.0 or self.floor <= 0.0:
            return 0.07
        return max(0.0, (self.match_price - self.floor) / self.match_price * 100.0)

    def to_telemetry(self) -> MarketTelemetry:
        imbalance = self.bid_ask_imbalance()
        depth_usd = max(
            10_000.0,
            (sum(x.volume for x in self.bids) + sum(x.volume for x in self.asks)) * max(1.0, self.match_price) * 10.0,
        )
        spoofing_ratio = min(1.0, max(0.0, abs(imbalance) * 0.45))
        ood_score = min(1.0, max(0.02, abs(self.pct_change) / 14.0 + spoofing_ratio * 0.25))
        return MarketTelemetry(
            ood_score=round(ood_score, 4),
            spoofing_ratio=round(spoofing_ratio, 4),
            effective_depth_usd=round(depth_usd, 2),
            dist_to_ceiling_pct=round(self.dist_to_ceiling_pct(), 4),
            dist_to_floor_pct=round(self.dist_to_floor_pct(), 4),
            locked_capital_ratio=0.0,
            current_drawdown_pct=round(max(0.0, -self.pct_change), 4),
        )

    def to_breakout_signals(self) -> BreakoutSignals:
        imbalance = self.bid_ask_imbalance()
        span = max(1e-9, self.high - self.low)
        reversal_wick_ratio = 0.0
        if self.high > self.low:
            reversal_wick_ratio = max(
                0.0,
                min(1.0, (self.high - max(self.match_price, self.tc)) / span),
            )
        return BreakoutSignals(
            breakout_move_pct=round(self.pct_change / 100.0, 5),
            volume_ratio=round(max(0.1, self.total_vol / 500.0), 4),
            reversal_wick_ratio=round(reversal_wick_ratio, 4),
            dist_to_ceiling_pct=round(self.dist_to_ceiling_pct(), 4),
            dist_to_floor_pct=round(self.dist_to_floor_pct(), 4),
            data_stale_sec=0.0,
            session_phase=self.session_phase,
        )


SAMPLE_BOARD_ROWS: Dict[str, ElectronicBoardRow] = {
    "MBB.VN": ElectronicBoardRow(
        symbol="MBB.VN",
        exchange="HOSE",
        tc=24.20,
        ceiling=25.89,
        floor=22.51,
        bids=[PriceLevel(24.30, 185.40), PriceLevel(24.25, 240.00), PriceLevel(24.20, 310.50)],
        asks=[PriceLevel(24.35, 92.10), PriceLevel(24.40, 145.60), PriceLevel(24.45, 210.00)],
        match_price=24.30,
        match_vol=34.20,
        change=0.10,
        pct_change=0.41,
        total_vol=6840.50,
        high=24.45,
        low=24.05,
        avg_price=24.28,
        foreign_buy=420.50,
        foreign_sell=195.20,
    ),
    "FPT.VN": ElectronicBoardRow(
        symbol="FPT.VN",
        exchange="HOSE",
        tc=134.50,
        ceiling=143.90,
        floor=125.10,
        bids=[PriceLevel(135.20, 68.00), PriceLevel(135.00, 112.50), PriceLevel(134.80, 150.00)],
        asks=[PriceLevel(135.40, 44.20), PriceLevel(135.60, 88.00), PriceLevel(135.80, 126.40)],
        match_price=135.20,
        match_vol=18.60,
        change=0.70,
        pct_change=0.52,
        total_vol=3290.00,
        high=136.10,
        low=134.10,
        avg_price=135.15,
        foreign_buy=610.80,
        foreign_sell=380.40,
    ),
    "HPG.VN": ElectronicBoardRow(
        symbol="HPG.VN",
        exchange="HOSE",
        tc=26.80,
        ceiling=28.67,
        floor=24.93,
        bids=[PriceLevel(26.70, 220.00), PriceLevel(26.65, 315.00), PriceLevel(26.60, 410.00)],
        asks=[PriceLevel(26.75, 265.00), PriceLevel(26.80, 340.00), PriceLevel(26.85, 450.00)],
        match_price=26.70,
        match_vol=52.00,
        change=-0.10,
        pct_change=-0.37,
        total_vol=9420.00,
        high=27.00,
        low=26.55,
        avg_price=26.74,
        foreign_buy=310.00,
        foreign_sell=495.50,
    ),
    "VIC.VN": ElectronicBoardRow(
        symbol="VIC.VN",
        exchange="HOSE",
        tc=41.50,
        ceiling=44.40,
        floor=38.60,
        bids=[PriceLevel(41.80, 95.00), PriceLevel(41.75, 130.00), PriceLevel(41.70, 175.00)],
        asks=[PriceLevel(41.85, 62.00), PriceLevel(41.90, 94.00), PriceLevel(41.95, 138.00)],
        match_price=41.80,
        match_vol=21.40,
        change=0.30,
        pct_change=0.72,
        total_vol=4180.20,
        high=42.20,
        low=41.30,
        avg_price=41.76,
        foreign_buy=145.00,
        foreign_sell=110.00,
    ),
    "VCB.VN": ElectronicBoardRow(
        symbol="VCB.VN",
        exchange="HOSE",
        tc=91.00,
        ceiling=97.30,
        floor=84.70,
        bids=[PriceLevel(91.20, 54.00), PriceLevel(91.10, 82.00), PriceLevel(91.00, 118.00)],
        asks=[PriceLevel(91.30, 48.00), PriceLevel(91.40, 76.00), PriceLevel(91.50, 105.00)],
        match_price=91.20,
        match_vol=9.80,
        change=0.20,
        pct_change=0.22,
        total_vol=1960.40,
        high=91.60,
        low=90.80,
        avg_price=91.18,
        foreign_buy=285.00,
        foreign_sell=170.00,
    ),
    "VNM.VN": ElectronicBoardRow(
        symbol="VNM.VN",
        exchange="HOSE",
        tc=65.40,
        ceiling=69.95,
        floor=60.85,
        bids=[PriceLevel(65.10, 72.00), PriceLevel(65.00, 104.00), PriceLevel(64.90, 140.00)],
        asks=[PriceLevel(65.20, 88.00), PriceLevel(65.30, 115.00), PriceLevel(65.40, 152.00)],
        match_price=65.10,
        match_vol=14.50,
        change=-0.30,
        pct_change=-0.46,
        total_vol=2740.80,
        high=65.60,
        low=64.90,
        avg_price=65.16,
        foreign_buy=95.00,
        foreign_sell=210.00,
    ),
    "MWG.VN": ElectronicBoardRow(
        symbol="MWG.VN",
        exchange="HOSE",
        tc=62.00,
        ceiling=66.30,
        floor=57.70,
        bids=[PriceLevel(62.40, 118.00), PriceLevel(62.30, 165.00), PriceLevel(62.20, 205.00)],
        asks=[PriceLevel(62.50, 74.00), PriceLevel(62.60, 108.00), PriceLevel(62.70, 149.00)],
        match_price=62.40,
        match_vol=27.30,
        change=0.40,
        pct_change=0.65,
        total_vol=5110.00,
        high=62.90,
        low=61.80,
        avg_price=62.35,
        foreign_buy=390.00,
        foreign_sell=155.00,
    ),
    "VIX.VN": ElectronicBoardRow(
        symbol="VIX.VN",
        exchange="HOSE",
        tc=10.40,
        ceiling=11.12,
        floor=9.68,
        bids=[PriceLevel(10.50, 260.00), PriceLevel(10.45, 340.00), PriceLevel(10.40, 420.00)],
        asks=[PriceLevel(10.55, 195.00), PriceLevel(10.60, 280.00), PriceLevel(10.65, 360.00)],
        match_price=10.50,
        match_vol=64.00,
        change=0.10,
        pct_change=0.96,
        total_vol=11250.00,
        high=10.75,
        low=10.30,
        avg_price=10.49,
        foreign_buy=180.00,
        foreign_sell=130.00,
    ),
    "ACB": ElectronicBoardRow(
        symbol="ACB",
        exchange="HOSE",
        tc=19.80,
        ceiling=21.15,
        floor=18.45,
        bids=[PriceLevel(19.90, 75.10), PriceLevel(19.85, 187.70), PriceLevel(19.80, 299.80)],
        asks=[PriceLevel(19.95, 26.50), PriceLevel(20.00, 92.00), PriceLevel(20.05, 358.60)],
        match_price=19.90,
        match_vol=1.70,
        change=0.10,
        pct_change=0.50,
        total_vol=4117.70,
        high=20.00,
        low=19.70,
        avg_price=19.90,
        foreign_buy=1699.20,
        foreign_sell=1157.90,
    ),
    "AAA": ElectronicBoardRow(
        symbol="AAA",
        exchange="HOSE",
        tc=6.19,
        ceiling=6.62,
        floor=5.76,
        bids=[PriceLevel(6.14, 12.40), PriceLevel(6.13, 3.30), PriceLevel(6.12, 22.50)],
        asks=[PriceLevel(6.15, 1.50), PriceLevel(6.16, 3.80), PriceLevel(6.17, 2.00)],
        match_price=6.14,
        match_vol=1.00,
        change=-0.05,
        pct_change=-0.80,
        total_vol=390.70,
        high=6.19,
        low=6.14,
        avg_price=6.17,
        foreign_buy=2.30,
        foreign_sell=33.90,
    ),
    "HAG.VN": ElectronicBoardRow(
        symbol="HAG.VN",
        exchange="HOSE",
        tc=10.50,
        ceiling=11.23,
        floor=9.77,
        bids=[PriceLevel(10.55, 45.00), PriceLevel(10.50, 80.00), PriceLevel(10.45, 120.00)],
        asks=[PriceLevel(10.60, 35.00), PriceLevel(10.65, 65.00), PriceLevel(10.70, 95.00)],
        match_price=10.55,
        match_vol=12.00,
        change=0.05,
        pct_change=0.48,
        total_vol=1850.00,
        high=10.70,
        low=10.40,
        avg_price=10.54,
        foreign_buy=120.00,
        foreign_sell=45.00,
    ),
    "SHB.VN": ElectronicBoardRow(
        symbol="SHB.VN",
        exchange="HOSE",
        tc=10.20,
        ceiling=10.91,
        floor=9.49,
        bids=[PriceLevel(10.20, 150.00), PriceLevel(10.15, 210.00), PriceLevel(10.10, 300.00)],
        asks=[PriceLevel(10.25, 140.00), PriceLevel(10.30, 190.00), PriceLevel(10.35, 260.00)],
        match_price=10.20,
        match_vol=25.00,
        change=0.00,
        pct_change=0.00,
        total_vol=2420.00,
        high=10.30,
        low=10.10,
        avg_price=10.20,
        foreign_buy=80.00,
        foreign_sell=95.00,
    ),
    "BTCUSDT": ElectronicBoardRow(
        symbol="BTCUSDT",
        exchange="GLOBAL",
        tc=96500.0,
        ceiling=101325.0,
        floor=91675.0,
        bids=[PriceLevel(96850.0, 18.5), PriceLevel(96800.0, 32.0), PriceLevel(96750.0, 48.0)],
        asks=[PriceLevel(96880.0, 15.2), PriceLevel(96920.0, 27.5), PriceLevel(96960.0, 41.0)],
        match_price=96850.0,
        match_vol=4.2,
        change=350.0,
        pct_change=0.36,
        total_vol=3820.0,
        high=97400.0,
        low=96100.0,
        avg_price=96790.0,
        foreign_buy=540.0,
        foreign_sell=410.0,
    ),
    "ETHUSDT": ElectronicBoardRow(
        symbol="ETHUSDT",
        exchange="GLOBAL",
        tc=3420.0,
        ceiling=3591.0,
        floor=3249.0,
        bids=[PriceLevel(3432.0, 140.0), PriceLevel(3428.0, 220.0), PriceLevel(3424.0, 310.0)],
        asks=[PriceLevel(3435.0, 125.0), PriceLevel(3439.0, 195.0), PriceLevel(3443.0, 275.0)],
        match_price=3432.0,
        match_vol=38.0,
        change=12.0,
        pct_change=0.35,
        total_vol=5640.0,
        high=3465.0,
        low=3395.0,
        avg_price=3429.0,
        foreign_buy=320.0,
        foreign_sell=280.0,
    ),
    "SOLUSDT": ElectronicBoardRow(
        symbol="SOLUSDT",
        exchange="GLOBAL",
        tc=215.0,
        ceiling=225.75,
        floor=204.25,
        bids=[PriceLevel(216.4, 420.0), PriceLevel(216.0, 610.0), PriceLevel(215.5, 850.0)],
        asks=[PriceLevel(216.8, 380.0), PriceLevel(217.2, 540.0), PriceLevel(217.6, 720.0)],
        match_price=216.4,
        match_vol=95.0,
        change=1.4,
        pct_change=0.65,
        total_vol=7890.0,
        high=219.5,
        low=213.0,
        avg_price=216.1,
        foreign_buy=210.0,
        foreign_sell=175.0,
    ),
    "BNBUSDT": ElectronicBoardRow(
        symbol="BNBUSDT",
        exchange="GLOBAL",
        tc=690.0,
        ceiling=724.5,
        floor=655.5,
        bids=[PriceLevel(691.5, 85.0), PriceLevel(691.0, 130.0), PriceLevel(690.5, 180.0)],
        asks=[PriceLevel(692.0, 78.0), PriceLevel(692.5, 118.0), PriceLevel(693.0, 165.0)],
        match_price=691.5,
        match_vol=19.0,
        change=1.5,
        pct_change=0.22,
        total_vol=2980.0,
        high=696.0,
        low=687.5,
        avg_price=691.2,
        foreign_buy=150.0,
        foreign_sell=135.0,
    ),
    "SPY": ElectronicBoardRow(
        symbol="SPY",
        exchange="GLOBAL",
        tc=602.0,
        ceiling=632.1,
        floor=571.9,
        bids=[PriceLevel(603.2, 160.0), PriceLevel(603.0, 240.0), PriceLevel(602.8, 320.0)],
        asks=[PriceLevel(603.4, 145.0), PriceLevel(603.6, 210.0), PriceLevel(603.8, 290.0)],
        match_price=603.2,
        match_vol=42.0,
        change=1.2,
        pct_change=0.20,
        total_vol=4850.0,
        high=605.0,
        low=600.5,
        avg_price=603.0,
        foreign_buy=410.0,
        foreign_sell=350.0,
    ),
    "QQQ": ElectronicBoardRow(
        symbol="QQQ",
        exchange="GLOBAL",
        tc=518.0,
        ceiling=543.9,
        floor=492.1,
        bids=[PriceLevel(519.5, 135.0), PriceLevel(519.2, 195.0), PriceLevel(519.0, 265.0)],
        asks=[PriceLevel(519.8, 120.0), PriceLevel(520.0, 180.0), PriceLevel(520.2, 245.0)],
        match_price=519.5,
        match_vol=31.0,
        change=1.5,
        pct_change=0.29,
        total_vol=4120.0,
        high=522.0,
        low=516.5,
        avg_price=519.1,
        foreign_buy=370.0,
        foreign_sell=295.0,
    ),
    "7203.T": ElectronicBoardRow(
        symbol="7203.T",
        exchange="TSE",
        tc=2750.0,
        ceiling=3300.0,
        floor=2200.0,
        bids=[PriceLevel(2765.0, 120.0), PriceLevel(2760.0, 185.0), PriceLevel(2755.0, 240.0)],
        asks=[PriceLevel(2770.0, 105.0), PriceLevel(2775.0, 160.0), PriceLevel(2780.0, 215.0)],
        match_price=2765.0,
        match_vol=28.0,
        change=15.0,
        pct_change=0.55,
        total_vol=4520.0,
        high=2785.0,
        low=2745.0,
        avg_price=2762.0,
        foreign_buy=290.0,
        foreign_sell=210.0,
    ),
    "005930.KS": ElectronicBoardRow(
        symbol="005930.KS",
        exchange="KRX",
        tc=56000.0,
        ceiling=72800.0,
        floor=39200.0,
        bids=[PriceLevel(56300.0, 145.0), PriceLevel(56200.0, 210.0), PriceLevel(56100.0, 290.0)],
        asks=[PriceLevel(56400.0, 130.0), PriceLevel(56500.0, 190.0), PriceLevel(56600.0, 255.0)],
        match_price=56300.0,
        match_vol=35.0,
        change=300.0,
        pct_change=0.54,
        total_vol=6180.0,
        high=56700.0,
        low=55900.0,
        avg_price=56280.0,
        foreign_buy=380.0,
        foreign_sell=265.0,
    ),
    "0700.HK": ElectronicBoardRow(
        symbol="0700.HK",
        exchange="HKEX",
        tc=412.0,
        ceiling=494.4,
        floor=329.6,
        bids=[PriceLevel(414.2, 110.0), PriceLevel(414.0, 165.0), PriceLevel(413.6, 225.0)],
        asks=[PriceLevel(414.6, 98.0), PriceLevel(415.0, 150.0), PriceLevel(415.4, 205.0)],
        match_price=414.2,
        match_vol=24.0,
        change=2.2,
        pct_change=0.53,
        total_vol=3890.0,
        high=416.8,
        low=411.5,
        avg_price=414.0,
        foreign_buy=260.0,
        foreign_sell=190.0,
    ),
}


def get_board_rows() -> List[ElectronicBoardRow]:
    return list(SAMPLE_BOARD_ROWS.values())


def get_board_row(symbol: str) -> Optional[ElectronicBoardRow]:
    key = symbol.strip().upper()
    if key in SAMPLE_BOARD_ROWS:
        return SAMPLE_BOARD_ROWS[key]
    if f"{key}.VN" in SAMPLE_BOARD_ROWS:
        return SAMPLE_BOARD_ROWS[f"{key}.VN"]
    if key.endswith(".VN") and key[:-3] in SAMPLE_BOARD_ROWS:
        return SAMPLE_BOARD_ROWS[key[:-3]]
    return None

from datetime import datetime, time as dtime
from zoneinfo import ZoneInfo

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def get_hose_session_phase(dt: Optional[datetime] = None) -> str:
    """Return exact HOSE/VN30 trading session phase in Asia/Ho_Chi_Minh timezone."""
    now_vn = dt.astimezone(VN_TZ) if dt is not None else datetime.now(VN_TZ)
    if now_vn.weekday() >= 5:
        return "CLOSED"
    t = now_vn.time()
    if t < dtime(9, 0):
        return "PRE_OPEN"
    if t < dtime(9, 15):
        return "ATO"
    if t < dtime(11, 30):
        return "CONTINUOUS"
    if t < dtime(13, 0):
        return "LUNCH_BREAK"
    if t < dtime(14, 30):
        return "CONTINUOUS"
    if t < dtime(14, 45):
        return "ATC"
    if t < dtime(15, 0):
        return "PLO"
    return "CLOSED"


import json as _json
import os as _os
import time as _time
import urllib.request as _urlreq

_LIVE_CACHE: dict[str, tuple[float, dict]] = {}

def _http_json(url: str, timeout: float = 1.2) -> dict:
    req = _urlreq.Request(url, headers={"User-Agent": "JueshenLiveFeed/2.5"})
    with _urlreq.urlopen(req, timeout=timeout) as resp:
        return _json.loads(resp.read().decode("utf-8"))

def fetch_live_board_row(symbol: str, ttl_sec: float = 1.0, stale_after_sec: float = 3.0):
    """Fetch near-real-time quote with stdlib only. Returns (source_tag, payload_or_None)."""
    if _os.environ.get("JUSHEN_LIVE_FEED", "0").strip().lower() not in ("1", "true", "yes"):
        return None
    sym = symbol.strip().upper()
    now = _time.time()
    cached = _LIVE_CACHE.get(sym)
    if cached and (now - cached[0]) <= ttl_sec:
        return cached[1]["source"], cached[1]
    try:
        if sym.endswith("USDT") and "." not in sym:
            d = _http_json(f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={sym}")
            bid, ask = float(d["bidPrice"]), float(d["askPrice"])
            payload = {
                "symbol": sym,
                "bid": bid,
                "ask": ask,
                "match_price": (bid + ask) * 0.5,
                "tick_ts": now,
                "age_sec": 0.0,
                "source": "LIVE_1S_BINANCE",
            }
        else:
            d = _http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1m&range=1d")
            meta = (d.get("chart", {}).get("result") or [{}])[0].get("meta", {})
            price = float(meta["regularMarketPrice"])
            prev = float(meta.get("chartPreviousClose") or meta.get("previousClose") or price)
            tick_ts = float(meta.get("regularMarketTime") or now)
            age = max(0.0, now - tick_ts)
            src_tag = "LIVE_FEED" if age <= stale_after_sec else "STALE_FEED"
            payload = {
                "symbol": sym,
                "match_price": price,
                "prev_close": prev,
                "change": price - prev,
                "pct_change": ((price - prev) / prev * 100.0) if prev else 0.0,
                "tick_ts": tick_ts,
                "age_sec": round(age, 2),
                "source": src_tag,
            }
        _LIVE_CACHE[sym] = (now, payload)
        return payload["source"], payload
    except Exception:
        if cached:
            stale = dict(cached[1])
            stale["age_sec"] = round(max(0.0, now - stale.get("tick_ts", now)), 2)
            stale["source"] = "STALE_OFFLINE"
            return "STALE_OFFLINE", stale
        return None
