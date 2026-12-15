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
}


def get_board_rows() -> List[ElectronicBoardRow]:
    return list(SAMPLE_BOARD_ROWS.values())


def get_board_row(symbol: str) -> Optional[ElectronicBoardRow]:
    return SAMPLE_BOARD_ROWS.get(symbol.upper())
