import json
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

VN_TZ = timezone(timedelta(hours=7))

@dataclass
class VNOrderPayload:
    symbol: str
    side: str
    order_type: str
    quantity_shares: int
    limit_price_vnd: float
    session_status: str
    board_type: str  # EVEN_LOT (>=100) hoặc ODD_LOT (1-99)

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

def build_vn_broker_orders(symbol: str, side: str, size_usd: float, price_vnd: float, fx: float = 25450.0, now_vn: datetime = None) -> list[VNOrderPayload]:
    clean_sym = symbol.upper().replace(".VN", "")
    tick_px = round_hose_tick(price_vnd)
    total_shares = int((size_usd * fx) // max(tick_px, 1.0))
    if total_shares < 1:
        return []
    even_shares = (total_shares // 100) * 100
    odd_shares = total_shares % 100
    even_otype, sess = detect_hose_session(now_vn)
    orders = []
    if even_shares >= 100:
        orders.append(VNOrderPayload(clean_sym, side.upper(), even_otype, even_shares, tick_px, sess, "EVEN_LOT"))
    if odd_shares >= 1:
        # Quy định HOSE & DNSE: Lô lẻ 1-99 cổ phiếu bắt buộc đặt lệnh giới hạn LO
        orders.append(VNOrderPayload(clean_sym, side.upper(), "LO", odd_shares, tick_px, sess, "ODD_LOT"))
    return orders

class DNSEBrokerClient:
    """Zero-dependency HTTP adapter for DNSE LightSpeed API (supports 1+ shares odd-lot & even-lot)."""
    def __init__(self, jwt_token: str = "", trading_token: str = "", account_no: str = "", dry_run: bool = True):
        self.base_url = "https://entrade.com.vn"
        self.jwt_token = jwt_token
        self.trading_token = trading_token
        self.account_no = account_no
        self.dry_run = dry_run

    def submit_orders(self, orders: list[VNOrderPayload]) -> list[dict]:
        if not orders:
            return [{"status": "REJECTED_INSUFFICIENT_CAPITAL", "reason": "Capital below 1 share price"}]
        results = []
        for ord_item in orders:
            body = {
                "symbol": ord_item.symbol,
                "side": "NB" if ord_item.side == "BUY" else "NS",
                "orderType": ord_item.order_type,
                "price": ord_item.limit_price_vnd,
                "quantity": ord_item.quantity_shares,
                "accountNo": self.account_no or "DEMO_VN30",
            }
            if self.dry_run or not self.jwt_token:
                results.append({"status": "DRY_RUN_READY", "board": ord_item.board_type, "payload": body})
            else:
                headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self.jwt_token}", "Trading-Token": self.trading_token}
                req = urllib.request.Request(f"{self.base_url}/orders", data=json.dumps(body).encode(), headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=3.0) as resp:
                    results.append({"status": "LIVE_SUBMITTED", "board": ord_item.board_type, "response": json.loads(resp.read().decode())})
        return results

def build_vn_orders_by_shares(
    symbol: str,
    side: str,
    quantity_shares: int,
    price_vnd: float,
    now_vn: datetime = None,
) -> list[VNOrderPayload]:
    """Tạo danh sách lệnh chuẩn HOSE/DNSE từ số lượng cổ phiếu thực tế (>= 1 CP), tự tách lô chẵn & lô lẻ."""
    qty = int(quantity_shares)
    if qty < 1 or price_vnd <= 0:
        return []
    clean_sym = symbol.upper().replace(".VN", "")
    tick_px = round_hose_tick(price_vnd)
    even_shares = (qty // 100) * 100
    odd_shares = qty % 100
    even_otype, sess = detect_hose_session(now_vn)
    orders: list[VNOrderPayload] = []
    if even_shares >= 100:
        orders.append(VNOrderPayload(clean_sym, side.upper(), even_otype, even_shares, tick_px, sess, "EVEN_LOT"))
    if odd_shares >= 1:
        orders.append(VNOrderPayload(clean_sym, side.upper(), "LO", odd_shares, tick_px, sess, "ODD_LOT"))
    return orders
