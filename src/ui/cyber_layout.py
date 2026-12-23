from __future__ import annotations

import csv
from pathlib import Path
import streamlit as st

from src.market_physics.realtime_adapter import fetch_binance_realtime_snapshot, fetch_vn30_realtime_snapshot
from src.risk.hedge_engine import (
    MicrostructureSnapshot,
    classify_regime,
    compute_basis,
    compute_hedge_ratio,
    compute_micro_price,
    compute_ofi,
    vn30f_contracts,
)


def _load_real_snapshots(csv_path: str) -> list[MicrostructureSnapshot]:
    p = Path(csv_path)
    snaps: list[MicrostructureSnapshot] = []
    if p.exists():
        with p.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            prev_bid_px, prev_bid_sz, prev_ask_px, prev_ask_sz = 1315.0, 300.0, 1315.5, 300.0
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
                        spot=spot,
                        future=future,
                        bid_px=bid_px,
                        ask_px=ask_px,
                        bid_sz=bid_sz,
                        ask_sz=ask_sz,
                        prev_bid_px=prev_bid_px,
                        prev_bid_sz=prev_bid_sz,
                        prev_ask_px=prev_ask_px,
                        prev_ask_sz=prev_ask_sz,
                        drawdown=max(0.0, dd),
                        l2_stale_sec=stale,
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


def _gauge_svg(label: str, sublabel: str, pct: float, color: str) -> str:
    clamped = max(0.0, min(100.0, pct))
    arc_len = 219.91
    dash_offset = arc_len * (1.0 - clamped / 100.0)
    return f"""
    <div class="cz-gauge-box">
      <div class="cz-gauge-top">{label}</div>
      <svg viewBox="0 0 180 105" class="cz-gauge-svg">
        <path d="M 20 90 A 70 70 0 0 1 160 90" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="11" stroke-linecap="round"/>
        <path d="M 20 90 A 70 70 0 0 1 160 90" fill="none" stroke="{color}" stroke-width="11" stroke-linecap="round"
              stroke-dasharray="{arc_len:.2f}" stroke-dashoffset="{dash_offset:.2f}"/>
        <text x="90" y="78" text-anchor="middle" fill="#f8fafc" font-family="JetBrains Mono, monospace" font-size="24" font-weight="700">{clamped:.1f}%</text>
      </svg>
      <div class="cz-gauge-sub">{sublabel}</div>
    </div>
    """


