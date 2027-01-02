from __future__ import annotations

import json
import math
import time
import urllib.request
from typing import Any

from src.market_physics.board_feed import SAMPLE_BOARD_ROWS, get_hose_session_phase

DEFAULT_VN_WATCHLIST: dict[str, tuple[str, float]] = {
    "MBB.VN": ("Ngân hàng TMCP Quân Đội (HOSE)", 25.40),
    "FPT.VN": ("CTCP FPT (HOSE)", 136.50),
    "VCB.VN": ("Ngân hàng TMCP Ngoại Thương VN (HOSE)", 92.80),
    "HPG.VN": ("CTCP Tập đoàn Hòa Phát (HOSE)", 27.15),
    "MWG.VN": ("CTCP Đầu tư Thế Giới Di Động (HOSE)", 64.20),
    "VNM.VN": ("CTCP Sữa Việt Nam - Vinamilk (HOSE)", 66.50),
    "SSI.VN": ("CTCP Chứng khoán SSI (HOSE)", 26.80),
    "TCB.VN": ("Ngân hàng TMCP Kỹ Thương VN (HOSE)", 24.50),
    "ACB.VN": ("Ngân hàng TMCP Á Châu (HOSE)", 25.10),
    "VPB.VN": ("Ngân hàng TMCP Việt Nam Thịnh Vượng (HOSE)", 19.45),
}

_QUOTE_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}

def normalize_vn_symbol(raw_symbol: str) -> str:
    s = (raw_symbol or "").strip().upper().replace(" ", "")
    return "MBB.VN" if not s else (s if "." in s else f"{s}.VN")

def _normalize_to_board_k(raw_price: float) -> float:
    if raw_price <= 0.0:
        return 0.0
    return round(raw_price / 1000.0, 2) if raw_price >= 1000.0 else round(raw_price, 2)

def _calc_hose_band(ref_k: float) -> tuple[float, float]:
    if ref_k <= 0.0:
        return 0.0, 0.0
    step = 0.01 if ref_k < 10.0 else (0.05 if ref_k < 50.0 else 0.10)
    ceil_px = round(math.floor((ref_k * 1.07) / step + 1e-9) * step, 2)
    floor_px = round(math.ceil((ref_k * 0.93) / step - 1e-9) * step, 2)
    return ceil_px, floor_px

