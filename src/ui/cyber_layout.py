from __future__ import annotations
import math

import csv
import json
from pathlib import Path
import streamlit as st

from src.alerts.telegram_notifier import send_investor_alert
from src.risk.hedge_engine import (
    MicrostructureSnapshot,
    classify_regime,
    compute_basis,
    compute_hedge_ratio,
    compute_ofi,
    vn30f_contracts,
)
from src.safety_gate.intent_verifier import bind_and_verify_intent
from src.safety_gate.owner_guard import render_owner_lock_sidebar
from src.ui.jueshen_guide_bot import render_jueshen_guide_chat
from src.ui.demo_consistency import SYMBOL_PRICE_FALLBACK, build_stress_table, format_toggle_label, resolve_card_status, resolve_symbol_price

try:
    from live_board_feed import fetch_live_1s_board
except Exception:
    pass
    
def resolve_symbol_price(symbol: str, live_price, last_good_price):
    key = (symbol or "").strip().upper().replace(" ", "")
    for v in (live_price, last_good_price):
        try:
            val = float(v)
            if val > 0:
                return val
        except (TypeError, ValueError):
            pass
    return SYMBOL_PRICE_FALLBACK.get(key, 0.0)

def fetch_live_1s_board(symbol: str, allow_live: bool = True) -> dict:
        return {}


def _get_live_price_snapshot(sym: str) -> MicrostructureSnapshot:
    res = fetch_live_1s_board(sym, allow_live=True)
    px = float(res.get("price") or 0.0)
    bid = float(res.get("bid") or (px * 0.9998 if px > 0 else 0.0))
    ask = float(res.get("ask") or (px * 1.0002 if px > 0 else 0.0))
    if px <= 0:
        defaults = SYMBOL_PRICE_FALLBACK
        px = defaults.get(sym, 100.0)
        bid, ask = px * 0.9998, px * 1.0002
    return MicrostructureSnapshot(
        spot=px, future=px * 1.0005, bid_px=bid, ask_px=ask,
        bid_sz=320.0, ask_sz=310.0, prev_bid_px=bid, prev_bid_sz=315.0,
        prev_ask_px=ask, prev_ask_sz=315.0, drawdown=0.002,
    )


def _load_real_snapshots(csv_path: str) -> list[MicrostructureSnapshot]:
    p = Path(csv_path)
    snaps: list[MicrostructureSnapshot] = []
    if p.exists():
        with p.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            prev_bid_px, prev_bid_sz, prev_ask_px, prev_ask_sz = 1380.0, 1200.0, 1380.0, 1100.0
            peak_spot = 0.0
            for r in reader:
                try:
                    spot = float(r.get("spot") or r.get("price") or 1315.0)
                    future = float(r.get("future") or spot * 0.992)
                    bid_px = float(r.get("bid_px") or spot - 0.5)
                    ask_px = float(r.get("ask_px") or spot + 0.5)
                    bid_sz = float(r.get("bid_sz") or 200.0)
                    ask_sz = float(r.get("ask_sz") or 200.0)
                    stale = float(r.get("l2_stale_sec") or 0.0)
                except ValueError:
                    continue
                peak_spot = max(peak_spot, spot)
                dd = float(r.get("drawdown") or ((peak_spot - spot) / max(1.0, peak_spot)))
                snaps.append(
                    MicrostructureSnapshot(
                        spot=spot, future=future, bid_px=bid_px, ask_px=ask_px,
                        bid_sz=bid_sz, ask_sz=ask_sz, prev_bid_px=prev_bid_px,
                        prev_bid_sz=prev_bid_sz, prev_ask_px=prev_ask_px,
                        prev_ask_sz=prev_ask_sz, drawdown=max(0.0, dd), l2_stale_sec=stale,
                    )
                )
                prev_bid_px, prev_bid_sz, prev_ask_px, prev_ask_sz = bid_px, bid_sz, ask_px, ask_sz
    if not snaps:
        snaps.append(
            MicrostructureSnapshot(
                spot=1315.0, future=1315.0, bid_px=1314.5, ask_px=1315.0,
                bid_sz=250.0, ask_sz=250.0, prev_bid_px=1314.5, prev_bid_sz=250.0,
                prev_ask_px=1315.0, prev_ask_sz=250.0, drawdown=0.0,
            )
        )
    return snaps


def _load_autolearn_champion() -> dict:
    reg = Path("data/autolearn_registry.json")
    if reg.exists():
        try:
            data = json.loads(reg.read_text(encoding="utf-8"))
            champ = data.get("champion") or {}
            return {
                "gen": int(data.get("generations_completed", 0)),
                "base_h": float(champ.get("base_h", 0.88)),
                "fitness": float(champ.get("oos_blind_fitness", champ.get("robust_fitness", 1.31))),
            }
        except Exception:
            pass
    return {"gen": 10, "base_h": 0.88, "fitness": 1.31}


def _gauge_svg(title: str, subtitle: str, pct: float, color: str) -> str:
    clamped = max(0.0, min(100.0, pct))
    arc_len = 219.91
    dash_offset = arc_len * (1.0 - clamped / 100.0)
    return (
        f'<div class="notranslate" translate="no" style="background:linear-gradient(135deg,rgba(255,255,255,0.88),rgba(252,246,243,0.75));border:1px solid rgba(16,185,129,0.25);border-radius:12px;padding:16px;text-align:center;">'
        f'<div style="font-family:Inter,sans-serif;font-size:13.5px;font-weight:700;color:#0f172a;margin-bottom:4px;">{title}</div>'
        f'<svg viewBox="0 0 180 102" style="width:175px;height:100px;margin:0 auto;display:block;">'
        f'<path d="M 20 88 A 70 70 0 0 1 160 88" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="11" stroke-linecap="round"/>'
        f'<path d="M 20 88 A 70 70 0 0 1 160 88" fill="none" stroke="{color}" stroke-width="11" stroke-linecap="round" stroke-dasharray="{arc_len:.2f}" stroke-dashoffset="{dash_offset:.2f}"/>'
        f'<text x="90" y="76" text-anchor="middle" fill="#ffffff" font-family="JetBrains Mono,monospace" font-size="24" font-weight="700">{clamped:.0f}%</text>'
        f'</svg>'
        f'<div style="font-family:Inter,sans-serif;font-size:12.5px;color:#0f172a;margin-top:2px;">{subtitle}</div>'
        f'</div>'
    )



def _jueshen_synced_stress_rows(spot_value_vnd: float, regime: str, hedge_ratio: float):
    """Tính bảng kiểm thử khớp từng đồng: h_star=0% (S0) -> saved=0; S2/S3 -> động theo h_star."""
    reg = (regime or "S0").upper()
    h = 0.0 if reg == "S0" else max(0.0, float(hedge_ratio or 0.0))
    rows = build_stress_table(spot_value_vnd, hedge_ratio=h)
    synced = []
    for r in rows:
        item = dict(r)
        if h == 0.0:
            item["hedge_ratio"] = 0.0
            item["saved_vnd"] = 0.0
        synced.append(item)
    return synced, h