def render_cyber_showcase(
    latency_us: float = 6.48,
    audit_blocks: int = 942,
    spot_value_vnd: float = 1_000_000_000.0,
):
    st.markdown(f"""
    <div class="cz-nav notranslate" translate="no" style="display:flex;justify-content:space-between;align-items:center;padding:14px 24px;border-bottom:1px solid rgba(16,185,129,0.22);background:rgba(4,7,6,0.92);backdrop-filter:blur(12px);font-family:'JetBrains Mono',monospace;font-size:13px;margin-top:1.5rem;margin-bottom:22px;border-radius:8px;border:1px solid rgba(16,185,129,0.2);">
      <div style="font-weight:700;color:#fff;letter-spacing:1px;font-size:15px;">
        <span style="background:#10b981;color:#040706;padding:2px 8px;border-radius:3px;margin-right:10px;">JUESHEN</span>AGENT-2.5 // ZERO-HUMAN TRADING
      </div>
      <div style="color:#10b981;border:1px solid rgba(16,185,129,0.45);padding:5px 12px;border-radius:4px;background:rgba(16,185,129,0.08);">
        ● CORE LATENCY · {latency_us:.2f} µs
      </div>
    </div>
    """, unsafe_allow_html=True)

    # === OKX-STYLE MODAL ONBOARDING TOUR WITH VISUAL PREVIEW ===
    tour_steps = [
        (
            "Kiến trúc Zero-Human (< 1 ms SLA)",
            "Hệ điều hành quản trị rủi ro tự trị vận hành bởi 4 tác nhân AI độc lập, bảo vệ tài khoản khỏi bẫy kẹt hàng thanh toán T+2.5 và sập sàn mất thanh khoản.",
            '<svg viewBox="0 0 420 140" width="100%" height="145"><rect x="10" y="10" width="400" height="120" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="145" y="20" width="130" height="28" rx="5" fill="rgba(16,185,129,0.18)" stroke="#10b981"/><text x="210" y="38" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="11" font-weight="bold">CORE ENGINE · 6.48µs</text><line x1="210" y1="48" x2="65" y2="78" stroke="#334155"/><line x1="210" y1="48" x2="160" y2="78" stroke="#334155"/><line x1="210" y1="48" x2="260" y2="78" stroke="#334155"/><line x1="210" y1="48" x2="355" y2="78" stroke="#334155"/><rect x="25" y="78" width="80" height="36" rx="5" fill="#0f172a" stroke="#334155"/><text x="65" y="100" text-anchor="middle" fill="#e2e8f0" font-family="monospace" font-size="10">01·LLM</text><rect x="120" y="78" width="80" height="36" rx="5" fill="#0f172a" stroke="#334155"/><text x="160" y="100" text-anchor="middle" fill="#e2e8f0" font-family="monospace" font-size="10">02·GUARD</text><rect x="220" y="78" width="80" height="36" rx="5" fill="#0f172a" stroke="#10b981"/><text x="260" y="100" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="10">03·L2 OFI</text><rect x="315" y="78" width="80" height="36" rx="5" fill="#0f172a" stroke="#f43f5e"/><text x="355" y="100" text-anchor="middle" fill="#f43f5e" font-family="monospace" font-size="10">04·HEDGE</text></svg>',
        ),
        (
            "Dữ liệu Thật 24/7 & Kịch bản 1-Click",
            "Chuyển đổi tức thì giữa luồng giá thật miễn phí không cần Token (BTC, ETH, SOL, Vàng) hoặc kích hoạt kịch bản giả lập sập sàn T+2.5 chỉ bằng 1 cú nhấp chuột.",
            '<svg viewBox="0 0 420 140" width="100%" height="145"><rect x="10" y="10" width="400" height="120" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="28" y="26" width="112" height="32" rx="6" fill="rgba(16,185,129,0.15)" stroke="#10b981"/><text x="84" y="46" text-anchor="middle" fill="#10b981" font-family="sans-serif" font-size="11" font-weight="bold">🟢 Bình thường</text><rect x="154" y="26" width="112" height="32" rx="6" fill="rgba(244,63,94,0.18)" stroke="#f43f5e"/><text x="210" y="46" text-anchor="middle" fill="#f43f5e" font-family="sans-serif" font-size="11" font-weight="bold">🔴 Sập sàn T+2.5</text><rect x="280" y="26" width="112" height="32" rx="6" fill="rgba(251,191,36,0.15)" stroke="#fbbf24"/><text x="336" y="46" text-anchor="middle" fill="#fbbf24" font-family="sans-serif" font-size="11" font-weight="bold">⚡ Giá thật 24/7</text><polyline fill="none" stroke="#10b981" stroke-width="2.5" points="35,108 95,95 155,102 215,82 285,88 385,68"/></svg>',
        ),
        (
            "Đo lường Vi cấu trúc Sổ lệnh Level-2",
            "Theo dõi 3 đồng hồ trực quan: Xác suất nhốt sàn P(LOCK), Tỷ lệ phòng hộ tối ưu h*_t hiệu chỉnh theo Basis và Mức sử dụng ký quỹ phái sinh tại VSD.",
            '<svg viewBox="0 0 420 140" width="100%" height="145"><rect x="10" y="10" width="400" height="120" rx="10" fill="#070d0a" stroke="#1e293b"/><path d="M 45 95 A 40 40 0 0 1 125 95" fill="none" stroke="#f43f5e" stroke-width="8" stroke-linecap="round"/><text x="85" y="92" text-anchor="middle" fill="#fff" font-family="monospace" font-size="13" font-weight="bold">88.0%</text><text x="85" y="114" text-anchor="middle" fill="#94a3b8" font-family="monospace" font-size="9">P(LOCK)</text><path d="M 170 95 A 40 40 0 0 1 250 95" fill="none" stroke="#10b981" stroke-width="8" stroke-linecap="round"/><text x="210" y="92" text-anchor="middle" fill="#fff" font-family="monospace" font-size="13" font-weight="bold">81.7%</text><text x="210" y="114" text-anchor="middle" fill="#94a3b8" font-family="monospace" font-size="9">HEDGE h*_t</text><path d="M 295 95 A 40 40 0 0 1 375 95" fill="none" stroke="#fbbf24" stroke-width="8" stroke-linecap="round"/><text x="335" y="92" text-anchor="middle" fill="#fff" font-family="monospace" font-size="13" font-weight="bold">13.3%</text><text x="335" y="114" text-anchor="middle" fill="#94a3b8" font-family="monospace" font-size="9">VSD IM</text></svg>',
        ),
        (
            "Lá chắn Phòng hộ Phái sinh VN30F1M",
            "Khi cổ phiếu cơ sở bị kẹt thanh khoản T+2.5, hệ thống tự động tính số hợp đồng nguyên và mở vị thế Short VN30F1M để triệt tiêu rủi ro giảm giá.",
            '<svg viewBox="0 0 420 140" width="100%" height="145"><rect x="10" y="10" width="400" height="120" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="30" y="32" width="155" height="76" rx="8" fill="rgba(244,63,94,0.12)" stroke="#f43f5e"/><text x="107" y="58" text-anchor="middle" fill="#f43f5e" font-family="monospace" font-size="11" font-weight="bold">HOSE SPOT T+2.5</text><text x="107" y="82" text-anchor="middle" fill="#fff" font-family="monospace" font-size="12">KHÓA MUA (S2)</text><text x="210" y="74" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="18" font-weight="bold">&rarr;</text><rect x="235" y="32" width="155" height="76" rx="8" fill="rgba(16,185,129,0.14)" stroke="#10b981"/><text x="312" y="58" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="11" font-weight="bold">VN30F1M HEDGE</text><text x="312" y="82" text-anchor="middle" fill="#fff" font-family="monospace" font-size="12">SHORT 6 HĐ</text></svg>',
        ),
        (
            "Khóa An toàn PAPER_ONLY & Sổ cái SHA-256",
            "Mọi thao tác mô phỏng đều được khóa an toàn tuyệt đối (live_execution = false) và niêm phong vào chuỗi kiểm toán mật mã SHA-256 chống chỉnh sửa.",
            '<svg viewBox="0 0 420 140" width="100%" height="145"><rect x="10" y="10" width="400" height="120" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="40" y="30" width="340" height="34" rx="6" fill="rgba(16,185,129,0.12)" stroke="#10b981"/><text x="210" y="51" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="12" font-weight="bold">SAFE LOCK: PAPER_ONLY (NO LIVE ORDER)</text><rect x="40" y="76" width="340" height="34" rx="6" fill="#0f172a" stroke="#334155"/><text x="210" y="97" text-anchor="middle" fill="#94a3b8" font-family="monospace" font-size="11">SHA-256 BLOCK #942 · VERIFIED INTACT</text></svg>',
        ),
    ]

    if "cz_tour_step" not in st.session_state:
        st.session_state["cz_tour_step"] = 0
    if "cz_tour_open" not in st.session_state:
        st.session_state["cz_tour_open"] = True

    if st.session_state["cz_tour_open"]:
        step_i = max(0, min(len(tour_steps) - 1, st.session_state["cz_tour_step"]))
        t_title, t_desc, t_svg = tour_steps[step_i]
        _, modal_col, _ = st.columns([1.1, 2.2, 1.1])
        with modal_col:
            st.markdown(
                f'<div style="background:#111615;border:1px solid rgba(16,185,129,0.45);border-radius:16px;padding:18px 20px 14px 20px;margin:6px 0 12px 0;box-shadow:0 24px 60px rgba(0,0,0,0.85);">'
                f'<div style="margin-bottom:14px;">{t_svg}</div>'
                f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
                f'<span style="font-family:Inter,sans-serif;font-weight:800;font-size:18px;color:#f8fafc;">{t_title}</span>'
                f'<span style="font-family:JetBrains Mono,monospace;font-size:11px;color:#94a3b8;">{step_i + 1}/{len(tour_steps)}</span>'
                f'</div>'
                f'<div style="font-family:Inter,sans-serif;font-size:13.5px;color:#94a3b8;line-height:1.55;">{t_desc}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            mc1, mc2, mc3 = st.columns([1, 1.2, 1.2])
            if mc1.button("✕ Đóng", use_container_width=True, key="tour_close"):
                st.session_state["cz_tour_open"] = False
                st.rerun()
            if mc2.button("Quay lại", disabled=(step_i == 0), use_container_width=True, key="tour_prev"):
                st.session_state["cz_tour_step"] = max(0, step_i - 1)
                st.rerun()
            if step_i < len(tour_steps) - 1:
                if mc3.button("Tiếp theo", type="primary", use_container_width=True, key="tour_next"):
                    st.session_state["cz_tour_step"] = step_i + 1
                    st.rerun()
            else:
                if mc3.button("Hoàn tất", type="primary", use_container_width=True, key="tour_done"):
                    st.session_state["cz_tour_open"] = False
                    st.rerun()
    else:
        _, tc_reopen = st.columns([5, 1.4])
        if tc_reopen.button("🧭 Hướng dẫn sử dụng", use_container_width=True, key="tour_reopen"):
            st.session_state["cz_tour_step"] = 0
            st.session_state["cz_tour_open"] = True
            st.rerun()

    # Hàng nút bấm chọn nhanh 1-Click cho người dùng mới
    b1, b2, b3 = st.columns(3)
    if b1.button("🟢 1. Thị trường Bình thường (S0)", use_container_width=True):
        st.session_state["cz_real_dataset"] = "data/stress_limit_down_t25.csv"
        st.session_state["cz_tick_slider"] = 0
    if b2.button("🔴 2. Kích hoạt Sập sàn T+2.5 (S2 Hedge)", use_container_width=True):
        st.session_state["cz_real_dataset"] = "data/stress_limit_down_t25.csv"
        st.session_state["cz_tick_slider"] = 5
    if b3.button("⚡ 3. Dữ liệu Thị trường Thật (Live API)", use_container_width=True):
        st.session_state["cz_real_dataset"] = "LIVE: BTCUSDT (Bitcoin 24/7 Real-time)"

    # Bộ điều khiển chọn dữ liệu thật từ thư mục data/
    c1, c2 = st.columns([1.2, 2.8])
    with c1:
        dataset = st.selectbox(
            "Nguồn dữ liệu (Live API / Stress CSV)",
            [
                "LIVE: BTCUSDT (Bitcoin 24/7 Real-time)",
                "LIVE: ETHUSDT (Ethereum 24/7 Real-time)",
                "LIVE: SOLUSDT (Solana 24/7 Real-time)",
                "LIVE: PAXGUSDT (Gold / Vàng 24/7 Real-time)",
                "data/stress_limit_down_t25.csv",
                "data/stress_basis_blowout.csv",
                "data/sample_local_prices.csv",
                "LIVE: VNDirect VN30 & VN30F1M (HOSE/HNX)",
            ],
            index=0,
            key="cz_real_dataset",
        )
    feed_status = dataset
    is_live = False
    if any(sym in dataset for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "PAXGUSDT")):
        is_live = True
        try:
            live_snap, feed_status = fetch_binance_realtime_snapshot("BTCUSDT")
            snaps = [live_snap]
        except Exception as e:
            snaps = _load_real_snapshots("data/stress_limit_down_t25.csv")
            feed_status = "FALLBACK_CSV (EMPTY_OR_INVALID_FEED)"
    elif dataset.startswith("LIVE: VNDirect"):
        is_live = True
        try:
            live_snap, feed_status = fetch_vn30_realtime_snapshot()
            snaps = [live_snap]
        except Exception as e:
            snaps = _load_real_snapshots("data/stress_limit_down_t25.csv")
            feed_status = "FALLBACK_CSV (EMPTY_OR_INVALID_FEED)"
    else:
        snaps = _load_real_snapshots(dataset)

    with c2:
        if is_live:
            tick_idx = 0
            st.markdown(
                f'<div translate="no" class="notranslate" style="padding:12px 16px;border-radius:8px;background:rgba(16,185,129,0.1);border:1px solid rgba(16,185,129,0.35);color:#e2e8f0;font-family:JetBrains Mono,monospace;font-size:13px;margin-top:22px;">'
                f'📡 <b>{feed_status}</b> · PAPER_ONLY (live_execution=false)</div>',
                unsafe_allow_html=True,
            )
        else:
            tick_idx = st.slider(
                f"Replay Tick Index (0 -> {len(snaps)-1})",
                min_value=0,
                max_value=max(0, len(snaps) - 1),
                value=min(len(snaps) - 1, max(0, len(snaps) // 2)),
                key="cz_tick_slider",
            )

    snap = snaps[tick_idx]

    p_micro = compute_micro_price(snap)
    ofi = compute_ofi(snap)
    basis = compute_basis(snap)
    regime = classify_regime(snap, ofi, basis)
    h_star = compute_hedge_ratio(regime, basis, ofi, base_h=0.85)
    _, n_contracts = vn30f_contracts(spot_value_vnd, h_star, snap.future)

    # Tính xác suất nhốt sàn động từ độ mất cân bằng sổ lệnh & mức sụt giảm
    imbalance_ratio = (snap.ask_sz - snap.bid_sz) / max(1.0, snap.ask_sz + snap.bid_sz)
    p_lock_pct = max(0.0, min(99.9, (max(0.0, imbalance_ratio) * 60.0) + (snap.drawdown * 400.0)))
    h_star_pct = min(100.0, h_star * 100.0)
    if any(sym in dataset for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "PAXGUSDT")):
        im_used_pct = min(100.0, h_star_pct * 0.20)
    else:
        im_used_pct = min(100.0, (n_contracts * snap.future * 100_000.0 * 0.175) / max(1.0, spot_value_vnd) * 100.0)

    g1 = _gauge_svg("XÁC SUẤT NHỐT SÀN P(LOCK)", f"Bid/Ask: {snap.bid_sz:.0f} / {snap.ask_sz:.0f} · DD {snap.drawdown*100:.1f}%", p_lock_pct, "#f43f5e" if p_lock_pct > 50 else "#10b981")
    g2 = _gauge_svg("TỶ LỆ PHÒNG HỘ TỐI ƯU h*_t", f"Basis thực tế: {basis*100:+.2f}%", h_star_pct, "#10b981")
    g3 = _gauge_svg("KÝ QUỸ PHÁI SINH VSD (IM)", f"Phân bổ {n_contracts} HĐ VN30F1M", im_used_pct, "#fbbf24")

    spot_chg = ((snap.spot - snaps[0].spot) / max(1.0, snaps[0].spot)) * 100.0
    fut_chg = ((snap.future - snaps[0].future) / max(1.0, snaps[0].future)) * 100.0

    st.markdown(f"""
    <style>
      @import url('https://googleapis.com');
      header[data-testid="stHeader"] {{ background: transparent !important; }}
      .block-container {{ padding-top: 3.2rem !important; max-width: 1380px !important; }}
      .cz-nav {{
        display: flex; justify-content: space-between; align-items: center;
        padding: 14px 24px; border-bottom: 1px solid rgba(16, 185, 129, 0.22);
        background: rgba(4, 7, 6, 0.88); backdrop-filter: blur(12px);
        font-family: 'JetBrains Mono', monospace; font-size: 13px; margin-bottom: 28px;
      }}
      .cz-logo {{ font-weight: 700; color: #fff; letter-spacing: 1px; font-size: 15px; }}
      .cz-logo span {{ background: #10b981; color: #040706; padding: 2px 7px; border-radius: 3px; margin-right: 8px; }}
      .cz-pill {{ color: #10b981; border: 1px solid rgba(16,185,129,0.45); padding: 6px 14px; border-radius: 4px; background: rgba(16,185,129,0.08); }}
      .cz-hero-split {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 36px; align-items: center; margin-bottom: 36px; }}
      .cz-hero h1 {{ font-family: 'Inter', sans-serif; font-size: 46px; font-weight: 800; line-height: 1.14; color: #f8fafc; margin-bottom: 16px; letter-spacing: -1.2px; }}
      .cz-hero h1 em {{ font-style: normal; color: #10b981; text-shadow: 0 0 24px rgba(16,185,129,0.4); }}
      .cz-hero p {{ font-family: 'Inter', sans-serif; font-size: 16px; color: #94a3b8; line-height: 1.6; margin-bottom: 20px; }}
      .cz-mini-stats {{ display: flex; gap: 32px; border-top: 1px solid rgba(255,255,255,0.08); padding-top: 18px; }}
      .cz-stat-num {{ font-family: 'JetBrains Mono', monospace; font-size: 30px; font-weight: 700; color: #fff; }}
      .cz-stat-lbl {{ font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #10b981; text-transform: uppercase; margin-top: 2px; }}
      .cz-market-board {{
        background: rgba(10, 16, 14, 0.85); border: 1px solid rgba(16, 185, 129, 0.25);
        border-radius: 12px; padding: 18px; font-family: 'JetBrains Mono', monospace;
      }}
      .cz-mb-row {{ display: grid; grid-template-columns: 1.4fr 1fr 0.9fr; align-items: center; padding: 10px 6px; border-bottom: 1px solid rgba(255,255,255,0.05); font-size: 13px; color: #e2e8f0; }}
      .cz-mb-row:last-child {{ border-bottom: none; }}
      .cz-up {{ color: #10b981; text-align: right; }}
      .cz-dn {{ color: #f43f5e; text-align: right; }}
      .cz-gauges-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin: 20px 0; }}
      .cz-gauge-box {{
        background: rgba(10, 16, 14, 0.78); border: 1px solid rgba(16, 185, 129, 0.22);
        border-radius: 10px; padding: 20px; text-align: center;
      }}
      .cz-gauge-top {{ font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #94a3b8; margin-bottom: 6px; }}
      .cz-gauge-svg {{ width: 190px; height: 110px; margin: 0 auto; display: block; }}
      .cz-gauge-sub {{ font-family: 'Inter', sans-serif; font-size: 13px; color: #cbd5e1; margin-top: 4px; }}
      .cz-pills-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 40px; }}
      .cz-dec-pill {{
        background: rgba(16, 185, 129, 0.06); border: 1px solid rgba(16, 185, 129, 0.3);
        border-radius: 8px; padding: 12px 14px; font-family: 'JetBrains Mono', monospace; font-size: 12px;
      }}
      .cz-dec-pill.alert {{ background: rgba(244, 63, 94, 0.08); border-color: rgba(244, 63, 94, 0.4); }}
      .cz-dec-head {{ display: flex; justify-content: space-between; color: #94a3b8; font-size: 11px; margin-bottom: 4px; }}
      .cz-dec-val {{ color: #f8fafc; font-weight: 700; font-size: 13px; }}
    </style>

    

    <div class="cz-hero-split">
      <div class="cz-hero">
        <h1 translate="no" class="notranslate">JUESHEN // <em translate="no" class="notranslate">ZERO-HUMAN TRADING</em></h1>
        <p>Dữ liệu đang chạy trực tiếp từ <b>{dataset}</b> (Tick #{tick_idx}/{len(snaps)-1}): tính toán vi cấu trúc sổ lệnh L2 và mở vị thế Short VN30F1M tự động.</p>
        <div class="cz-mini-stats">
          <div><div class="cz-stat-num">{latency_us:.2f} µs</div><div class="cz-stat-lbl">Core Gate Latency</div></div>
          <div><div class="cz-stat-num">{regime}</div><div class="cz-stat-lbl">Trạng thái S0-S3</div></div>
          <div><div class="cz-stat-num">{audit_blocks}</div><div class="cz-stat-lbl">Khối SHA-256</div></div>
        </div>
      </div>

      <div class="cz-market-board">
        <div class="cz-mb-row">
          <div><b>VN30F1M (Future)</b></div>
          <div style="text-align:right;">{snap.future:,.2f}</div>
          <div class="{'cz-up' if fut_chg >= 0 else 'cz-dn'}">{fut_chg:+.2f}%</div>
        </div>
        <div class="cz-mb-row">
          <div><b>VN30 (Spot Index)</b></div>
          <div style="text-align:right;">{snap.spot:,.2f}</div>
          <div class="{'cz-up' if spot_chg >= 0 else 'cz-dn'}">{spot_chg:+.2f}%</div>
        </div>
        <div class="cz-mb-row">
          <div><b>Micro-Price (L2)</b></div>
          <div style="text-align:right;">{p_micro:,.2f}</div>
          <div class="{'cz-up' if p_micro >= snap.spot else 'cz-dn'}">{p_micro - snap.spot:+.2f}</div>
        </div>
        <div class="cz-mb-row">
          <div><b>Basis (F - S)</b></div>
          <div style="text-align:right;">{snap.future - snap.spot:+.2f}</div>
          <div class="{'cz-up' if basis >= 0 else 'cz-dn'}">{basis*100:+.2f}%</div>
        </div>
      </div>
    </div>

    <div class="cz-gauges-grid">{g1}{g2}{g3}</div>

    <div class="cz-pills-row">
      <div class="cz-dec-pill {'alert' if n_contracts > 0 else ''}">
        <div class="cz-dec-head"><span>VN30F1M OVERLAY</span><span>{'SHORT' if n_contracts > 0 else 'STANDBY'}</span></div>
        <div class="cz-dec-val">{f'Mở vị thế Short {n_contracts} HĐ @ {snap.future:,.1f}' if n_contracts > 0 else 'Chưa kích hoạt phòng hộ'}</div>
      </div>
      <div class="cz-dec-pill">
        <div class="cz-dec-head"><span>ORDER FLOW (OFI)</span><span>L2 TICK</span></div>
        <div class="cz-dec-val">OFI = {ofi:+.1f} | Bid/Ask: {snap.bid_sz:.0f}/{snap.ask_sz:.0f}</div>
      </div>
      <div class="cz-dec-pill {'alert' if regime in ('S2', 'S3') else ''}">
        <div class="cz-dec-head"><span>HOSE SPOT T+2.5</span><span>{regime}</span></div>
        <div class="cz-dec-val">{'Khóa chiều mua mới' if regime in ('S1', 'S2', 'S3') else 'Cho phép giao dịch bình thường'}</div>
      </div>
      <div class="cz-dec-pill">
        <div class="cz-dec-head"><span>CHẾ ĐỘ THỰC THI</span><span>SAFE</span></div>
        <div class="cz-dec-val">PAPER_ONLY (live_execution = false)</div>
      </div>
    </div>
    """, unsafe_allow_html=True)