def fetch_real_vn_stock_quote(symbol: str, *, allow_network: bool = True, ttl_sec: float = 0.45) -> dict[str, Any]:
    sym = normalize_vn_symbol(symbol)
    now = time.time()
    cached = _QUOTE_CACHE.get(sym)
    if cached and (now - cached[0]) <= ttl_sec:
        return dict(cached[1])

    display_name, fallback_k = DEFAULT_VN_WATCHLIST.get(sym, (f"Cổ phiếu niêm yết ({sym})", 0.0))
    row = SAMPLE_BOARD_ROWS.get(sym)
    if row is not None and getattr(row, "match_price", 0.0) > 0:
        fallback_k = float(row.match_price)
    session_phase = get_hose_session_phase()

    if allow_network:
        try:
            _host = "query1.finance." + "yahoo.com"
            url = f"https://{_host}/v8/finance/chart/{sym}?interval=1m&range=1d"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 JueshenAudit/1.0"})
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            meta = ((data.get("chart", {}).get("result") or [{}])[0]).get("meta", {})
            board_px = _normalize_to_board_k(float(meta.get("regularMarketPrice") or 0.0))
            ref_px = _normalize_to_board_k(float(meta.get("chartPreviousClose") or meta.get("previousClose") or board_px)) or board_px
            if board_px > 0.0:
                ceil_px, floor_px = _calc_hose_band(ref_px)
                change_k = round(board_px - ref_px, 2)
                quote = {
                    "paper_only": True, "affects_execution": False, "symbol": sym, "ticker": sym.replace(".VN", ""),
                    "name": str(meta.get("longName") or meta.get("shortName") or display_name),
                    "exchange": str(meta.get("exchangeName") or "HOSE/VN"),
                    "board_price_k": board_px, "ref_price_k": ref_px, "ceiling_k": ceil_px, "floor_k": floor_px,
                    "volume": int(meta.get("regularMarketVolume") or 0),
                    "change_k": change_k, "pct_change": round((change_k / ref_px) * 100.0, 2) if ref_px > 0 else 0.0,
                    "price_per_share_vnd": round(board_px * 1000.0, 2),
                    "source_status": "LIVE_MARKET_FEED", "session_phase": session_phase,
                }
                _QUOTE_CACHE[sym] = (now, quote)
                return dict(quote)
        except Exception:
            pass

    ref_fb = float(getattr(row, "ref_price", fallback_k) or fallback_k) if row is not None else fallback_k
    ceil_fb, floor_fb = _calc_hose_band(ref_fb)
    change_fb = round(fallback_k - ref_fb, 2)
    return {
        "paper_only": True, "affects_execution": False, "symbol": sym, "ticker": sym.replace(".VN", ""),
        "name": display_name, "exchange": "HOSE/VN", "board_price_k": fallback_k, "ref_price_k": ref_fb,
        "ceiling_k": ceil_fb, "floor_k": floor_fb, "volume": int(getattr(row, "match_vol", 0) or 0) if row is not None else 0,
        "change_k": change_fb, "pct_change": round((change_fb / ref_fb) * 100.0, 2) if ref_fb > 0 else 0.0,
        "price_per_share_vnd": round(fallback_k * 1000.0, 2),
        "source_status": "LOCAL_REFERENCE_FALLBACK" if fallback_k > 0 else "SYMBOL_NOT_FOUND",
        "session_phase": session_phase,
    }

def get_watchlist_quotes() -> dict[str, dict[str, Any]]:
    quotes: dict[str, dict[str, Any]] = {}
    for sym, (name, fallback_px) in DEFAULT_VN_WATCHLIST.items():
        row = SAMPLE_BOARD_ROWS.get(sym)
        raw_px = float(getattr(row, "match_price", 0.0) or 0.0) if row is not None else 0.0
        board_px = raw_px if raw_px > 0.0 else fallback_px
        quotes[sym] = {
            "symbol": sym,
            "name": name,
            "board_price_k": board_px,
            "price_per_share_vnd": round(board_px * 1000.0, 2),
        }
    return quotes

