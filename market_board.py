from __future__ import annotations

from html import escape
from typing import Any, Iterable

DEFAULT_BOARD_ROWS: list[dict[str, Any]] = [
    {
        "symbol": "CTG", "market": "VN", "board": "VN30", "status": "PAPER",
        "ceiling": 36.25, "floor": 31.55, "ref": 33.90,
        "bid3": 33.20, "bid3_vol": 2800, "bid2": 33.30, "bid2_vol": 83700, "bid1": 33.35, "bid1_vol": 5900,
        "match_price": 33.40, "match_vol": 200, "change": -0.50, "change_pct": -1.47,
        "ask1": 33.40, "ask1_vol": 5500, "ask2": 33.50, "ask2_vol": 13800, "ask3": 33.60, "ask3_vol": 22400,
        "total_vol": 236900, "high": 33.90, "low": 33.35, "room": 391595927,
    },
    {
        "symbol": "FPT", "market": "VN", "board": "VN30", "status": "LOCKED",
        "ceiling": 80.20, "floor": 69.80, "ref": 75.00,
        "bid3": 73.60, "bid3_vol": 35200, "bid2": 73.70, "bid2_vol": 62000, "bid1": 73.80, "bid1_vol": 11700,
        "match_price": 73.90, "match_vol": 100, "change": -1.10, "change_pct": -1.47,
        "ask1": 73.90, "ask1_vol": 34200, "ask2": 74.00, "ask2_vol": 51100, "ask3": 74.20, "ask3_vol": 1300,
        "total_vol": 414800, "high": 73.90, "low": 73.70, "room": 331245819,
    },
    {
        "symbol": "HPG", "market": "VN", "board": "HOSE", "status": "PAPER",
        "ceiling": 25.40, "floor": 22.10, "ref": 23.75,
        "bid3": 23.50, "bid3_vol": 213100, "bid2": 23.55, "bid2_vol": 46000, "bid1": 23.60, "bid1_vol": 158400,
        "match_price": 23.60, "match_vol": 900, "change": -0.15, "change_pct": -0.63,
        "ask1": 23.65, "ask1_vol": 141200, "ask2": 23.70, "ask2_vol": 250500, "ask3": 23.75, "ask3_vol": 280400,
        "total_vol": 476700, "high": 23.80, "low": 23.50, "room": 2106210733,
    },
]


def _fmt_price(val: Any, fallback: float = 0.0) -> str:
    try:
        return f"{float(val):.2f}"
    except Exception:
        return f"{float(fallback):.2f}"


def color_for_price(price: float, ref: float, ceiling: float, floor: float) -> str:
    if price >= ceiling:
        return "#d946ef"  # trần
    if price <= floor:
        return "#38bdf8"  # sàn
    if price > ref:
        return "#22c55e"  # tăng
    if price < ref:
        return "#ef4444"  # giảm
    return "#eab308"      # tham chiếu


def filter_board_rows(
    rows: Iterable[dict[str, Any]] | None,
    query: str = "",
    board: str = "ALL",
) -> list[dict[str, Any]]:
    q = str(query or "").strip().upper()
    b = str(board or "ALL").strip().upper()
    out: list[dict[str, Any]] = []
    for r in rows or []:
        if b not in {"", "ALL"} and str(r.get("board", "ALL")).upper() != b:
            continue
        if q and q not in str(r.get("symbol", "")).upper() and q not in str(r.get("market", "")).upper():
            continue
        out.append(r)
    return out


def build_price_board_html(rows: Iterable[dict[str, Any]] | None) -> str:
    items = list(rows or [])
    body_rows: list[str] = []
    for r in items:
        sym = escape(str(r.get("symbol", "N/A")))
        status = str(r.get("status", "LOCKED")).upper()
        locked = status in {"LOCKED", "STALE"}
        ref = float(r.get("ref", 0.0))
        ceil_p = float(r.get("ceiling", ref))
        floor_p = float(r.get("floor", ref))
        match_p = float(r.get("match_price", ref))
        chg = float(r.get("change", 0.0))
        chg_pct = float(r.get("change_pct", 0.0))
        c_match = "#94a3b8" if locked else color_for_price(match_p, ref, ceil_p, floor_p)
        badge = " <span style='color:#f59e0b;font-size:10px;'>[HOLD]</span>" if locked else ""

        def cell(val: Any, color: str = "#e2e8f0", align: str = "right") -> str:
            txt = escape(f"{val:,}" if isinstance(val, int) else str(val))
            return f"<td style='padding:4px 6px;text-align:{align};color:{color};border-bottom:1px solid #1e293b;'>{txt}</td>"

        body_rows.append(
            "<tr>"
            f"<td style='padding:4px 6px;font-weight:700;color:#f8fafc;border-bottom:1px solid #1e293b;'>{sym}{badge}</td>"
            f"{cell(f'{ceil_p:.2f}', '#c084fc')}"
            f"{cell(f'{floor_p:.2f}', '#38bdf8')}"
            f"{cell(f'{ref:.2f}', '#eab308')}"
            f"{cell(r.get('bid3_vol', 0), '#94a3b8')}"
            f"{cell(_fmt_price(r.get('bid2', ref), ref), c_match)}"
            f"{cell(r.get('bid2_vol', 0), '#cbd5e1')}"
            f"{cell(_fmt_price(r.get('bid1', ref), ref), c_match)}"
            f"{cell(r.get('bid1_vol', 0), '#f8fafc')}"
            f"{cell(f'{match_p:.2f}', c_match)}"
            f"{cell(r.get('match_vol', 0), c_match)}"
            f"{cell(f'{chg:+.2f}', c_match)}"
            f"{cell(f'{chg_pct:+.2f}%', c_match)}"
            f"{cell(_fmt_price(r.get('ask1', ref), ref), c_match)}"
            f"{cell(r.get('ask1_vol', 0), '#f8fafc')}"
            f"{cell(_fmt_price(r.get('ask2', ref), ref), c_match)}"
            f"{cell(r.get('total_vol', 0), '#e2e8f0')}"
            f"{cell(_fmt_price(r.get('high', ref), ref), '#22c55e')}"
            f"{cell(_fmt_price(r.get('low', ref), ref), '#ef4444')}"
            f"{cell(int(r.get('room', 0)), '#94a3b8')}"
            "</tr>"
        )

    headers = [
        "CK", "Trần", "Sàn", "TC",
        "KL3", "Giá2", "KL2", "Giá1", "KL1",
        "Giá", "KL", "+/-", "+/-%",
        "Giá1", "KL1", "Giá2",
        "Tổng KL", "Cao", "Thấp", "Room",
    ]
    th_html = "".join(
        f"<th style='padding:5px 6px;background:#111827;color:#9ca3af;border-bottom:1px solid #334155;text-align:right;'>{h}</th>"
        for h in headers
    )
    return (
        "<div class='notranslate' translate='no' style='overflow-x:auto;background:#0b0f17;border:1px solid #1f2937;border-radius:6px;'>"
        "<table style='width:100%;border-collapse:collapse;font-size:11px;font-variant-numeric:tabular-nums;'>"
        f"<thead><tr>{th_html}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody>"
        "</table></div>"
    )
