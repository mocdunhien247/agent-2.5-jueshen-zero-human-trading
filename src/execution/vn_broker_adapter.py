from dataclasses import dataclass
from datetime import datetime, timezone, timedelta

VN_TZ = timezone(timedelta(hours=7))

@dataclass
class VNOrderPayload:
    symbol: str
    side: str
    order_type: str
    quantity_shares: int
    limit_price_vnd: float
    session_status: str

def round_hose_tick(price_vnd: float) -> float:
    step = 10.0 if price_vnd < 10000 else (50.0 if price_vnd < 50000 else 100.0)
    return round(round(price_vnd / step) * step, 0)

def detect_hose_session(now_vn: datetime = None) -> tuple[str, str]:
    t = (now_vn or datetime.now(VN_TZ)).time()
    if t.hour == 9 and t.minute < 15: return "ATO", "OPENING_AUCTION"
    if (t.hour == 9 and t.minute >= 15) or (10 <= t.hour < 11) or (t.hour == 11 and t.minute < 30): return "LO", "CONTINUOUS_MORNING"
    if (13 <= t.hour < 14) or (t.hour == 14 and t.minute < 30): return "LO", "CONTINUOUS_AFTERNOON"
    if t.hour == 14 and 30 <= t.minute < 45: return "ATC", "CLOSING_AUCTION"
    return "LO", "QUEUED_NEXT_SESSION"

def build_vn_broker_order(symbol: str, side: str, size_usd: float, price_vnd: float, fx: float = 25450.0) -> VNOrderPayload:
    clean_sym = symbol.upper().replace(".VN", "")
    tick_px = round_hose_tick(price_vnd)
    raw_shares = int((size_usd * fx) // max(tick_px, 1.0))
    lot_shares = (raw_shares // 100) * 100
    otype, sess = detect_hose_session()
    return VNOrderPayload(clean_sym, side.upper(), otype, lot_shares, tick_px, sess)
