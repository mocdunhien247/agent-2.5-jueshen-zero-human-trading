from dataclasses import dataclass, field
from typing import Dict


@dataclass
class Position:
    symbol: str
    quantity: float = 0.0
    avg_entry_price: float = 0.0
    realized_pnl_usd: float = 0.0


class PortfolioLedger:
    """Tracks real-time cash balance, open positions, and realized/unrealized PnL."""

    def __init__(self, initial_cash_usd: float = 100_000.0):
        self.initial_cash_usd = initial_cash_usd
        self.cash_usd = initial_cash_usd
        self.positions: Dict[str, Position] = {}

    def apply_fill(self, symbol: str, side: str, filled_usd: float, fill_price: float, fee_bps: float = 10.0) -> None:
        if filled_usd <= 0 or fill_price <= 0 or side not in ("BUY", "SELL"):
            return

        pos = self.positions.setdefault(symbol, Position(symbol=symbol))
        fee_usd = filled_usd * (fee_bps / 10_000.0)
        qty = filled_usd / fill_price

        if side == "BUY":
            if self.cash_usd < filled_usd + fee_usd:
                return
            total_cost = pos.quantity * pos.avg_entry_price + filled_usd
            pos.quantity += qty
            pos.avg_entry_price = total_cost / max(pos.quantity, 1e-9)
            self.cash_usd -= (filled_usd + fee_usd)
        elif side == "SELL":
            sell_qty = min(qty, pos.quantity) if pos.quantity > 0 else qty
            proceeds = sell_qty * fill_price
            if pos.quantity > 0:
                pos.realized_pnl_usd += (fill_price - pos.avg_entry_price) * sell_qty - fee_usd
                pos.quantity -= sell_qty
                if pos.quantity <= 1e-8:
                    pos.quantity = 0.0
                    pos.avg_entry_price = 0.0
            self.cash_usd += (proceeds - fee_usd)

    def get_equity_summary(self, mark_prices: Dict[str, float]) -> Dict[str, float]:
        unrealized = 0.0
        realized = 0.0
        position_value = 0.0
        for sym, pos in self.positions.items():
            px = mark_prices.get(sym, pos.avg_entry_price)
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