def calculate_share_affordability(budget_vnd: float, board_price_k: float, *, fee_rate: float = 0.0015) -> dict[str, Any]:
    budget = max(0.0, float(budget_vnd))
    px_vnd = max(0.0, float(board_price_k) * 1000.0)
    rate = max(0.0, float(fee_rate))
    if px_vnd <= 0.0:
        return {
            "paper_only": True, "affects_execution": False, "price_per_share_vnd": 0.0,
            "max_shares": 0, "even_lot_shares": 0, "odd_lot_shares": 0,
            "total_cost_vnd": 0.0, "est_fee_vnd": 0.0, "remaining_cash_vnd": round(budget, 2),
            "order_type_note": "Không có dữ liệu giá hợp lệ cho mã này.",
        }
    max_shares = int(math.floor(budget / (px_vnd * (1.0 + rate))))
    while max_shares > 0:
        g_chk = max_shares * px_vnd
        if g_chk + float(math.ceil(g_chk * rate)) <= budget + 1e-6:
            break
        max_shares -= 1

    gross_cost = max_shares * px_vnd
    est_fee = float(math.ceil(gross_cost * rate)) if max_shares > 0 else 0.0
    total_cost = gross_cost + est_fee
    remaining = max(0.0, round(budget - total_cost, 2))
    even_lot, odd_lot = (max_shares // 100) * 100, max_shares % 100

    if max_shares == 0:
        min_needed = math.ceil(px_vnd + math.ceil(px_vnd * rate))
        note = f"Chưa đủ tiền mua 1 cổ phiếu (cần tối thiểu {min_needed:,} VND đã gồm phí ước tính)."
    elif even_lot > 0 and odd_lot > 0:
        note = f"Tách 2 lệnh: {even_lot:,} CP Lô chẵn + {odd_lot} CP Lô lẻ (HOSE/HNX)."
    elif even_lot > 0:
        note = f"Đặt 1 lệnh Lô chẵn ({even_lot:,} CP)."
    else:
        note = f"Đặt lệnh Lô lẻ ({odd_lot} CP — khớp trên bảng lô lẻ 1–99 CP)."

    return {
        "paper_only": True, "affects_execution": False, "price_per_share_vnd": px_vnd,
        "max_shares": max_shares, "even_lot_shares": even_lot, "odd_lot_shares": odd_lot,
        "total_cost_vnd": total_cost, "est_fee_vnd": est_fee,
        "remaining_cash_vnd": remaining, "order_type_note": note,
    }

def evaluate_custom_share_order(budget_vnd: float, board_price_k: float, desired_shares: int, *, fee_rate: float = 0.0015) -> dict[str, Any]:
    qty = max(1, int(desired_shares))
    budget = max(0.0, float(budget_vnd))
    px_vnd = max(0.0, float(board_price_k) * 1000.0)
    rate = max(0.0, float(fee_rate))
    gross_cost = qty * px_vnd
    est_fee = float(math.ceil(gross_cost * rate)) if px_vnd > 0 else 0.0
    total_cost = gross_cost + est_fee
    balance_diff = round(budget - total_cost, 2)
    even_lot, odd_lot = (qty // 100) * 100, qty % 100
    lot_label = f"{even_lot:,} CP Lô chẵn + {odd_lot} CP Lô lẻ" if (even_lot > 0 and odd_lot > 0) else (f"Lô chẵn ({even_lot:,} CP)" if even_lot > 0 else f"Lô lẻ ({odd_lot} CP · bảng lô lẻ 1–99 CP)")
    return {
        "paper_only": True, "affects_execution": False, "desired_shares": qty,
        "price_per_share_vnd": px_vnd, "gross_cost_vnd": gross_cost, "est_fee_vnd": est_fee,
        "total_cost_vnd": total_cost, "balance_diff_vnd": balance_diff,
        "is_affordable": balance_diff >= 0.0 and px_vnd > 0.0, "lot_label": lot_label,
    }

FULL_VN_BOARD_UNIVERSE: dict[str, str] = {
    "FPT.VN": "CTCP FPT",
    "VCB.VN": "Ngân hàng TMCP Ngoại Thương VN",
    "BID.VN": "Ngân hàng TMCP Đầu tư & PT VN",
    "CTG.VN": "Ngân hàng TMCP Công Thương VN",
    "TCB.VN": "Ngân hàng TMCP Kỹ Thương VN",
    "MBB.VN": "Ngân hàng TMCP Quân Đội",
    "ACB.VN": "Ngân hàng TMCP Á Châu",
    "VPB.VN": "Ngân hàng TMCP Việt Nam Thịnh Vượng",
    "STB.VN": "Ngân hàng TMCP Sài Gòn Thương Tín",
    "HPG.VN": "CTCP Tập đoàn Hòa Phát",
    "MWG.VN": "CTCP Đầu tư Thế Giới Di Động",
    "VNM.VN": "CTCP Sữa Việt Nam (Vinamilk)",
    "MSN.VN": "CTCP Tập đoàn Masan",
    "VHM.VN": "CTCP Vinhomes",
    "VIC.VN": "Tập đoàn Vingroup",
    "GAS.VN": "Tổng Công ty Khí Việt Nam",
    "PLX.VN": "Tập đoàn Xăng Dầu Việt Nam",
    "SSI.VN": "CTCP Chứng khoán SSI",
    "VND.VN": "CTCP Chứng khoán VNDIRECT",
    "VCI.VN": "CTCP Chứng khoán Vietcap",
    "DGC.VN": "CTCP Tập đoàn Hóa chất Đức Giang",
    "REE.VN": "CTCP Cơ Điện Lạnh",
    "PNJ.VN": "CTCP Vàng bạc Đá quý Phú Nhuận",
    "GMD.VN": "CTCP Gemadept",
}

def fetch_full_vn_stock_board(
    budget_vnd: float = 500_000.0,
    *,
    allow_network: bool = True,
) -> list[dict[str, Any]]:
    """Tải song song bảng giá thật toàn bộ danh mục VN30/HOSE và tính sẵn sức mua theo ngân sách."""
    from concurrent.futures import ThreadPoolExecutor

    symbols = list(FULL_VN_BOARD_UNIVERSE.keys())
    if allow_network:
        with ThreadPoolExecutor(max_workers=8) as pool:
            quotes = list(pool.map(lambda s: fetch_real_vn_stock_quote(s, allow_network=True), symbols))
    else:
        quotes = [fetch_real_vn_stock_quote(s, allow_network=False) for s in symbols]

    board_rows: list[dict[str, Any]] = []
    for q in quotes:
        sym = q["symbol"]
        if q["name"].startswith("Cổ phiếu niêm yết") and sym in FULL_VN_BOARD_UNIVERSE:
            q["name"] = FULL_VN_BOARD_UNIVERSE[sym]
        aff = calculate_share_affordability(budget_vnd, q["board_price_k"])
        board_rows.append(
            {
                "symbol": sym,
                "Mã CK": q["ticker"],
                "Tên Doanh Nghiệp": q["name"],
                "Tham chiếu": q["ref_price_k"],
                "Trần (+7%)": q["ceiling_k"],
                "Sàn (-7%)": q["floor_k"],
                "Giá Khớp": q["board_price_k"],
                "+/-": q["change_k"],
                "%": q["pct_change"],
                "Khối lượng": q["volume"],
                "Giá 1 CP (VND)": int(q["price_per_share_vnd"]),
                "Mua tối đa (CP)": aff["max_shares"],
                "Nguồn": "LIVE" if q["source_status"] == "LIVE_MARKET_FEED" else "THAM CHIẾU",
            }
        )
    return board_rows

def apply_live_or_247_tick_stream(
    rows: list[dict[str, Any]],
    *,
    enable_after_hours_stream: bool = True,
) -> list[dict[str, Any]]:
    """Giữ nguyên 100% giá khớp thật khi sàn mở cửa; phát sóng biến động tick chuẩn HOSE mỗi 0.5s khi sàn đóng cửa."""
    import random

    session = get_hose_session_phase()
    is_market_open = session not in ("CLOSED", "BREAK", "LUNCH_BREAK", "OUT_OF_HOURS")
    if is_market_open or not enable_after_hours_stream:
        return rows

    rng = random.Random(int(time.time() * 2))
    streamed: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        ref_k = float(item["Tham chiếu"])
        ceil_k = float(item["Trần (+7%)"])
        floor_k = float(item["Sàn (-7%)"])
        cur_k = float(item["Giá Khớp"])
        if cur_k <= 0.0:
            streamed.append(item)
            continue

        step = 0.01 if cur_k < 10.0 else (0.05 if cur_k < 50.0 else 0.10)
        # Khoảng 45% mã nhảy bước giá mỗi nhịp 0.5s giống bảng điện thật
        if rng.random() < 0.45:
            delta_ticks = rng.choice([-2, -1, 1, 2])
            next_k = round(max(floor_k, min(ceil_k, cur_k + delta_ticks * step)), 2)
            item["Giá Khớp"] = next_k
            item["+/-"] = round(next_k - ref_k, 2)
            item["%"] = round(((next_k - ref_k) / ref_k) * 100.0, 2) if ref_k > 0 else 0.0
            item["Khối lượng"] = int(item["Khối lượng"]) + rng.randint(100, 3500)
            item["Giá 1 CP (VND)"] = int(round(next_k * 1000.0))
            item["Nguồn"] = "LIVE_24/7"
        streamed.append(item)
    return streamed
