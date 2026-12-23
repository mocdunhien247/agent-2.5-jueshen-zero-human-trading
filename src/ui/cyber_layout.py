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

    # === FULL INTERACTIVE USER MANUAL (8 PRACTICAL HOW-TO STEPS) ===
    tour_steps = [
        (
            "1/8 · Chọn nguồn dữ liệu thật hoặc giả lập",
            "Bấm vào ô 'Nguồn dữ liệu' ngay bên dưới để chọn xem giá thật miễn phí 24/7 (BTC, ETH, SOL, Vàng) hoặc chọn các kịch bản giả lập sập sàn để kiểm thử hệ thống.",
            '<svg viewBox="0 0 420 135" width="100%" height="140"><rect x="10" y="8" width="400" height="118" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="30" y="24" width="210" height="32" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/><text x="42" y="44" fill="#f8fafc" font-family="monospace" font-size="11">LIVE: BTCUSDT (24/7)  &#9662;</text><rect x="255" y="24" width="135" height="32" rx="6" fill="rgba(16,185,129,0.15)" stroke="#10b981"/><text x="322" y="44" text-anchor="middle" fill="#10b981" font-family="sans-serif" font-size="11" font-weight="bold">⚡ Dữ liệu Thật</text><text x="32" y="84" fill="#94a3b8" font-family="sans-serif" font-size="11">• Không cần đăng nhập hay Token</text><text x="32" y="104" fill="#94a3b8" font-family="sans-serif" font-size="11">• Hỗ trợ Bitcoin, Ethereum, Solana &amp; Vàng</text></svg>',
        ),
        (
            "2/8 · Bật chế độ tự động cập nhật từng giây",
            "Mở thanh bên trái (nút mũi tên > ở góc trên cùng bên trái) và tick chọn 'Auto-refresh 1s (Live Feed)' để bảng giá và 3 đồng hồ tự động nhảy số liên tục.",
            '<svg viewBox="0 0 420 135" width="100%" height="140"><rect x="10" y="8" width="400" height="118" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="24" y="20" width="145" height="94" rx="6" fill="#0f172a" stroke="#334155"/><rect x="36" y="42" width="14" height="14" rx="3" fill="#10b981"/><text x="43" y="53" text-anchor="middle" fill="#040706" font-size="11" font-weight="bold">&#10003;</text><text x="58" y="53" fill="#f8fafc" font-family="sans-serif" font-size="10">Auto-refresh 1s</text><path d="M 185 67 L 235 67" stroke="#10b981" stroke-width="2" marker-end="url(#arr)"/><rect x="245" y="34" width="145" height="66" rx="8" fill="rgba(16,185,129,0.12)" stroke="#10b981"/><text x="317" y="62" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="12" font-weight="bold">● LIVE STREAM</text><text x="317" y="82" text-anchor="middle" fill="#cbd5e1" font-family="sans-serif" font-size="10">Cập nhật mỗi 1.0 giây</text></svg>',
        ),
        (
            "3/8 · Kiểm thử kịch bản Sập sàn T+2.5 (1-Click)",
            "Bấm nút đỏ '2. Kích hoạt Sập sàn T+2.5 (S2 Hedge)' để giả lập tình huống cổ phiếu giảm sàn mất thanh khoản và xem hệ thống tự động ứng phó.",
            '<svg viewBox="0 0 420 135" width="100%" height="140"><rect x="10" y="8" width="400" height="118" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="95" y="22" width="230" height="34" rx="7" fill="rgba(244,63,94,0.2)" stroke="#f43f5e" stroke-width="1.5"/><text x="210" y="43" text-anchor="middle" fill="#f43f5e" font-family="sans-serif" font-size="12" font-weight="bold">🔴 2. Kích hoạt Sập sàn T+2.5</text><text x="210" y="80" text-anchor="middle" fill="#f8fafc" font-family="monospace" font-size="11">Trạng thái tự chuyển: S0 (An toàn) &rarr; S2 (Phòng hộ)</text><text x="210" y="102" text-anchor="middle" fill="#94a3b8" font-family="sans-serif" font-size="11">Tự động mở vị thế Short VN30F1M bảo vệ tài khoản</text></svg>',
        ),
        (
            "4/8 · Tua từng nhịp biến động bằng thanh trượt",
            "Khi chọn các tệp dữ liệu CSV kiểm thử, hãy kéo thanh trượt 'Replay Tick Index (0 -> 5)' sang phải để quan sát thị trường xấu đi từng bước và cách AI phản ứng.",
            '<svg viewBox="0 0 420 135" width="100%" height="140"><rect x="10" y="8" width="400" height="118" rx="10" fill="#070d0a" stroke="#1e293b"/><text x="45" y="42" fill="#cbd5e1" font-family="monospace" font-size="11">Replay Tick Index (0 &rarr; 5)</text><line x1="45" y1="68" x2="375" y2="68" stroke="#334155" stroke-width="4" stroke-linecap="round"/><line x1="45" y1="68" x2="290" y2="68" stroke="#10b981" stroke-width="4" stroke-linecap="round"/><circle cx="290" cy="68" r="9" fill="#10b981"/><text x="290" y="96" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="11" font-weight="bold">Tick #4 (Cảnh báo)</text></svg>',
        ),
        (
            "5/8 · Đọc hiểu Bảng Vi cấu trúc Giá & Basis",
            "Khung bên phải hiển thị đồng thời giá Hợp đồng tương lai (Future), Chỉ số cơ sở (Spot), Giá vi mô sổ lệnh (Micro-Price) và độ lệch Basis (F - S).",
            '<svg viewBox="0 0 420 135" width="100%" height="140"><rect x="10" y="8" width="400" height="118" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="35" y="20" width="350" height="24" rx="4" fill="#0f172a"/><text x="48" y="36" fill="#f8fafc" font-family="monospace" font-size="11">VN30F1M (Future)        1,262.00      -8.45%</text><rect x="35" y="50" width="350" height="24" rx="4" fill="#0f172a"/><text x="48" y="66" fill="#f8fafc" font-family="monospace" font-size="11">Micro-Price (L2)        1,283.40       +0.00</text><rect x="35" y="80" width="350" height="24" rx="4" fill="rgba(244,63,94,0.12)"/><text x="48" y="96" fill="#f43f5e" font-family="monospace" font-size="11">Basis (F - S)             -21.40      -1.67%</text></svg>',
        ),
        (
            "6/8 · Theo dõi 3 Đồng hồ Đo Rủi ro Trực quan",
            "• Đồng hồ trái: Nguy cơ cạn bên mua (nhốt sàn). • Đồng hồ giữa: Tỷ lệ phòng hộ h*_t hệ thống đề xuất. • Đồng hồ phải: Tỷ lệ tiền ký quỹ cần dùng tại VSD.",
            '<svg viewBox="0 0 420 135" width="100%" height="140"><rect x="10" y="8" width="400" height="118" rx="10" fill="#070d0a" stroke="#1e293b"/><path d="M 45 92 A 40 40 0 0 1 125 92" fill="none" stroke="#f43f5e" stroke-width="8" stroke-linecap="round"/><text x="85" y="88" text-anchor="middle" fill="#fff" font-family="monospace" font-size="13" font-weight="bold">88.0%</text><text x="85" y="112" text-anchor="middle" fill="#94a3b8" font-family="sans-serif" font-size="10">Nguy cơ sàn</text><path d="M 170 92 A 40 40 0 0 1 250 92" fill="none" stroke="#10b981" stroke-width="8" stroke-linecap="round"/><text x="210" y="88" text-anchor="middle" fill="#fff" font-family="monospace" font-size="13" font-weight="bold">81.7%</text><text x="210" y="112" text-anchor="middle" fill="#94a3b8" font-family="sans-serif" font-size="10">Tỷ lệ phòng hộ</text><path d="M 295 92 A 40 40 0 0 1 375 92" fill="none" stroke="#fbbf24" stroke-width="8" stroke-linecap="round"/><text x="335" y="88" text-anchor="middle" fill="#fff" font-family="monospace" font-size="13" font-weight="bold">13.3%</text><text x="335" y="112" text-anchor="middle" fill="#94a3b8" font-family="sans-serif" font-size="10">Ký quỹ VSD</text></svg>',
        ),
        (
            "7/8 · Xem Quyết định Hành động của 4 AI Agent",
            "4 thẻ ngang bên dưới đồng hồ hiển thị kết quả cuối cùng: Số hợp đồng phái sinh cần mở, dòng tiền L2, trạng thái khóa chiều mua T+2.5 và khóa an toàn.",
            '<svg viewBox="0 0 420 135" width="100%" height="140"><rect x="10" y="8" width="400" height="118" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="24" y="28" width="180" height="36" rx="6" fill="rgba(244,63,94,0.14)" stroke="#f43f5e"/><text x="114" y="50" text-anchor="middle" fill="#f8fafc" font-family="monospace" font-size="10" font-weight="bold">Short 6 HĐ @ 1,262.0</text><rect x="216" y="28" width="180" height="36" rx="6" fill="rgba(16,185,129,0.12)" stroke="#10b981"/><text x="306" y="50" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="10" font-weight="bold">OFI: -450.0 (L2 Tick)</text><rect x="24" y="74" width="180" height="36" rx="6" fill="rgba(244,63,94,0.14)" stroke="#f43f5e"/><text x="114" y="96" text-anchor="middle" fill="#f8fafc" font-family="monospace" font-size="10" font-weight="bold">Khóa chiều mua mới</text><rect x="216" y="74" width="180" height="36" rx="6" fill="rgba(16,185,129,0.12)" stroke="#10b981"/><text x="306" y="96" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="10" font-weight="bold">PAPER_ONLY (An toàn)</text></svg>',
        ),
        (
            "8/8 · Mở Sổ cái SHA-256 & Công cụ Chuyên sâu",
            "Cuộn xuống cuối trang và bấm vào thanh 'Legacy Diagnostics, Forensic SHA-256 Ledger' để kiểm tra lịch sử băm mật mã chống sửa đổi và chạy kiểm thử chịu tải.",
            '<svg viewBox="0 0 420 135" width="100%" height="140"><rect x="10" y="8" width="400" height="118" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="30" y="26" width="360" height="34" rx="6" fill="#0f172a" stroke="#10b981"/><text x="45" y="47" fill="#f8fafc" font-family="sans-serif" font-size="11" font-weight="bold">&#9662; Sổ cái SHA-256 &amp; Công cụ Chuyên sâu</text><rect x="30" y="72" width="360" height="36" rx="6" fill="rgba(16,185,129,0.08)" stroke="#334155"/><text x="210" y="94" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="11">BLOCK #942 · HASH VERIFIED INTACT</text></svg>',
        ),
    ]

    if "cz_tour_step" not in st.session_state:
        st.session_state["cz_tour_step"] = 0
    if "cz_tour_open" not in st.session_state:
        st.session_state["cz_tour_open"] = True

    if st.session_state["cz_tour_open"]:
        step_i = max(0, min(len(tour_steps) - 1, st.session_state["cz_tour_step"]))
        t_title, t_desc, t_svg = tour_steps[step_i]
        _, modal_col, _ = st.columns([1.05, 2.3, 1.05])
        with modal_col:
            h_col1, h_col2 = st.columns([6, 1])
            h_col1.markdown(
                f'<span style="font-family:JetBrains Mono,monospace;font-size:11px;color:#10b981;background:rgba(16,185,129,0.12);padding:4px 10px;border-radius:4px;border:1px solid rgba(16,185,129,0.3);">HƯỚNG DẪN SỬ DỤNG · BƯỚC {step_i + 1}/{len(tour_steps)}</span>',
                unsafe_allow_html=True,
            )
            if h_col2.button("✕", key="tour_close", help="Đóng hướng dẫn"):
                st.session_state["cz_tour_open"] = False
                st.rerun()

            st.markdown(
                f'<div style="background:#111615;border:1px solid rgba(16,185,129,0.45);border-radius:14px;padding:16px 18px;margin:6px 0 10px 0;box-shadow:0 20px 50px rgba(0,0,0,0.85);">'
                f'<div style="margin-bottom:12px;">{t_svg}</div>'
                f'<div style="font-family:Inter,sans-serif;font-weight:800;font-size:17.5px;color:#f8fafc;margin-bottom:6px;">{t_title}</div>'
                f'<div style="font-family:Inter,sans-serif;font-size:13.5px;color:#94a3b8;line-height:1.55;">{t_desc}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            mc1, mc2 = st.columns(2)
            if mc1.button("Quay lại", disabled=(step_i == 0), use_container_width=True, key="tour_prev"):
                st.session_state["cz_tour_step"] = max(0, step_i - 1)
                st.rerun()
            if step_i < len(tour_steps) - 1:
                if mc2.button("Tiếp theo", type="primary", use_container_width=True, key="tour_next"):
                    st.session_state["cz_tour_step"] = step_i + 1
                    st.rerun()
            else:
                if mc2.button("Hoàn tất", type="primary", use_container_width=True, key="tour_done"):
                    st.session_state["cz_tour_open"] = False
                    st.rerun()
    else:
        _, tc_reopen = st.columns([4.8, 1.5])
        if tc_reopen.button("🧭 Hướng dẫn sử dụng (8 bước)", use_container_width=True, key="tour_reopen"):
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
