import math
from dataclasses import dataclass
from typing import Dict

@dataclass
class Position:
    symbol: str
    quantity: float = 0.0
    avg_entry_price: float = 0.0
    realized_pnl_usd: float = 0.0

class PortfolioLedger:
    def __init__(self, initial_cash_usd: float = 100_000.0):
        if not math.isfinite(initial_cash_usd) or initial_cash_usd <= 0:
            raise ValueError("initial_cash_usd must be positive")
        self.initial_cash_usd = float(initial_cash_usd)
        self.cash_usd = float(initial_cash_usd)
        self.positions: Dict[str, Position] = {}

    def apply_fill(self, symbol: str, side: str, filled_usd: float, fill_price: float, fee_bps: float = 10.0) -> float:
        if not (math.isfinite(filled_usd) and math.isfinite(fill_price) and math.isfinite(fee_bps)):
            return 0.0
        if filled_usd <= 0.0 or fill_price <= 0.0 or fee_bps < 0.0 or side not in ("BUY", "SELL", "REDUCE_ONLY"):
            return 0.0

        pos = self.positions.setdefault(symbol, Position(symbol=symbol))
        fee_rate = fee_bps / 10_000.0

        if side == "BUY":
            max_affordable = self.cash_usd / (1.0 + fee_rate)
            actual_usd = min(filled_usd, max_affordable)
            if actual_usd < 1e-4:
                return 0.0
            fee_usd = actual_usd * fee_rate
            qty = actual_usd / fill_price
            total_cost = (pos.quantity * pos.avg_entry_price) + actual_usd + fee_usd
            pos.quantity += qty
            pos.avg_entry_price = total_cost / max(pos.quantity, 1e-12)
            self.cash_usd = max(0.0, self.cash_usd - (actual_usd + fee_usd))
            return round(actual_usd, 2)

        if pos.quantity <= 1e-10:
            return 0.0
        sell_qty = min(filled_usd / fill_price, pos.quantity)
        proceeds = sell_qty * fill_price
        fee_usd = proceeds * fee_rate
        pos.realized_pnl_usd += (fill_price - pos.avg_entry_price) * sell_qty - fee_usd
        pos.quantity -= sell_qty
        if pos.quantity <= 1e-9:
            pos.quantity = 0.0
            pos.avg_entry_price = 0.0
        self.cash_usd += max(0.0, proceeds - fee_usd)
        return round(proceeds, 2)

    def get_equity_summary(self, mark_prices: Dict[str, float]) -> Dict[str, float]:
        unrealized = realized = position_value = 0.0
        for sym, pos in self.positions.items():
            raw_px = mark_prices.get(sym, pos.avg_entry_price)
            px = raw_px if (math.isfinite(raw_px) and raw_px > 0) else pos.avg_entry_price
            position_value += pos.quantity * px
            unrealized += (px - pos.avg_entry_price) * pos.quantity
            realized += pos.realized_pnl_usd
        total_equity = self.cash_usd + position_value
        return {
            "cash_usd": round(self.cash_usd, 2),
            "position_value_usd": round(position_value, 2),
            "total_equity_usd": round(total_equity, 2),
            "realized_pnl_usd": round(realized, 2),
            "unrealized_pnl_usd": round(unrealized, 2),
            "net_return_pct": round(((total_equity - self.initial_cash_usd) / self.initial_cash_usd) * 100.0, 3),
        }