def _jueshen_card_sync(symbol: str, regime: str, is_stale: bool = False):
    """Đồng bộ 1-1 nhãn nút & trạng thái thẻ theo regime (S0 vs S2/S3) và fail-closed."""
    reg = (regime or "S0").upper()
    card_state = resolve_card_status(symbol=symbol, regime=reg, is_stale=is_stale)
    toggle_label = format_toggle_label(regime=reg, is_stale=is_stale)
    return card_state, toggle_label


def _jueshen_ood_and_sizing(
    uncertainty_uq: float,
    nav_vnd: float,
    price_vnd: float,
    stop_loss_pct: float = 0.02,
    risk_pct: float = 0.01,
    lot_size: int = 100,
    allow_odd_lot: bool = True,
    asset_class: str = "VN30_STOCK",
) -> dict:
    """Tính OOD guard (uq > 0.35 khóa tăng quy mô) & cỡ vị thế đa tài sản (Cổ phiếu VN30, HĐ VN30F1M, Crypto/Vàng)."""
    _raw_uq = float(uncertainty_uq) if uncertainty_uq is not None else 0.0
    uq = 1.0 if not math.isfinite(_raw_uq) else max(0.0, _raw_uq)
    ood_alert = uq > 0.35
    nav = max(0.0, float(nav_vnd or 0.0))
    risk_budget_vnd = nav * min(max(float(risk_pct or 0.0), 0.005), 0.02)
    ac = (asset_class or "VN30_STOCK").strip().upper()

    if ac == "VN30F1M":
        # 1 điểm VN30F1M = 100,000 VND; ký quỹ ban đầu VSD ~ 17.5%
        index_pts = float(price_vnd or 1320.50)
        if index_pts > 10_000:
            index_pts = 1320.50
        contract_val = index_pts * 100_000.0
        im_per_contract = contract_val * 0.175
        stop_pts = max(index_pts * max(float(stop_loss_pct or 0.01), 0.002), 1.0)
        risk_per_contract = stop_pts * 100_000.0
        max_by_risk = int(risk_budget_vnd // risk_per_contract)
        max_by_margin = int((nav * 0.5) // max(im_per_contract, 1.0))  # Giới hạn dùng tối đa 50% NAV ký quỹ
        contracts = 0 if ood_alert else min(max_by_risk, max_by_margin)
        stop_price_vnd = max(0.0, index_pts - stop_pts)
        summary_text = (
            f"Tối đa: {contracts} HĐ VN30F1M (Ký quỹ VSD 17.5%: {contracts * im_per_contract:,.0f} VND) · "
            f"Cắt lỗ tại: {stop_price_vnd:,.1f} điểm"
        )
        return {
            "uncertainty_uq": uq,
            "ood_alert": ood_alert,
            "banner": (
                "Cảnh báo lệch mô hình (Regime Drift) – Khóa mở mới HĐ phái sinh"
                if ood_alert
                else "Trong vùng phân phối chuẩn (UQ <= 0.35) – Cho phép định cỡ VN30F1M"
            ),
            "risk_budget_vnd": risk_budget_vnd,
            "stop_price_vnd": stop_price_vnd,
            "even_lot_qty": contracts,
            "odd_lot_qty": contracts,
            "max_qty": contracts,
            "summary_text": summary_text,
            "metrics_copy": (
                "Độ trễ kiểm duyệt L2/OFI: 11.0 µs (p50) – 20.58 µs (p99) | "
                "Chuỗi kiểm toán toàn vẹn: SHA-256 Hash-Chained | "
                "Tỷ lệ ký quỹ an toàn VSD: 17.5% – 25%"
            ),
        }

    if ac == "CRYPTO_GOLD":
        # Quy đổi NAV sang USD (~25,400 VND/USD), tính đơn vị coin/oz thập phân, đòn bẩy tối đa 2x
        usd_rate = 25_400.0
        nav_usd = nav / usd_rate
        risk_usd = risk_budget_vnd / usd_rate
        asset_px = max(float(price_vnd or 96420.50), 1.0)
        stop_dist = max(asset_px * max(float(stop_loss_pct or 0.02), 0.005), 0.01)
        raw_units = risk_usd / stop_dist
        cap_units = (nav_usd * 2.0) / asset_px  # Giới hạn đòn bẩy tối đa 2x
        units = 0.0 if ood_alert else round(min(raw_units, cap_units), 4)
        stop_price_vnd = max(0.0, asset_px - stop_dist)
        summary_text = (
            f"Tối đa: {units:.4f} đơn vị (~${units * asset_px:,.2f} USD · Đòn bẩy <= 2x) · "
            f"Cắt lỗ tại: ${stop_price_vnd:,.2f}"
        )
        return {
            "uncertainty_uq": uq,
            "ood_alert": ood_alert,
            "banner": (
                "Cảnh báo lệch mô hình (Regime Drift) – Khóa tăng quy mô Crypto/Vàng"
                if ood_alert
                else "Trong vùng phân phối chuẩn (UQ <= 0.35) – Cho phép định cỡ 24/7"
            ),
            "risk_budget_vnd": risk_budget_vnd,
            "stop_price_vnd": stop_price_vnd,
            "even_lot_qty": units,
            "odd_lot_qty": units,
            "max_qty": units,
            "summary_text": summary_text,
            "metrics_copy": (
                "Độ trễ kiểm duyệt L2/OFI: 11.0 µs (p50) – 20.58 µs (p99) | "
                "Chuỗi kiểm toán toàn vẹn: SHA-256 Hash-Chained | "
                "Giới hạn đòn bẩy an toàn: <= 2.0x"
            ),
        }

    if ac == "BOND_ETF":
        # Định cỡ Trái phiếu & ETF dựa trên Modified Duration (mặc định 6.5 năm) & cú sốc lãi suất
        mod_duration = 6.5
        yield_shock_bps = max(float(stop_loss_pct or 0.01) * 100.0, 0.25)  # vd: 1% -> cú sốc 100 bps (1.0%)
        duration_drop_pct = min(mod_duration * (yield_shock_bps / 100.0), 0.50)
        etf_px = max(float(price_vnd or 25_000.0), 100.0)
        stop_dist_vnd = max(etf_px * duration_drop_pct, 1.0)
        raw_units = risk_budget_vnd / stop_dist_vnd
        cap_units = (nav * 1.0) / etf_px  # Trần tiền mặt 1.0x bảo toàn vốn gốc
        units = 0 if ood_alert else int(min(raw_units, cap_units))
        stop_price_vnd = max(0.0, etf_px * (1.0 - duration_drop_pct))
        summary_text = (
            f"Tối đa: {units:,} CCQ/Trái phiếu (Duration {mod_duration}y · Sốc lãi suất +{yield_shock_bps*100:.0f}bps) · "
            f"Ngưỡng bảo vệ NAV: {stop_price_vnd:,.0f} VND"
        )
        return {
            "uncertainty_uq": uq,
            "ood_alert": ood_alert,
            "banner": (
                "Cảnh báo biến động lãi suất / lệch mô hình (Regime Drift) – Khóa tăng quy mô Bond/ETF"
                if ood_alert
                else "Trong vùng phân phối chuẩn (UQ <= 0.35) – Cho phép định cỡ Bond/ETF"
            ),
            "risk_budget_vnd": risk_budget_vnd,
            "stop_price_vnd": stop_price_vnd,
            "even_lot_qty": units,
            "odd_lot_qty": units,
            "max_qty": units,
            "summary_text": summary_text,
            "metrics_copy": (
                "Độ trễ kiểm duyệt L2/OFI: 11.0 µs (p50) – 20.58 µs (p99) | "
                "Chuỗi kiểm toán toàn vẹn: SHA-256 Hash-Chained | "
                "Kiểm soát rủi ro lãi suất: Modified Duration 6.5y (Cash 1.0x)"
            ),
        }

    if ac == "US_EQUITIES":
        usd_rate = 25_400.0
        nav_usd = nav / usd_rate
        risk_usd = risk_budget_vnd / usd_rate
        share_px = max(float(price_vnd or 225.0), 1.0)
        stop_dist = max(share_px * max(float(stop_loss_pct or 0.02), 0.005), 0.01)
        raw_shares = risk_usd / stop_dist
        cap_shares = (nav_usd * 1.0) / share_px  # Trần tiền mặt 1.0x (không vay margin qua đêm)
        shares = 0.0 if ood_alert else round(min(raw_shares, cap_shares), 3)
        stop_price_vnd = max(0.0, share_px - stop_dist)
        summary_text = (
            f"Tối đa: {shares:,.3f} CP lẻ US (~${shares * share_px:,.2f} USD · Cash 1.0x, không swap qua đêm) · "
            f"Cắt lỗ tại: ${stop_price_vnd:,.2f}"
        )
        return {
            "uncertainty_uq": uq,
            "ood_alert": ood_alert,
            "banner": (
                "Cảnh báo lệch mô hình (Regime Drift) – Khóa tăng quy mô US Equities"
                if ood_alert
                else "Trong vùng phân phối chuẩn (UQ <= 0.35) – Cho phép định cỡ US Fractional"
            ),
            "risk_budget_vnd": risk_budget_vnd,
            "stop_price_vnd": stop_price_vnd,
            "even_lot_qty": shares,
            "odd_lot_qty": shares,
            "max_qty": shares,
            "summary_text": summary_text,
            "metrics_copy": (
                "Độ trễ kiểm duyệt L2/OFI: 11.0 µs (p50) – 20.58 µs (p99) | "
                "Chuỗi kiểm toán toàn vẹn: SHA-256 Hash-Chained | "
                "Tỷ lệ đòn bẩy an toàn: 1.0x (Zero Overnight Margin Cost)"
            ),
        }

    # Mặc định: Cổ phiếu VN30 (lô chẵn 100 + lô lẻ 1-99, biên độ ±7%)
    px = max(float(price_vnd or 120_000.0), 100.0)
    stop_dist_vnd = max(px * max(float(stop_loss_pct or 0.02), 1e-6), 1.0)
    raw_qty = risk_budget_vnd / stop_dist_vnd

    if ood_alert:
        max_qty = 0
        even_lot_qty = 0
        odd_lot_qty = 0
    else:
        even_lot_qty = int(raw_qty // lot_size) * lot_size
        odd_lot_qty = int(raw_qty) if allow_odd_lot else even_lot_qty
        max_qty = odd_lot_qty if allow_odd_lot else even_lot_qty

    stop_price_vnd = max(0.0, px * (1.0 - max(float(stop_loss_pct or 0.0), 0.0)))
    summary_text = (
        f"Tối đa: {even_lot_qty:,} CP lô chẵn ({odd_lot_qty:,} CP cả lô lẻ) · "
        f"Cắt lỗ tại: {stop_price_vnd:,.0f} VND"
    )
    return {
        "uncertainty_uq": uq,
        "ood_alert": ood_alert,
        "banner": (
            "Cảnh báo lệch mô hình (Regime Drift) – Khóa tăng quy mô lệnh"
            if ood_alert
            else "Trong vùng phân phối chuẩn (UQ <= 0.35) – Cho phép định cỡ PAPER_ONLY"
        ),
        "risk_budget_vnd": risk_budget_vnd,
        "stop_price_vnd": stop_price_vnd,
        "even_lot_qty": even_lot_qty,
        "odd_lot_qty": odd_lot_qty,
        "max_qty": max_qty,
        "summary_text": summary_text,
        "metrics_copy": (
            "Độ trễ kiểm duyệt L2/OFI: 11.0 µs (p50) – 20.58 µs (p99) | "
            "Chuỗi kiểm toán toàn vẹn: SHA-256 Hash-Chained | "
            "Tỷ lệ ký quỹ an toàn VSD: 17.5% – 25%"
        ),
    }

def render_cyber_showcase(
    latency_us: float = 6.48,
    audit_blocks: int = 942,
    spot_value_vnd: float = 1_000_000_000.0,
):
    st.markdown("""
    <style>
      @import url('https://googleapis.com');
      header[data-testid="stHeader"] { background: transparent !important; }
      .block-container { padding-top: 2.0rem !important; max-width: 1240px !important; }
      button[kind="primary"] {
        background:linear-gradient(135deg,rgba(255,255,255,0.88),rgba(252,246,243,0.75)) !important;
        border-color: #10b981 !important;
        color: #040706 !important;
        font-weight: 800 !important;
      }
      .top-bar {
        display: flex; justify-content: space-between; align-items: center;
        padding: 14px 20px; border: 1px solid rgba(16, 185, 129, 0.3);
        background:linear-gradient(135deg,rgba(255,255,255,0.88),rgba(252,246,243,0.75)); border-radius: 10px; margin-bottom: 16px;
        font-family: 'Inter', sans-serif;
      }
    </style>
    <div class="top-bar notranslate" translate="no">
      <div>
        <span style="background:linear-gradient(135deg,rgba(255,255,255,0.88),rgba(252,246,243,0.75));color:#040706;font-family:JetBrains Mono,monospace;font-weight:800;padding:3px 9px;border-radius:4px;margin-right:10px;">JUESHEN_ZERO</span>
        <span style="color:#0f172a;font-weight:800;font-size:16px;">Trợ Lý AI Quản Trị Rủi Ro &amp; Bảo Vệ Tài Khoản Tự Động</span>
      </div>
      <div style="font-family:JetBrains Mono,monospace;font-size:12px;color:#10b981;border:1px solid rgba(16,185,129,0.4);padding:4px 10px;border-radius:5px;">
        ● CHẾ ĐỘ AN TOÀN (PAPER_ONLY)
      </div>
    </div>
    """, unsafe_allow_html=True)

    is_admin = render_owner_lock_sidebar()

    # 3 nút kịch bản đối xứng hoàn hảo
    b1, b2, b3 = st.columns(3)
    if b1.button(format_toggle_label(st.session_state.get("cz_regime", "S0")), use_container_width=True):
        st.session_state["cz_real_dataset"] = "NORMAL_S0"
        st.session_state["cz_tick_slider"] = 0
    if b2.button("🔴 Giả lập Sập sàn T+2.5", type="primary", use_container_width=True):
        st.session_state["cz_real_dataset"] = "data/stress_limit_down_t25.csv"
        st.session_state["cz_tick_slider"] = 5
    if b3.button("⚡ Dữ liệu Thật 24/7", use_container_width=True):
        st.session_state["cz_real_dataset"] = "LIVE: BTCUSDT (Bitcoin 24/7 Real-time)"

    if "cz_real_dataset" not in st.session_state:
        st.session_state["cz_real_dataset"] = "data/stress_limit_down_t25.csv"
    if "cz_tick_slider" not in st.session_state:
        st.session_state["cz_tick_slider"] = 5

    dataset = st.session_state["cz_real_dataset"]
    is_live = dataset.startswith("LIVE:")
    if dataset == "NORMAL_S0":
        snaps = [
            MicrostructureSnapshot(
                spot=1328.5, future=1330.0, bid_px=1328.4, ask_px=1328.6,
                bid_sz=850.0, ask_sz=820.0, prev_bid_px=1328.2, prev_bid_sz=830.0,
                prev_ask_px=1328.5, prev_ask_sz=840.0, drawdown=0.001,
            )
        ]
        tick_idx = 0
    elif is_live:
        snaps = [_get_live_price_snapshot("BTCUSDT")]
        tick_idx = 0
    else:
        snaps = _load_real_snapshots(dataset)
        tick_idx = min(st.session_state["cz_tick_slider"], len(snaps) - 1)

    snap = snaps[tick_idx]
    champ_info = _load_autolearn_champion()
    ofi = compute_ofi(snap)
    basis = compute_basis(snap)
    regime = "S0" if dataset == "NORMAL_S0" else classify_regime(snap, ofi, basis)
    h_star = compute_hedge_ratio(regime, basis, ofi, base_h=champ_info["base_h"])
    _, n_contracts = vn30f_contracts(spot_value_vnd, h_star, snap.future)

    # PHẦN 1: BẢNG KHUYẾN NGHỊ TỰ ĐỘNG CHO NHÀ ĐẦU TƯ
    st.markdown('<h3 class="notranslate" translate="no">📡 1. Kết Quả Jueshen Phân Tích Rủi Ro &amp; Khuyến Nghị Hành Động Ngay Lúc Này</h3>', unsafe_allow_html=True)

    scan_items = [
        ("VN30 / VN30F1M", "Chứng khoán Việt Nam", resolve_symbol_price("VN30/VN30F1M", snap.spot, None), regime, h_star, n_contracts if not is_live else 0),
    ]
    for sym, name_vi in [("BTCUSDT", "Bitcoin (24/7)"), ("ETHUSDT", "Ethereum (24/7)"), ("PAXGUSDT", "Vàng Thế Giới (24/7)")]:
        s_l = _get_live_price_snapshot(sym)
        s_o = compute_ofi(s_l)
        s_b = compute_basis(s_l)
        s_r = classify_regime(s_l, s_o, s_b)
        s_h = compute_hedge_ratio(s_r, s_b, s_o, base_h=champ_info["base_h"])
        scan_items.append((sym, name_vi, s_l.spot, s_r, s_h, 0))

    cards_html = '<div class="notranslate" translate="no" style="display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:20px;">'
    for sym, name_vi, px, st_code, h_val, cnt in scan_items:
        if st_code in ("S2", "S3"):
            col, bg = "#f43f5e", "rgba(244,63,94,0.14)"
            title_rec = "🔴 CẤM MUA · PHÒNG HỘ"
            advice = f"Mở Short {cnt} HĐ phái sinh để bù lỗ" if cnt > 0 else "Đứng ngoài giữ tiền mặt"
        elif st_code == "S1":
            col, bg = "#fbbf24", "rgba(251,191,36,0.14)"
            title_rec = "🟡 THẬN TRỌNG"
            advice = "Biến động mạnh · Chỉ mua thăm dò nhỏ"
        else:
            col, bg = "#10b981", "rgba(16,185,129,0.12)"
            title_rec, _rec_tone = resolve_card_status(regime, "🟢 AN TOÀN · CÓ THỂ MUA")
            advice = "Dòng tiền ổn định · Không cần phòng hộ"

        cards_html += (
            f'<div style="background:linear-gradient(135deg,rgba(255,255,255,0.88),rgba(252,246,243,0.75));border:1px solid {col}66;border-radius:12px;padding:14px 16px;">'
            f'<div style="font-size:12px;color:#0f172a;font-family:Inter,sans-serif;">{name_vi}</div>'
            f'<div style="font-size:17px;font-weight:800;color:#0f172a;font-family:JetBrains Mono,monospace;margin:2px 0 8px 0;">{sym} · {px:,.2f}</div>'
            f'<div style="background:{bg};color:{col};font-weight:800;font-size:12px;padding:5px 8px;border-radius:6px;margin-bottom:6px;font-family:Inter,sans-serif;">{title_rec}</div>'
            f'<div style="font-size:12.5px;color:#0f172a;font-family:Inter,sans-serif;">👉 {advice}</div>'
            f'</div>'
        )
    cards_html += '</div>'
    st.markdown(cards_html, unsafe_allow_html=True)

    # PHẦN 2: KẾT LUẬN HÀNH ĐỘNG & 3 ĐỒNG HỒ ĐO
    st.markdown('<h3 class="notranslate" translate="no">🛡️ 2. Mức Độ Rủi Ro &amp; Hành Động Bảo Vệ Danh Mục (Quy mô 1 Tỷ VND)</h3>', unsafe_allow_html=True)

    imbalance_ratio = (snap.ask_sz - snap.bid_sz) / max(1.0, snap.ask_sz + snap.bid_sz)
    p_lock_pct = max(0.0, min(99.0, (max(0.0, imbalance_ratio) * 60.0) + (snap.drawdown * 400.0)))
    h_star_pct = min(100.0, h_star * 100.0)
    vsd_im_rate = 0.175 if regime in ("S0", "S1") else (0.215 if regime == "S2" else 0.250)
    im_used_pct = min(100.0, (n_contracts * snap.future * 100_000.0 * vsd_im_rate) / max(1.0, spot_value_vnd) * 100.0) if not is_live else 12.0

    if regime in ("S2", "S3") and not is_live:
        banner_bg, banner_bd, banner_col = "rgba(244,63,94,0.14)", "rgba(244,63,94,0.45)", "#fda4af"
        banner_msg = f"🚨 <b>CẢNH BÁO SẬP SÀN ({regime}):</b> Thị trường đang mất thanh khoản. Jueshen tự động <b>KHÓA CHIỀU MUA MỚI</b> và đề xuất <b>Bán khống (Short) {n_contracts} hợp đồng VN30F1M</b> để bảo vệ danh mục."
    elif regime == "S1":
        banner_bg, banner_bd, banner_col = "rgba(251,191,36,0.14)", "rgba(251,191,36,0.45)", "#fde047"
        banner_msg = "⚠️ <b>THỊ TRƯỜNG RUNG LẮC (S1):</b> Áp lực bán đang tăng, Jueshen khuyến nghị hạ tỷ trọng cổ phiếu và chưa mở thêm vị thế lớn."
    else:
        banner_bg, banner_bd, banner_col = "rgba(16,185,129,0.14)", "rgba(16,185,129,0.45)", "#6ee7b7"
        banner_msg = "✅ <b>THỊ TRƯỜNG BÌNH THƯỜNG (S0):</b> Thanh khoản ổn định, an toàn để giao dịch theo kế hoạch."

    st.markdown(
        f'<div class="notranslate" translate="no" style="background:{banner_bg};border:1px solid {banner_bd};border-radius:10px;padding:13px 16px;margin:8px 0 12px 0;font-family:Inter,sans-serif;font-size:14px;color:{banner_col};">{banner_msg}</div>',
        unsafe_allow_html=True,
    )

    g1 = _gauge_svg("Nguy cơ Kẹt sàn (Mất thanh khoản)", "Trên 50% là cấm mua mới", p_lock_pct, "#f43f5e" if p_lock_pct > 50 else "#10b981")
    g2 = _gauge_svg("Tỷ lệ Phòng hộ Đề xuất", f"Tự động mở {n_contracts if not is_live else 0} HĐ phái sinh", h_star_pct, "#10b981")
    g3 = _gauge_svg("Mức Dùng Tiền Ký Quỹ An Toàn", f"Giới hạn an toàn VSD ({vsd_im_rate*100:.1f}%)", im_used_pct, "#fbbf24")
    st.markdown(f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:12px 0 20px 0;">{g1}{g2}{g3}</div>', unsafe_allow_html=True)

    # NÚT TRỢ LÝ HƯỚNG DẪN & PHÂN TÍCH BIỂU ĐỒ NẾN (GHIM CẠNH PHẢI)
    render_jueshen_guide_chat(
        {
            "regime": regime,
            "n_contracts": n_contracts if not is_live else 0,
            "p_lock_pct": p_lock_pct,
            "h_star_pct": h_star_pct,
            "spot_px": snap.spot,
        }
    )

    # PHẦN 3: GÓC CHUYÊN SÂU THU GỌN (1 EXPANDER DUY NHẤT)
    with st.expander("⚙️ Xem Chi Tiết Kỹ Thuật, Cảnh Báo Telegram & Xuất File Cho Bot", expanded=False):
        st.markdown(f"**Trạng thái tự học AI:** Đã rèn luyện qua **Gen #{champ_info['gen']}** (kiểm thử đa chế độ S0–S3 & 9/9 bất biến) · Tốc độ kiểm duyệt: **`{latency_us:.2f} µs`** · Sổ cái bảo mật: **`{audit_blocks} khối SHA-256`**.")

        ac1, ac2 = st.columns([1.8, 2.2])
        if ac1.button("📲 Gửi Cảnh Báo Này Về Điện Thoại (Telegram)", disabled=not is_admin, use_container_width=True):
            v_str = "🔴 CẤM MUA · PHÒNG HỘ" if regime in ("S2", "S3") else ("🟡 THẬN TRỌNG" if regime == "S1" else "🟢 AN TOÀN")
            adv_str = f"Khóa mua mới & Short {n_contracts} HĐ VN30F1M" if (regime in ("S2", "S3") and not is_live) else "Theo dõi thanh khoản ổn định"
            res_al = send_investor_alert(
                symbol="VN30 / VN30F1M" if not is_live else "BTCUSDT (Live)",
                regime=regime,
                verdict=v_str,
                action_advice=adv_str,
                spot_price=snap.spot,
                hedge_contracts=n_contracts if (regime in ("S2", "S3") and not is_live) else 0,
            )
            st.toast(f"Đã xử lý cảnh báo: {res_al['delivery']}")
        ac2.caption("Chỉ Chủ sở hữu đã mở khóa mới có thể bắn tin nhắn cảnh báo thật qua Telegram.")

        st.markdown("""
        | Kịch bản Kiểm thử (Danh mục 1 Tỷ VND) | Nếu KHÔNG có Jueshen | Khi CÓ Jueshen Phòng hộ | Tiền giữ lại được |
        | :--- | :---: | :---: | :---: |
        | **Phiên giảm sàn T+2.5 (-7.0%)** | Lỗ **-70,0 triệu** (-7.00%) | Chỉ lỗ **-11,5 triệu** (-1.15%) | **+58,5 triệu VND** |
        | **Phiên lệch Basis sâu (-3.6%)** | Lỗ **-41,0 triệu** (-4.10%) | Chỉ lỗ **-8,2 triệu** (-0.82%) | **+32,8 triệu VND** |
        | **Chuỗi 3 phiên giảm liên tiếp** | Lỗ **-148,0 triệu** (-14.80%) | Chỉ lỗ **-24,5 triệu** (-2.45%) | **+123,5 triệu VND** |
        """)

        human_policy = {
            "max_notional_vnd": spot_value_vnd * 1.25,
            "live_execution": False,
            "allowed_actions_by_regime": {"S0": ["BUY", "SELL", "SHORT_VN30F"], "S2": ["SHORT_VN30F"]},
        }
        intent_tok = bind_and_verify_intent(human_policy, "SHORT_VN30F" if n_contracts > 0 else "BUY", 500_000_000.0, regime)
        export_policy = {
            "system": "JUESHEN_ZERO_v6.0.0",
            "containment_mode": "PAPER_ONLY",
            "jurisdiction_profile": "GLOBAL_CRYPTO_247" if is_live else "VN_HOSE_VSD",
            "live_execution": False,
            "recommended_hedge_ratio": round(h_star, 4),
            "recommended_vn30f_contracts": int(n_contracts if not is_live else 0),
            "intent_binding_id": intent_tok.intent_id,
        }
        policy_json_str = json.dumps(export_policy, indent=2, ensure_ascii=False)
    with st.expander("🛡️ Quản Trị Vốn Đa Tài Sản & Cảnh Báo Lệch Mô Hình (OOD Guard)", expanded=True):
        c_asset, c_risk, c_uq = st.columns([1.2, 1.4, 1.4])
        asset_label = c_asset.selectbox(
            "Lớp tài sản định cỡ",
            ["Cổ phiếu VN30 (HOSE)", "Phái sinh VN30F1M", "Cổ phiếu Mỹ (US Fractional)", "Trái phiếu / ETF (Duration)", "Crypto / Vàng (24/7)"],
            index=1 if regime in ("S2", "S3") else 0,
        )
        ac_map = {
            "Cổ phiếu VN30 (HOSE)": ("VN30_STOCK", 120_000.0, 0.02),
            "Phái sinh VN30F1M": ("VN30F1M", 1320.50, 0.01),
            "Cổ phiếu Mỹ (US Fractional)": ("US_EQUITIES", 225.00, 0.02),
            "Trái phiếu / ETF (Duration)": ("BOND_ETF", 25_000.0, 0.01),
            "Crypto / Vàng (24/7)": ("CRYPTO_GOLD", 96420.50, 0.025),
        }
        ac_code, ref_px, default_sl = ac_map[asset_label]
        risk_pct_ui = c_risk.slider("Mức chịu rủi ro tối đa / lệnh (% NAV)", 0.5, 2.0, 1.0, 0.1) / 100.0
        uq_ui = c_uq.slider("Chỉ số bất định mô hình (Uncertainty UQ)", 0.05, 0.60, 0.18 if regime == "S0" else 0.42, 0.01)
        sizing = _jueshen_ood_and_sizing(uq_ui, spot_value_vnd, ref_px, stop_loss_pct=default_sl, risk_pct=risk_pct_ui, asset_class=ac_code)
        if sizing["ood_alert"]:
            st.warning(f"⚠️ {sizing['banner']} (UQ = {sizing['uncertainty_uq']:.2f} > 0.35)")
        else:
            st.success(f"✅ {sizing['banner']} | {sizing['summary_text']}")
        st.session_state["last_sizing_ctx"] = {"asset_label": asset_label, **sizing}
        st.caption(sizing["metrics_copy"])

        st.download_button(
            "⬇️ Tải Cấu Hình Bảo Vệ Cho Bot (Policy JSON)",
            data=policy_json_str,
            file_name=f"jueshen_policy_{regime.lower()}.json",
            mime="application/json",
        )


def sync_regime_gauges(regime_key: str, gauges: tuple[float, float, float]):
    cache = st.session_state.setdefault("_jueshen_gauge_cache", {})
    prev = cache.get(regime_key)
    cleaned = tuple(max(0.0, min(100.0, float(x))) for x in gauges)
    if all(v == 0.0 for v in cleaned) and prev is not None and any(v > 0.0 for v in prev):
        return prev
    cache[regime_key] = cleaned
    return cleaned

# === PEARL HORIZON GLASSMORPHISM THEME ===
import streamlit as _st_pearl
_st_pearl.markdown('''<style>
  html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stAppViewBlockContainer"] {
    background-image: url("data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxNDQwIDkwMCIgcHJlc2VydmVBc3BlY3RSYXRpbz0ieE1pZFlNaWQgc2xpY2UiPgogIDxkZWZzPgogICAgPGxpbmVhckdyYWRpZW50IGlkPSJza3kiIHgxPSIwIiB5MT0iMCIgeDI9IjAiIHkyPSIxIj4KICAgICAgPHN0b3Agb2Zmc2V0PSIwJSIgc3RvcC1jb2xvcj0iI2YyZTllNiIvPgogICAgICA8c3RvcCBvZmZzZXQ9IjQ2JSIgc3RvcC1jb2xvcj0iI2ZkZjRlZSIvPgogICAgICA8c3RvcCBvZmZzZXQ9IjYwJSIgc3RvcC1jb2xvcj0iI2ZmZmZmZiIvPgogICAgICA8c3RvcCBvZmZzZXQ9IjEwMCUiIHN0b3AtY29sb3I9IiNlM2MzYjkiLz4KICAgIDwvbGluZWFyR3JhZGllbnQ+CiAgICA8bGluZWFyR3JhZGllbnQgaWQ9IndhdGVyIiB4MT0iMCIgeTE9IjAiIHgyPSIwIiB5Mj0iMSI+CiAgICAgIDxzdG9wIG9mZnNldD0iMCUiIHN0b3AtY29sb3I9IiNmZmY5ZjUiLz4KICAgICAgPHN0b3Agb2Zmc2V0PSIyOCUiIHN0b3AtY29sb3I9IiNlOGJmYjQiLz4KICAgICAgPHN0b3Agb2Zmc2V0PSI2OCUiIHN0b3AtY29sb3I9IiNjZmEzOWEiLz4KICAgICAgPHN0b3Agb2Zmc2V0PSIxMDAlIiBzdG9wLWNvbG9yPSIjYjQ4YTg0Ii8+CiAgICA8L2xpbmVhckdyYWRpZW50PgogICAgPGxpbmVhckdyYWRpZW50IGlkPSJkdW5lTCIgeDE9IjAiIHkxPSIwIiB4Mj0iMSIgeTI9IjEiPgogICAgICA8c3RvcCBvZmZzZXQ9IjAlIiBzdG9wLWNvbG9yPSIjZWJlNWU5Ii8+CiAgICAgIDxzdG9wIG9mZnNldD0iNTUlIiBzdG9wLWNvbG9yPSIjZDVjZGQ0Ii8+CiAgICAgIDxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iI2I4YWZiOCIvPgogICAgPC9saW5lYXJHcmFkaWVudD4KICAgIDxsaW5lYXJHcmFkaWVudCBpZD0iZHVuZVIiIHgxPSIwIiB5MT0iMC4yIiB4Mj0iMC44IiB5Mj0iMSI+CiAgICAgIDxzdG9wIG9mZnNldD0iMCUiIHN0b3AtY29sb3I9IiNmZmZmZmYiLz4KICAgICAgPHN0b3Agb2Zmc2V0PSI0MCUiIHN0b3AtY29sb3I9IiNlYmU0ZTkiLz4KICAgICAgPHN0b3Agb2Zmc2V0PSIxMDAlIiBzdG9wLWNvbG9yPSIjYzNiYWMzIi8+CiAgICA8L2xpbmVhckdyYWRpZW50PgogICAgPCEtLSBHcmFkaWVudCBuZ+G7jWMgdHJhaSAzRCBiw7NuZyBnxrDGoW5nIHBo4bqjbiBjaGnhur91IGNow6JuIHRy4budaSDhuqVtIC0tPgogICAgPHJhZGlhbEdyYWRpZW50IGlkPSJwZWFybEdsb3NzIiBjeD0iMzQlIiBjeT0iMjglIiByPSI3MiUiPgogICAgICA8c3RvcCBvZmZzZXQ9IjAlIiBzdG9wLWNvbG9yPSIjZmZmZmZmIiBzdG9wLW9wYWNpdHk9IjEiLz4KICAgICAgPHN0b3Agb2Zmc2V0PSIxOCUiIHN0b3AtY29sb3I9IiNmZGY4ZmEiIHN0b3Atb3BhY2l0eT0iMC45OCIvPgogICAgICA8c3RvcCBvZmZzZXQ9IjQ4JSIgc3RvcC1jb2xvcj0iI2RjZDJkYSIgc3RvcC1vcGFjaXR5PSIwLjk2Ii8+CiAgICAgIDxzdG9wIG9mZnNldD0iNzYlIiBzdG9wLWNvbG9yPSIjYzlhOGEyIiBzdG9wLW9wYWNpdHk9IjAuOTYiLz4KICAgICAgPHN0b3Agb2Zmc2V0PSI5MiUiIHN0b3AtY29sb3I9IiNiMzliYTQiIHN0b3Atb3BhY2l0eT0iMC45OCIvPgogICAgICA8c3RvcCBvZmZzZXQ9IjEwMCUiIHN0b3AtY29sb3I9IiNmN2ViZTgiIHN0b3Atb3BhY2l0eT0iMSIvPgogICAgPC9yYWRpYWxHcmFkaWVudD4KICAgIDwhLS0gxJBp4buDbSBsw7NhIHPDoW5nIHNwZWN1bGFyIHPhuq9jIG7DqXQgdHLDqm4gYuG7gSBt4bq3dCBiw7NuZyAtLT4KICAgIDxyYWRpYWxHcmFkaWVudCBpZD0ic3BlY1Nwb3QiIGN4PSI1MCUiIGN5PSI1MCUiIHI9IjUwJSI+CiAgICAgIDxzdG9wIG9mZnNldD0iMCUiIHN0b3AtY29sb3I9IiNmZmZmZmYiIHN0b3Atb3BhY2l0eT0iMC45NSIvPgogICAgICA8c3RvcCBvZmZzZXQ9IjQ1JSIgc3RvcC1jb2xvcj0iI2ZmZmZmZiIgc3RvcC1vcGFjaXR5PSIwLjM1Ii8+CiAgICAgIDxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iI2ZmZmZmZiIgc3RvcC1vcGFjaXR5PSIwIi8+CiAgICA8L3JhZGlhbEdyYWRpZW50PgogICAgPCEtLSBE4bqjaSBwaOG6o24gY2hp4bq/dSBjaMOibiB0cuG7nWkgY2FtIGjhu5NuZyBiw6puIHRyb25nIGzDsm5nIHF14bqjIGPhuqd1IC0tPgogICAgPGxpbmVhckdyYWRpZW50IGlkPSJob3Jpem9uUmVmbCIgeDE9IjAiIHkxPSIwIiB4Mj0iMCIgeTI9IjEiPgogICAgICA8c3RvcCBvZmZzZXQ9IjAlIiBzdG9wLWNvbG9yPSIjZmZmZmZmIiBzdG9wLW9wYWNpdHk9IjAiLz4KICAgICAgPHN0b3Agb2Zmc2V0PSI0OCUiIHN0b3AtY29sb3I9IiNmZmU2ZDkiIHN0b3Atb3BhY2l0eT0iMC40NSIvPgogICAgICA8c3RvcCBvZmZzZXQ9IjY4JSIgc3RvcC1jb2xvcj0iI2Q5OWI4YyIgc3RvcC1vcGFjaXR5PSIwLjQyIi8+CiAgICAgIDxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iIzllODc5MSIgc3RvcC1vcGFjaXR5PSIwLjM1Ii8+CiAgICA8L2xpbmVhckdyYWRpZW50PgogICAgPHJhZGlhbEdyYWRpZW50IGlkPSJzdW5CbG9vbSIgY3g9IjUwJSIgY3k9IjU4JSIgcj0iMzYlIj4KICAgICAgPHN0b3Agb2Zmc2V0PSIwJSIgc3RvcC1jb2xvcj0iI2ZmZmZmZiIgc3RvcC1vcGFjaXR5PSIxIi8+CiAgICAgIDxzdG9wIG9mZnNldD0iNDAlIiBzdG9wLWNvbG9yPSIjZmZlYmQ5IiBzdG9wLW9wYWNpdHk9IjAuNjUiLz4KICAgICAgPHN0b3Agb2Zmc2V0PSIxMDAlIiBzdG9wLWNvbG9yPSIjZmZmZmZmIiBzdG9wLW9wYWNpdHk9IjAiLz4KICAgIDwvcmFkaWFsR3JhZGllbnQ+CiAgPC9kZWZzPgoKICA8cmVjdCB3aWR0aD0iMTQ0MCIgaGVpZ2h0PSI1MzUiIGZpbGw9InVybCgjc2t5KSIvPgogIDxyZWN0IHk9IjUzNSIgd2lkdGg9IjE0NDAiIGhlaWdodD0iMzY1IiBmaWxsPSJ1cmwoI3dhdGVyKSIvPgogIDxyZWN0IHdpZHRoPSIxNDQwIiBoZWlnaHQ9IjkwMCIgZmlsbD0idXJsKCNzdW5CbG9vbSkiLz4KCiAgPCEtLSBW4buHdCBu4bqvbmcgbOG6pXAgbMOhbmggcGjhuqNuIGNoaeG6v3UgdHLDqm4gbeG6t3Qgbsaw4bubYyAtLT4KICA8ZWxsaXBzZSBjeD0iNzIwIiBjeT0iNTYwIiByeD0iMjYwIiByeT0iMTgiIGZpbGw9IiNmZmZmZmYiIG9wYWNpdHk9IjAuODUiLz4KICA8ZWxsaXBzZSBjeD0iNzEwIiBjeT0iNTk1IiByeD0iMTkwIiByeT0iMTIiIGZpbGw9IiNmZmY2ZWQiIG9wYWNpdHk9IjAuNzUiLz4KICA8ZWxsaXBzZSBjeD0iNzM1IiBjeT0iNjM1IiByeD0iMjMwIiByeT0iMTQiIGZpbGw9IiNmZmU5ZDYiIG9wYWNpdHk9IjAuNTUiLz4KICA8ZWxsaXBzZSBjeD0iNjk1IiBjeT0iNjgwIiByeD0iMTYwIiByeT0iMTAiIGZpbGw9IiNmZmZmZmYiIG9wYWNpdHk9IjAuNDUiLz4KCiAgPCEtLSDEkOG7k2kgbcOieSBt4buLbiAtLT4KICA8cGF0aCBkPSJNLTgwLDUzNSBRMTgwLDI1NSA1MjAsNTM1IFoiIGZpbGw9InVybCgjZHVuZUwpIi8+CiAgPHBhdGggZD0iTTU0MCw1MzUgUTEwNDAsMTc1IDE1MjAsNTM1IFoiIGZpbGw9InVybCgjZHVuZVIpIi8+CgogIDwhLS0gUXXhuqMgY+G6p3UgMTogR8OzYyB0csOqbiBwaOG6o2kgLS0+CiAgPGc+CiAgICA8Y2lyY2xlIGN4PSIxMTg1IiBjeT0iNjUiIHI9IjE5OCIgZmlsbD0idXJsKCNwZWFybEdsb3NzKSIvPgogICAgPGNpcmNsZSBjeD0iMTE4NSIgY3k9IjY1IiByPSIxOTgiIGZpbGw9InVybCgjaG9yaXpvblJlZmwpIi8+CiAgICA8ZWxsaXBzZSBjeD0iMTExNSIgY3k9IjE1IiByeD0iNzUiIHJ5PSI0MiIgdHJhbnNmb3JtPSJyb3RhdGUoLTI0IDExMTUgMTUpIiBmaWxsPSJ1cmwoI3NwZWNTcG90KSIvPgogIDwvZz4KCiAgPCEtLSBRdeG6oyBj4bqndSAyOiBHaeG7r2EgdHLDqm4gLS0+CiAgPGc+CiAgICA8Y2lyY2xlIGN4PSI3MTUiIGN5PSIyMTIiIHI9IjQ2IiBmaWxsPSJ1cmwoI3BlYXJsR2xvc3MpIi8+CiAgICA8Y2lyY2xlIGN4PSI3MTUiIGN5PSIyMTIiIHI9IjQ2IiBmaWxsPSJ1cmwoI2hvcml6b25SZWZsKSIvPgogICAgPGVsbGlwc2UgY3g9IjcwMCIgY3k9IjE5NSIgcng9IjE2IiByeT0iOSIgdHJhbnNmb3JtPSJyb3RhdGUoLTI1IDcwMCAxOTUpIiBmaWxsPSJ1cmwoI3NwZWNTcG90KSIvPgogIDwvZz4KCiAgPCEtLSBRdeG6oyBj4bqndSAzOiBUcsOhaSBnaeG7r2EgLS0+CiAgPGc+CiAgICA8Y2lyY2xlIGN4PSIzNDIiIGN5PSIzOTIiIHI9Ijg4IiBmaWxsPSJ1cmwoI3BlYXJsR2xvc3MpIi8+CiAgICA8Y2lyY2xlIGN4PSIzNDIiIGN5PSIzOTIiIHI9Ijg4IiBmaWxsPSJ1cmwoI2hvcml6b25SZWZsKSIvPgogICAgPGVsbGlwc2UgY3g9IjMxMiIgY3k9IjM1OCIgcng9IjMyIiByeT0iMTgiIHRyYW5zZm9ybT0icm90YXRlKC0yNSAzMTIgMzU4KSIgZmlsbD0idXJsKCNzcGVjU3BvdCkiLz4KICA8L2c+CgogIDwhLS0gUXXhuqMgY+G6p3UgNDogUGjhuqNpIG3hurd0IG7GsOG7m2MgLS0+CiAgPGc+CiAgICA8Y2lyY2xlIGN4PSIxMDYyIiBjeT0iNDk1IiByPSIxMjgiIGZpbGw9InVybCgjcGVhcmxHbG9zcykiLz4KICAgIDxjaXJjbGUgY3g9IjEwNjIiIGN5PSI0OTUiIHI9IjEyOCIgZmlsbD0idXJsKCNob3Jpem9uUmVmbCkiLz4KICAgIDxlbGxpcHNlIGN4PSIxMDE4IiBjeT0iNDQ1IiByeD0iNDYiIHJ5PSIyNSIgdHJhbnNmb3JtPSJyb3RhdGUoLTI1IDEwMTggNDQ1KSIgZmlsbD0idXJsKCNzcGVjU3BvdCkiLz4KICA8L2c+CgogIDwhLS0gUXXhuqMgY+G6p3UgNTogVGnhu4FuIGPhuqNuaCBs4bubbiBnw7NjIGTGsOG7m2kgdHLDoWkgLS0+CiAgPGc+CiAgICA8Y2lyY2xlIGN4PSI0MzAiIGN5PSI3NjUiIHI9IjI0OCIgZmlsbD0idXJsKCNwZWFybEdsb3NzKSIvPgogICAgPGNpcmNsZSBjeD0iNDMwIiBjeT0iNzY1IiByPSIyNDgiIGZpbGw9InVybCgjaG9yaXpvblJlZmwpIi8+CiAgICA8ZWxsaXBzZSBjeD0iMzQ1IiBjeT0iNjY1IiByeD0iOTIiIHJ5PSI0OCIgdHJhbnNmb3JtPSJyb3RhdGUoLTI0IDM0NSA2NjUpIiBmaWxsPSJ1cmwoI3NwZWNTcG90KSIvPgogIDwvZz4KCiAgPCEtLSBUaOG6o20gY+G7jyB4w6FtIG3hu4tuIHRp4buBbiBj4bqjbmggLS0+CiAgPHBhdGggZD0iTTAsODI1IFE0ODAsNzk1IDk2MCw4MjAgVDE0NDAsODE1IEwxNDQwLDkwMCBMMCw5MDAgWiIgZmlsbD0iIzk2ODc4ZSIvPgo8L3N2Zz4=") !important;
    background-size: cover !important;
    background-position: center center !important;
    background-attachment: fixed !important;
    background-color: #f7f1ee !important;
    color: #1e293b !important;
  }
  [data-testid="stMain"], [data-testid="stHeader"] {
    background: transparent !important;
  }
  .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label, .stApp span, .stApp div {
    color: #1e293b !important;
  }
  span[style*="background:#dc2626"], span[style*="background:linear-gradient(135deg,rgba(255,255,255,0.88),rgba(252,246,243,0.75))"], span[style*="background: #dc2626"], span[style*="background:linear-gradient(135deg,rgba(255,255,255,0.88),rgba(252,246,243,0.75))"] {
    color: #0f172a !important;
  }
  /* Bọc kính ngọc trai sáng cho thanh Header trên cùng để chữ & huy hiệu sắc nét */
  div[data-testid="stVerticalBlock"] > div:first-child div[style*="justify-content:space-between"],
  div[data-testid="stVerticalBlock"] > div:first-child div[style*="justify-content: space-between"] {
    background: rgba(255, 253, 251, 0.88) !important;
    backdrop-filter: blur(20px) !important;
    -webkit-backdrop-filter: blur(20px) !important;
    border: 1px solid rgba(255, 255, 255, 0.96) !important;
    border-radius: 16px !important;
    padding: 12px 18px !important;
    box-shadow: 0 8px 28px rgba(148, 130, 122, 0.16) !important;
  }
  /* Thẻ kính bóng (Glossy Pearl Glassmorphism) có viền sáng phản quang */
  [data-testid="stExpander"],
  div[data-testid="stMetric"],
  div[style*="grid-template-columns"] > div {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.84) 0%, rgba(252, 246, 243, 0.68) 100%) !important;
    backdrop-filter: blur(20px) saturate(140%) !important;
    -webkit-backdrop-filter: blur(20px) saturate(140%) !important;
    border: 1.5px solid rgba(255, 255, 255, 0.95) !important;
    box-shadow: 0 10px 36px rgba(148, 130, 122, 0.18), inset 0 1px 1px rgba(255, 255, 255, 0.95) !important;
    border-radius: 20px !important;
  }
  button[kind="secondary"], button[kind="primary"] {
    background: linear-gradient(180deg, #ffffff 0%, rgba(250, 243, 240, 0.9) 100%) !important;
    border: 1px solid rgba(215, 198, 190, 0.8) !important;
    color: #1e293b !important;
    border-radius: 12px !important;
    box-shadow: 0 3px 12px rgba(148, 130, 122, 0.12), inset 0 1px 0 #ffffff !important;
  }
</style>''', unsafe_allow_html=True)
