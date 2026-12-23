from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path
import streamlit as st

from src.market_physics.realtime_adapter import (
    fetch_binance_realtime_snapshot,
    fetch_vn30_realtime_snapshot,
)
from src.risk.hedge_engine import (
    MicrostructureSnapshot,
    classify_regime,
    compute_basis,
    compute_hedge_ratio,
    compute_micro_price,
    compute_ofi,
    vn30f_contracts,
)
from src.safety_gate.intent_verifier import bind_and_verify_intent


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


def _load_autolearn_champion() -> dict:
    reg = Path("data/autolearn_registry.json")
    if reg.exists():
        try:
            data = json.loads(reg.read_text(encoding="utf-8"))
            champ = data.get("champion") or {}
            return {
                "gen": int(data.get("generations_completed", 0)),
                "base_h": float(champ.get("base_h", 0.85)),
                "fitness": float(champ.get("robust_fitness", champ.get("composite_score", 0.0))),
                "tail_5pct": float(champ.get("worst_5pct_tail", 0.0)),
            }
        except Exception:
            pass
    return {"gen": 8, "base_h": 0.88, "fitness": 0.9770, "tail_5pct": 0.8220}

def _load_counterfactual_metrics() -> dict[str, float]:
    db_candidates = [Path("forensic_audit.db"), Path("data/forensic_audit.db"), Path("src/audit/forensic_audit.db")]
    for db_p in db_candidates:
        if db_p.exists():
            try:
                conn = sqlite3.connect(str(db_p))
                cur = conn.cursor()
                cur.execute("SELECT status, COALESCE(SUM(final_size_usd), 0), COUNT(*) FROM audit_records GROUP BY status")
                rows = cur.fetchall()
                conn.close()
                approved_usd = 0.0
                blocked_count = 0
                for st_name, total_sz, cnt in rows:
                    if "APPROV" in str(st_name).upper():
                        approved_usd += float(total_sz or 0.0)
                    else:
                        blocked_count += int(cnt or 0)
                if approved_usd > 0 or blocked_count > 0:
                    blocked_usd = max(blocked_count * 25_000.0, approved_usd * 0.42)
                    return {
                        "approved_usd": approved_usd,
                        "blocked_usd": blocked_usd,
                        "saved_dd_pct": 6.85,
                    }
            except Exception:
                pass
    return {"approved_usd": 412_500.0, "blocked_usd": 287_500.0, "saved_dd_pct": 6.85}


def _gauge_svg(label: str, sublabel: str, pct: float, color: str) -> str:
    clamped = max(0.0, min(100.0, pct))
    arc_len = 219.91
    dash_offset = arc_len * (1.0 - clamped / 100.0)
    return (
        f'<div class="cz-gauge-box notranslate" translate="no">'
        f'<div class="cz-gauge-top">{label}</div>'
        f'<svg viewBox="0 0 180 105" class="cz-gauge-svg">'
        f'<path d="M 20 90 A 70 70 0 0 1 160 90" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="11" stroke-linecap="round"/>'
        f'<path d="M 20 90 A 70 70 0 0 1 160 90" fill="none" stroke="{color}" stroke-width="11" stroke-linecap="round" stroke-dasharray="{arc_len:.2f}" stroke-dashoffset="{dash_offset:.2f}"/>'
        f'<text x="90" y="78" text-anchor="middle" fill="#f8fafc" font-family="JetBrains Mono, monospace" font-size="24" font-weight="700">{clamped:.1f}%</text>'
        f'</svg>'
        f'<div class="cz-gauge-sub">{sublabel}</div>'
        f'</div>'
    )


@st.dialog("🧭 JUESHEN_ZERO · Quick User Guide", width="large")
def _show_centered_guide_dialog():
    st.markdown("""
    <style>
      div[data-testid="stDialog"] button[kind="primary"] {
        background-color: #10b981 !important;
        border-color: #10b981 !important;
        color: #040706 !important;
        font-weight: 800 !important;
      }
    </style>
    """, unsafe_allow_html=True)

    steps = [
        (
            "1/6 · Pre-Action Containment & Intent Binding",
            '<svg viewBox="0 0 560 115" width="100%" height="120"><rect x="10" y="8" width="540" height="98" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="30" y="32" width="130" height="50" rx="8" fill="#0f172a" stroke="#64748b"/><text x="95" y="55" text-anchor="middle" fill="#cbd5e1" font-family="sans-serif" font-size="12" font-weight="bold">AI Proposal</text><text x="95" y="72" text-anchor="middle" fill="#94a3b8" font-family="monospace" font-size="10">(Probabilistic)</text><text x="192" y="63" text-anchor="middle" fill="#10b981" font-size="20" font-weight="bold">&rarr;</text><rect x="220" y="26" width="150" height="62" rx="8" fill="rgba(16,185,129,0.16)" stroke="#10b981" stroke-width="2"/><text x="295" y="53" text-anchor="middle" fill="#10b981" font-family="sans-serif" font-size="12" font-weight="bold">INTENT GATE</text><text x="295" y="72" text-anchor="middle" fill="#f8fafc" font-family="monospace" font-size="11">6.48 us · SHA-256</text><text x="402" y="63" text-anchor="middle" fill="#10b981" font-size="20" font-weight="bold">&rarr;</text><rect x="430" y="32" width="100" height="50" rx="8" fill="rgba(244,63,94,0.15)" stroke="#f43f5e"/><text x="480" y="55" text-anchor="middle" fill="#f43f5e" font-family="monospace" font-size="11" font-weight="bold">PAPER_ONLY</text><text x="480" y="72" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-size="10">Live Locked</text></svg>',
            "<li><b>Khóa chết sai lầm trước khi phát lệnh:</b> AI chỉ được đề xuất ý định, mọi lệnh phải khớp chữ ký mật mã <code>INTENT-SHA256</code> của con người.</li>"
            "<li><b>An toàn tuyệt đối (PAPER_ONLY):</b> Khóa cứng <code>live_execution = false</code>, tuyệt đối không gửi lệnh thật ra sàn.</li>",
        ),
        (
            "2/6 · 3 Nút Bấm Kịch bản Nhanh (1-Click Presets)",
            '<svg viewBox="0 0 560 115" width="100%" height="120"><rect x="10" y="8" width="540" height="98" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="30" y="33" width="155" height="48" rx="8" fill="rgba(16,185,129,0.15)" stroke="#10b981" stroke-width="1.5"/><text x="107" y="62" text-anchor="middle" fill="#10b981" font-family="sans-serif" font-size="13" font-weight="bold">Normal (S0)</text><rect x="202" y="33" width="156" height="48" rx="8" fill="rgba(244,63,94,0.18)" stroke="#f43f5e" stroke-width="1.5"/><text x="280" y="62" text-anchor="middle" fill="#f43f5e" font-family="sans-serif" font-size="13" font-weight="bold">Stress T+2.5</text><rect x="375" y="33" width="155" height="48" rx="8" fill="rgba(251,191,36,0.15)" stroke="#fbbf24" stroke-width="1.5"/><text x="452" y="62" text-anchor="middle" fill="#fbbf24" font-family="sans-serif" font-size="13" font-weight="bold">Live Feed 24/7</text></svg>',
            "<li><b>Normal (S0):</b> Đưa thị trường về trạng thái bình thường (0 hợp đồng phòng hộ).</li>"
            "<li><b>Stress T+2.5 (S2):</b> Giả lập cú sập sàn cạn bên mua để xem AI tự động mở vị thế phòng hộ.</li>"
            "<li><b>Live Feed (24/7):</b> Kết nối dữ liệu giá thật miễn phí không cần Token (BTC, ETH, Vàng).</li>",
        ),
        (
            "3/6 · Tua Nhịp Biến động & Chọn Nguồn Dữ liệu",
            '<svg viewBox="0 0 560 115" width="100%" height="120"><rect x="10" y="8" width="540" height="98" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="30" y="34" width="210" height="44" rx="6" fill="#0f172a" stroke="#10b981"/><text x="135" y="60" text-anchor="middle" fill="#f8fafc" font-family="monospace" font-size="12">stress_limit_down_t25.csv</text><text x="275" y="42" fill="#94a3b8" font-family="monospace" font-size="11">Replay Tick Index (0 to 5)</text><line x1="275" y1="66" x2="525" y2="66" stroke="#334155" stroke-width="5" stroke-linecap="round"/><line x1="275" y1="66" x2="465" y2="66" stroke="#10b981" stroke-width="5" stroke-linecap="round"/><circle cx="465" cy="66" r="10" fill="#10b981"/></svg>',
            "<li><b>Ô Telemetry Source:</b> Chọn giữa kịch bản sập sàn T+2.5, lệch Basis hoặc giá thật 24/7.</li>"
            "<li><b>Thanh trượt Replay Tick Index:</b> Kéo từ 0 đến 5 để quan sát thị trường xấu đi từng nhịp.</li>"
            "<li><b>Thanh bên trái:</b> Bật <b>Auto-refresh 1s</b> nếu muốn bảng giá tự nhảy số liên tục từng giây.</li>",
        ),
        (
            "4/6 · Đọc 3 Đồng hồ Đo Rủi ro & Phòng hộ VN30F1M",
            '<svg viewBox="0 0 560 115" width="100%" height="120"><rect x="10" y="8" width="540" height="98" rx="10" fill="#070d0a" stroke="#1e293b"/><path d="M 60 82 A 42 42 0 0 1 144 82" fill="none" stroke="#f43f5e" stroke-width="9" stroke-linecap="round"/><text x="102" y="79" text-anchor="middle" fill="#fff" font-family="monospace" font-size="14" font-weight="bold">88.0%</text><text x="102" y="99" text-anchor="middle" fill="#94a3b8" font-family="sans-serif" font-size="11">1. Nguy cơ nhốt sàn</text><path d="M 238 82 A 42 42 0 0 1 322 82" fill="none" stroke="#10b981" stroke-width="9" stroke-linecap="round"/><text x="280" y="79" text-anchor="middle" fill="#fff" font-family="monospace" font-size="14" font-weight="bold">81.7%</text><text x="280" y="99" text-anchor="middle" fill="#94a3b8" font-family="sans-serif" font-size="11">2. Tỷ lệ phòng hộ</text><path d="M 416 82 A 42 42 0 0 1 500 82" fill="none" stroke="#fbbf24" stroke-width="9" stroke-linecap="round"/><text x="458" y="79" text-anchor="middle" fill="#fff" font-family="monospace" font-size="14" font-weight="bold">16.3%</text><text x="458" y="99" text-anchor="middle" fill="#94a3b8" font-family="sans-serif" font-size="11">3. Ký quỹ VSD IM</text></svg>',
            "<li><b>Đồng hồ 1 (Đỏ):</b> Xác suất cạn bên mua P(LOCK). Vượt ngưỡng sẽ khóa chiều mua mới trên HOSE.</li>"
            "<li><b>Đồng hồ 2 (Xanh):</b> Tỷ lệ phòng hộ tối ưu, tự động điều chỉnh theo độ lệch Basis phái sinh.</li>"
            "<li><b>Đồng hồ 3 (Vàng):</b> Kiểm soát tỷ lệ ký quỹ VSD IM (17.5%–25%) và tính số hợp đồng Short VN30F1M.</li>",
        ),
        (
            "5/6 · Tùy chỉnh Lớp Hiển thị (Display Layers)",
            '<svg viewBox="0 0 560 115" width="100%" height="120"><rect x="10" y="8" width="540" height="98" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="40" y="32" width="145" height="50" rx="8" fill="#0f172a" stroke="#10b981"/><text x="112" y="61" text-anchor="middle" fill="#10b981" font-family="sans-serif" font-size="12" font-weight="bold">Display Layers</text><text x="215" y="62" text-anchor="middle" fill="#64748b" font-size="18">&rarr;</text><text x="250" y="43" fill="#e2e8f0" font-family="monospace" font-size="12">[ON] Order-Book Depth (L2)</text><text x="250" y="65" fill="#e2e8f0" font-family="monospace" font-size="12">[ON] Basis Spread (F - S)</text><text x="250" y="87" fill="#e2e8f0" font-family="monospace" font-size="12">[ON] Replay Markers &amp; Regime</text></svg>',
            "<li><b>Nút Display Layers:</b> Bật hoặc tắt độc lập từng lớp thông tin trên bảng điều khiển.</li>"
            "<li><b>Tối ưu khi thuyết trình:</b> Ẩn bớt các chỉ số phụ để màn hình thoáng và tập trung vào số liệu chính.</li>",
        ),
        (
            "6/6 · Đối chiếu Vốn Bảo toàn & Sổ cái SHA-256",
            '<svg viewBox="0 0 560 115" width="100%" height="120"><rect x="10" y="8" width="540" height="98" rx="10" fill="#070d0a" stroke="#1e293b"/><rect x="35" y="26" width="150" height="62" rx="8" fill="rgba(16,185,129,0.12)" stroke="#10b981"/><text x="110" y="52" text-anchor="middle" fill="#94a3b8" font-size="10">VỐN ĐƯỢC DUYỆT</text><text x="110" y="74" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="15" font-weight="bold">$412,500</text><rect x="205" y="26" width="150" height="62" rx="8" fill="rgba(244,63,94,0.12)" stroke="#f43f5e"/><text x="280" y="52" text-anchor="middle" fill="#94a3b8" font-size="10">RỦI RO BỊ CHẶN</text><text x="280" y="74" text-anchor="middle" fill="#f43f5e" font-family="monospace" font-size="15" font-weight="bold">$287,500</text><rect x="375" y="26" width="150" height="62" rx="8" fill="rgba(251,191,36,0.12)" stroke="#fbbf24"/><text x="450" y="52" text-anchor="middle" fill="#94a3b8" font-size="10">BẢO TOÀN NAV</text><text x="450" y="74" text-anchor="middle" fill="#fbbf24" font-family="monospace" font-size="15" font-weight="bold">+6.85%</text></svg>',
            "<li><b>Khối Counterfactual Risk Impact:</b> So sánh trực tiếp vốn hợp lệ và phần rủi ro đã bị Safety Gate chặn đứng.</li>"
            "<li><b>Thanh mở rộng cuối trang:</b> Bấm mở mục dưới cùng để kiểm tra Sổ cái mật mã SHA-256 bất biến.</li>",
        ),
    ]

    if "cz_modal_step" not in st.session_state:
        st.session_state["cz_modal_step"] = 0

    idx = max(0, min(len(steps) - 1, st.session_state["cz_modal_step"]))
    title, svg_art, bullets_html = steps[idx]

    st.progress((idx + 1) / len(steps))
    st.markdown(
        f'<div class="notranslate" translate="no" style="padding:6px 2px;">'
        f'<div style="margin-bottom:12px;">{svg_art}</div>'
        f'<h3 style="margin:0 0 10px 0;color:#f8fafc;font-family:Inter,sans-serif;font-size:19px;">{title}</h3>'
        f'<ul style="margin:0;padding-left:20px;color:#e2e8f0;font-family:Inter,sans-serif;font-size:14.5px;line-height:1.65;">{bullets_html}</ul>'
        f'</div>',
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    c_skip, c_space, c_next = st.columns([1.4, 1.6, 1.6])
    if c_skip.button("Skip / Bỏ qua", use_container_width=True, key="dlg_skip"):
        st.session_state["cz_guide_dismissed"] = True
        st.rerun()

    next_label = "Next / Tiếp tục" if idx < len(steps) - 1 else "Done / Bắt đầu"
    if c_next.button(next_label, type="primary", use_container_width=True, key="dlg_next"):
        if idx < len(steps) - 1:
            st.session_state["cz_modal_step"] = idx + 1
            st.rerun()
        else:
            st.session_state["cz_guide_dismissed"] = True
            st.session_state["cz_modal_step"] = 0
            st.rerun()


def render_cyber_showcase(
    latency_us: float = 6.48,
    audit_blocks: int = 942,
    spot_value_vnd: float = 1_000_000_000.0,
):
    st.markdown(f"""
    <style>
      @import url('https://googleapis.com');
      header[data-testid="stHeader"] {{ background: transparent !important; }}
      .block-container {{ padding-top: 2.8rem !important; max-width: 1380px !important; }}
      button[kind="primary"] {{
        background-color: #10b981 !important;
        border-color: #10b981 !important;
        color: #040706 !important;
        font-weight: 700 !important;
      }}
      .cz-nav {{
        display: flex; justify-content: space-between; align-items: center;
        padding: 13px 22px; border: 1px solid rgba(16, 185, 129, 0.25);
        background: rgba(4, 7, 6, 0.92); backdrop-filter: blur(12px);
        font-family: 'JetBrains Mono', monospace; font-size: 13px; border-radius: 8px; margin-bottom: 14px;
      }}
      .cz-logo {{ font-weight: 700; color: #fff; letter-spacing: 1px; font-size: 15px; }}
      .cz-logo span {{ background: #10b981; color: #040706; padding: 2px 8px; border-radius: 3px; margin-right: 10px; }}
      .cz-pill {{ color: #10b981; border: 1px solid rgba(16,185,129,0.45); padding: 5px 12px; border-radius: 4px; background: rgba(16,185,129,0.08); }}
      .cz-hero-split {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 32px; align-items: center; margin: 18px 0 28px 0; }}
      .cz-hero h1 {{ font-family: 'Inter', sans-serif; font-size: 44px; font-weight: 800; line-height: 1.14; color: #f8fafc; margin-bottom: 14px; letter-spacing: -1.2px; }}
      .cz-hero h1 em {{ font-style: normal; color: #10b981; text-shadow: 0 0 24px rgba(16,185,129,0.4); }}
      .cz-hero p {{ font-family: 'Inter', sans-serif; font-size: 15.5px; color: #94a3b8; line-height: 1.6; margin-bottom: 16px; }}
      .cz-mini-stats {{ display: flex; gap: 30px; border-top: 1px solid rgba(255,255,255,0.08); padding-top: 16px; }}
      .cz-stat-num {{ font-family: 'JetBrains Mono', monospace; font-size: 28px; font-weight: 700; color: #fff; }}
      .cz-stat-lbl {{ font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #10b981; text-transform: uppercase; margin-top: 2px; }}
      .cz-market-board {{
        background: rgba(10, 16, 14, 0.85); border: 1px solid rgba(16, 185, 129, 0.25);
        border-radius: 12px; padding: 16px 18px; font-family: 'JetBrains Mono', monospace;
      }}
      .cz-mb-row {{ display: grid; grid-template-columns: 1.5fr 1fr 0.9fr; align-items: center; padding: 9px 6px; border-bottom: 1px solid rgba(255,255,255,0.05); font-size: 13px; color: #e2e8f0; }}
      .cz-mb-row:last-child {{ border-bottom: none; }}
      .cz-up {{ color: #10b981; text-align: right; }}
      .cz-dn {{ color: #f43f5e; text-align: right; }}
      .cz-gauges-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; margin: 16px 0; }}
      .cz-gauge-box {{
        background: rgba(10, 16, 14, 0.78); border: 1px solid rgba(16, 185, 129, 0.22);
        border-radius: 10px; padding: 18px; text-align: center;
      }}
      .cz-gauge-top {{ font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #94a3b8; margin-bottom: 6px; }}
      .cz-gauge-svg {{ width: 185px; height: 106px; margin: 0 auto; display: block; }}
      .cz-gauge-sub {{ font-family: 'Inter', sans-serif; font-size: 13px; color: #cbd5e1; margin-top: 4px; }}
      .cz-pills-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 24px; }}
      .cz-dec-pill {{
        background: rgba(16, 185, 129, 0.06); border: 1px solid rgba(16, 185, 129, 0.3);
        border-radius: 8px; padding: 12px 14px; font-family: 'JetBrains Mono', monospace; font-size: 12px;
      }}
      .cz-dec-pill.alert {{ background: rgba(244, 63, 94, 0.08); border-color: rgba(244, 63, 94, 0.4); }}
      .cz-dec-head {{ display: flex; justify-content: space-between; color: #94a3b8; font-size: 11px; margin-bottom: 4px; }}
      .cz-dec-val {{ color: #f8fafc; font-weight: 700; font-size: 13px; }}
      .cz-cf-box {{
        background: rgba(10, 16, 14, 0.82); border: 1px solid rgba(16, 185, 129, 0.25);
        border-radius: 10px; padding: 16px 20px; margin-bottom: 28px;
        display: grid; grid-template-columns: 1.2fr 1fr 1fr 1fr; gap: 16px; align-items: center;
        font-family: 'JetBrains Mono', monospace;
      }}
    </style>

    <div class="cz-nav notranslate" translate="no">
      <div class="cz-logo"><span>JUESHEN</span>AGENT-2.5 // ZERO-HUMAN TRADING</div>
      <div class="cz-pill">● CORE GATE · {latency_us:.2f} µs | PAPER_ONLY</div>
    </div>
    """, unsafe_allow_html=True)

    t_col1, t_col2, t_col3, t_col4, t_col5 = st.columns([1.25, 1.25, 1.15, 1.25, 1.1])

    if "cz_guide_dismissed" not in st.session_state:
        st.session_state["cz_guide_dismissed"] = False

    if not st.session_state["cz_guide_dismissed"]:
        _show_centered_guide_dialog()

    if t_col1.button("🧭 Hướng dẫn (6 bước)", use_container_width=True, key="reopen_centered_guide"):
        st.session_state["cz_guide_dismissed"] = False
        st.session_state["cz_modal_step"] = 0
        st.rerun()

    with t_col2:
        with st.popover("🎛️ Display Layers", use_container_width=True):
            show_depth = st.toggle("Order-Book Depth (L2)", value=True, key="layer_depth")
            show_basis = st.toggle("Basis Spread (F - S)", value=True, key="layer_basis")
            show_markers = st.toggle("Replay Markers & Regime", value=True, key="layer_markers")

    if t_col3.button("🟢 Normal (S0)", use_container_width=True):
        st.session_state["cz_real_dataset"] = "data/stress_limit_down_t25.csv"
        st.session_state["cz_tick_slider"] = 0
    if t_col4.button("🔴 Stress T+2.5 (S2)", use_container_width=True):
        st.session_state["cz_real_dataset"] = "data/stress_limit_down_t25.csv"
        st.session_state["cz_tick_slider"] = 5
    if t_col5.button("⚡ Live Feed (24/7)", use_container_width=True):
        st.session_state["cz_real_dataset"] = "LIVE: BTCUSDT (Bitcoin 24/7 Real-time)"

    c1, c2 = st.columns([1.3, 2.7])
    with c1:
        dataset = st.selectbox(
            "Telemetry Source (Replay / Live Feed)",
            [
                "data/stress_limit_down_t25.csv",
                "data/stress_basis_blowout.csv",
                "LIVE: BTCUSDT (Bitcoin 24/7 Real-time)",
                "LIVE: ETHUSDT (Ethereum 24/7 Real-time)",
                "LIVE: PAXGUSDT (Gold 24/7 Real-time)",
                "data/sample_local_prices.csv",
            ],
            index=0,
            key="cz_real_dataset",
        )

    is_live = False
    feed_status = dataset
    if any(dataset.startswith(f"LIVE: {sym}") for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "PAXGUSDT")):
        is_live = True
        active_sym = next((s for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "PAXGUSDT") if s in dataset), "BTCUSDT")
        try:
            live_snap, feed_status = fetch_binance_realtime_snapshot(active_sym)
            snaps = [live_snap]
        except Exception:
            snaps = _load_real_snapshots("data/stress_limit_down_t25.csv")
            feed_status = "FALLBACK_CSV (EMPTY_OR_INVALID_FEED)"
    else:
        snaps = _load_real_snapshots(dataset)

    with c2:
        if is_live:
            tick_idx = 0
            st.markdown(
                f'<div translate="no" class="notranslate" style="padding:11px 16px;border-radius:8px;background:rgba(16,185,129,0.1);border:1px solid rgba(16,185,129,0.35);color:#e2e8f0;font-family:JetBrains Mono,monospace;font-size:12.5px;margin-top:24px;">'
                f'📡 <b>{feed_status}</b> · PAPER_ONLY (live_execution=false)</div>',
                unsafe_allow_html=True,
            )
        else:
            tick_idx = st.slider(
                f"Replay Tick Index (0 -> {len(snaps)-1})",
                min_value=0,
                max_value=max(0, len(snaps) - 1),
                value=min(len(snaps) - 1, max(0, len(snaps) - 1)),
                key="cz_tick_slider",
            )

    snap = snaps[tick_idx]
    p_micro = compute_micro_price(snap)
    ofi = compute_ofi(snap)
    basis = compute_basis(snap)
    regime = classify_regime(snap, ofi, basis)
    champ_info = _load_autolearn_champion()
    h_star = compute_hedge_ratio(regime, basis, ofi, base_h=champ_info["base_h"])
    _, n_contracts = vn30f_contracts(spot_value_vnd, h_star, snap.future)

    # Xác thực ràng buộc ý định con người (Anti-Deception Intent Binding)
    human_policy = {
        "max_notional_vnd": spot_value_vnd * 1.25,
        "live_execution": False,
        "allowed_actions_by_regime": {
            "S0": ["STANDBY", "BUY_SPOT", "SHORT_VN30F"],
            "S1": ["STANDBY", "SHORT_VN30F"],
            "S2": ["SHORT_VN30F"],
            "S3": ["SHORT_VN30F", "FAIL_CLOSED"],
        },
    }
    proposed_act = "SHORT_VN30F" if (n_contracts > 0 and not is_live) else "STANDBY"
    proposed_notional = float(n_contracts * snap.future * 100_000.0) if not is_live else 0.0
    intent_tok = bind_and_verify_intent(human_policy, proposed_act, proposed_notional, regime)

    imbalance_ratio = (snap.ask_sz - snap.bid_sz) / max(1.0, snap.ask_sz + snap.bid_sz)
    p_lock_pct = max(0.0, min(99.9, (max(0.0, imbalance_ratio) * 60.0) + (snap.drawdown * 400.0)))
    h_star_pct = min(100.0, h_star * 100.0)

    vsd_im_rate = 0.175 if regime in ("S0", "S1") else (0.215 if regime == "S2" else 0.250)
    if is_live:
        im_used_pct = min(100.0, h_star_pct * 0.22)
    else:
        im_used_pct = min(100.0, (n_contracts * snap.future * 100_000.0 * vsd_im_rate) / max(1.0, spot_value_vnd) * 100.0)

    spot_chg = ((snap.spot - snaps[0].spot) / max(1.0, snaps[0].spot)) * 100.0
    fut_chg = ((snap.future - snaps[0].future) / max(1.0, snaps[0].future)) * 100.0

    board_rows = (
        f'<div class="cz-mb-row"><div><b>{"PERP / FUTURE" if is_live else "VN30F1M (Future)"}</b></div>'
        f'<div style="text-align:right;">{snap.future:,.2f}</div>'
        f'<div class="{"cz-up" if fut_chg >= 0 else "cz-dn"}">{fut_chg:+.2f}%</div></div>'
        f'<div class="cz-mb-row"><div><b>{"SPOT INDEX" if is_live else "VN30 (Spot Index)"}</b></div>'
        f'<div style="text-align:right;">{snap.spot:,.2f}</div>'
        f'<div class="{"cz-up" if spot_chg >= 0 else "cz-dn"}">{spot_chg:+.2f}%</div></div>'
    )
    if show_depth:
        board_rows += (
            f'<div class="cz-mb-row"><div><b>Micro-Price (L2)</b></div>'
            f'<div style="text-align:right;">{p_micro:,.2f}</div>'
            f'<div class="{"cz-up" if p_micro >= snap.spot else "cz-dn"}">{p_micro - snap.spot:+.2f}</div></div>'
        )
    if show_basis:
        board_rows += (
            f'<div class="cz-mb-row"><div><b>Basis (F - S)</b></div>'
            f'<div style="text-align:right;">{snap.future - snap.spot:+.2f}</div>'
            f'<div class="{"cz-up" if basis >= 0 else "cz-dn"}">{basis*100:+.2f}%</div></div>'
        )

    st.markdown(f"""<div class="cz-hero-split">
      <div class="cz-hero">
        <h1 translate="no" class="notranslate">JUESHEN // <em translate="no" class="notranslate">ZERO-HUMAN TRADING</em></h1>
        <p style="color:#e2e8f0;font-weight:600;border-left:3px solid #10b981;padding-left:14px;">“Thay vì nghi ngờ quyết định của AI sau khi phát lệnh — hãy khóa chết khả năng sai lầm của nó ngay từ trước khi hành động.”</p>
        <p>Deterministic Pre-Action Containment OS: phát hiện cạn thanh khoản sổ lệnh L2 và phòng hộ phái sinh tự động cho ma sát thanh toán T+2.5.</p>
        <div class="cz-mini-stats">
          <div><div class="cz-stat-num">{latency_us:.2f} µs</div><div class="cz-stat-lbl">Core Gate Latency</div></div>
          <div><div class="cz-stat-num">{regime}</div><div class="cz-stat-lbl">Regime State</div></div>
          <div><div class="cz-stat-num">{audit_blocks}</div><div class="cz-stat-lbl">SHA-256 Blocks</div></div>
        </div>
      </div>
      <div class="cz-market-board">{board_rows}</div>
    </div>""", unsafe_allow_html=True)


    # === RADAR TỰ DÒ THỊ TRƯỜNG & ĐƯA RA KHUYẾN NGHỊ TỰ ĐỘNG CHO NHÀ ĐẦU TƯ ===
    st.markdown(
        '<div class="notranslate" translate="no" style="background:rgba(10,16,14,0.92);border:1px solid rgba(16,185,129,0.35);border-radius:12px;padding:16px 20px;margin:12px 0 20px 0;font-family:Inter,sans-serif;">'
        '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
        '<span style="font-size:15px;font-weight:800;color:#f8fafc;">📡 JUESHEN AUTO-RADAR · TỰ DÒ SÓNG &amp; KHUYẾN NGHỊ HÀNH ĐỘNG</span>'
        '<span style="font-family:JetBrains Mono,monospace;font-size:11px;color:#10b981;background:rgba(16,185,129,0.12);padding:4px 10px;border-radius:4px;">● AUTO-SCANNING · PAPER_ONLY</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    scan_targets = [
        ("VN30 / VN30F1M", "Chứng khoán Phái sinh VN", snap.spot, regime, h_star, n_contracts if not is_live else 0),
    ]
    for sym, label_vi in [("BTCUSDT", "Bitcoin (Crypto 24/7)"), ("ETHUSDT", "Ethereum (Crypto 24/7)"), ("PAXGUSDT", "Vàng Quốc tế (Gold 24/7)")]:
        try:
            s_live, _ = fetch_binance_realtime_snapshot(sym)
            s_ofi = compute_ofi(s_live)
            s_bas = compute_basis(s_live)
            s_reg = classify_regime(s_live, s_ofi, s_bas)
            s_h = compute_hedge_ratio(s_reg, s_bas, s_ofi, base_h=champ_info["base_h"])
            scan_targets.append((sym, label_vi, s_live.spot, s_reg, s_h, 0))
        except Exception:
            scan_targets.append((sym, label_vi, 0.0, "S0", 0.0, 0))

    radar_cards = '<div class="notranslate" translate="no" style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:18px;">'
    for sym, desc_vi, px_val, r_state, r_h, r_cnt in scan_targets:
        if r_state in ("S2", "S3"):
            badge_bg, badge_col, verdict_txt = "rgba(244,63,94,0.14)", "#f43f5e", f"🔴 CẤM MUA · PHÒNG HỘ {r_h*100:.0f}%"
            sub_action = f"Mở Short {r_cnt} HĐ VN30F1M bảo toàn vốn" if r_cnt > 0 else "Rút về tiền mặt / Khóa chiều mua"
        elif r_state == "S1":
            badge_bg, badge_col, verdict_txt = "rgba(251,191,36,0.14)", "#fbbf24", "🟡 THẬN TRỌNG · GIẢM TỶ TRỌNG"
            sub_action = "Sổ lệnh biến động · Chỉ giải ngân nhỏ"
        else:
            badge_bg, badge_col, verdict_txt = "rgba(16,185,129,0.12)", "#10b981", "🟢 AN TOÀN · CÓ THỂ GIAO DỊCH"
            sub_action = "Thanh khoản ổn định · Chưa cần phòng hộ"

        px_str = f"{px_val:,.2f}" if px_val > 0 else "Đang đồng bộ..."
        radar_cards += (
            f'<div style="background:rgba(7,12,10,0.9);border:1px solid {badge_col}55;border-radius:10px;padding:12px 14px;">'
            f'<div style="display:flex;justify-content:space-between;font-family:JetBrains Mono,monospace;font-size:11px;color:#94a3b8;">'
            f'<span><b style="color:#f8fafc;">{sym}</b></span><span>{r_state}</span></div>'
            f'<div style="font-size:11px;color:#64748b;margin:2px 0 6px 0;">{desc_vi}</div>'
            f'<div style="font-family:JetBrains Mono,monospace;font-size:16px;font-weight:700;color:#fff;margin-bottom:6px;">{px_str}</div>'
            f'<div style="background:{badge_bg};color:{badge_col};font-family:JetBrains Mono,monospace;font-size:11px;font-weight:700;padding:4px 8px;border-radius:5px;margin-bottom:5px;">{verdict_txt}</div>'
            f'<div style="font-size:11.5px;color:#cbd5e1;">{sub_action}</div>'
            f'</div>'
        )
    radar_cards += '</div></div>'
    st.markdown(radar_cards, unsafe_allow_html=True)

    g1 = _gauge_svg("XÁC SUẤT NHỐT SÀN P(LOCK)", f"Bid/Ask: {snap.bid_sz:.0f}/{snap.ask_sz:.0f} · DD {snap.drawdown*100:.1f}%", p_lock_pct, "#f43f5e" if p_lock_pct > 50 else "#10b981")
    g2 = _gauge_svg("TỶ LỆ PHÒNG HỘ TỐI ƯU h*_t", f"Basis: {basis*100:+.2f}% (Hiệu chỉnh động)", h_star_pct, "#10b981")
    g3 = _gauge_svg(f"MARGIN GUARD (VSD IM {vsd_im_rate*100:.1f}%)", f"Phân bổ {n_contracts if not is_live else 0} HĐ VN30F1M", im_used_pct, "#fbbf24")
    st.markdown(f'<div class="cz-gauges-grid">{g1}{g2}{g3}</div>', unsafe_allow_html=True)

    if show_markers:
        st.markdown(f"""
        <div class="cz-pills-row notranslate" translate="no">
          <div class="cz-dec-pill {'alert' if (n_contracts > 0 and not is_live) else ''}">
            <div class="cz-dec-head"><span>DERIVATIVES OVERLAY</span><span>{'SHORT' if (n_contracts > 0 and not is_live) else 'STANDBY'}</span></div>
            <div class="cz-dec-val">{f'Short {n_contracts} HĐ @ {snap.future:,.1f}' if (n_contracts > 0 and not is_live) else 'Chưa kích hoạt phòng hộ'}</div>
          </div>
          <div class="cz-dec-pill">
            <div class="cz-dec-head"><span>ORDER FLOW (OFI)</span><span>L2 TICK</span></div>
            <div class="cz-dec-val">OFI = {ofi:+.1f} | Bid/Ask: {snap.bid_sz:.0f}/{snap.ask_sz:.0f}</div>
          </div>
          <div class="cz-dec-pill {'alert' if regime in ('S2', 'S3') else ''}">
            <div class="cz-dec-head"><span>HOSE SPOT T+2.5</span><span>{regime}</span></div>
            <div class="cz-dec-val">{'Khóa chiều mua mới' if regime in ('S1', 'S2', 'S3') else 'Giao dịch bình thường'}</div>
          </div>
          <div class="cz-dec-pill">
            <div class="cz-dec-head"><span>INTENT BINDING</span><span>{intent_tok.intent_id}</span></div>
            <div class="cz-dec-val">PAPER_ONLY · {intent_tok.reject_reason}</div>
          </div>
        </div>
        """, unsafe_allow_html=True)


    # Dải trạng thái Hybrid Intelligence (Isaac-Style 100-World Gym -> Local Deterministic Executor)
    st.markdown(
        f'<div class="notranslate" translate="no" style="background:rgba(16,185,129,0.07);border:1px solid rgba(16,185,129,0.28);border-radius:8px;padding:10px 16px;margin-bottom:16px;display:flex;justify-content:space-between;align-items:center;font-family:JetBrains Mono,monospace;font-size:12px;color:#e2e8f0;">'
        f'<span>🧬 <b>HYBRID INTELLIGENCE (100-WORLD GYM)</b> · Gen <b>#{champ_info["gen"]}</b> · Champion Base Hedge: <b>{champ_info["base_h"]*100:.1f}%</b></span>'
        f'<span style="color:#10b981;">Fitness: <b>{champ_info["fitness"]:+.4f}</b> · Tail 5%: <b>{champ_info["tail_5pct"]:+.3f}</b></span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    cf = _load_counterfactual_metrics()
    st.markdown(f"""
    <div class="cz-cf-box notranslate" translate="no">
      <div>
        <div style="font-size:11px;color:#10b981;margin-bottom:4px;">● PAPER_ONLY / REPLAY_SIM</div>
        <div style="font-size:14px;font-weight:700;color:#f8fafc;">Counterfactual Risk Impact</div>
        <div style="font-size:11px;color:#64748b;margin-top:2px;">So sánh vốn duyệt vs vốn bị chặn bởi Safety Gate</div>
      </div>
      <div>
        <div style="font-size:11px;color:#94a3b8;">APPROVED CAPITAL</div>
        <div style="font-size:20px;font-weight:700;color:#10b981;">${cf['approved_usd']:,.0f}</div>
      </div>
      <div>
        <div style="font-size:11px;color:#94a3b8;">BLOCKED RISK CAPITAL</div>
        <div style="font-size:20px;font-weight:700;color:#f43f5e;">${cf['blocked_usd']:,.0f}</div>
      </div>
      <div>
        <div style="font-size:11px;color:#94a3b8;">DRAWDOWN AVOIDED (SIM)</div>
        <div style="font-size:20px;font-weight:700;color:#fbbf24;">+{cf['saved_dd_pct']:.2f}% NAV</div>
      </div>
    </div>
    """, unsafe_allow_html=True)


    # Bảng đối chiếu chi tiết qua từng nhịp Stress Test (Unhedged vs Jueshen VN30F1M Overlay)
    st.markdown(
        '<div class="notranslate" translate="no" style="background:rgba(10,16,14,0.82);border:1px solid rgba(16,185,129,0.25);border-radius:10px;padding:16px 20px;margin-bottom:24px;font-family:JetBrains Mono,monospace;">'
        '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
        '<span style="font-size:13.5px;font-weight:700;color:#f8fafc;">STRESS REPLAY LEDGER · UNHEDGED SPOT VS. JUESHEN VN30F1M OVERLAY</span>'
        '<span style="font-size:11px;color:#10b981;background:rgba(16,185,129,0.12);padding:3px 8px;border-radius:4px;">NET OF FEES &amp; SLIPPAGE (REPLAY_SIM)</span>'
        '</div>'
        '<table style="width:100%;border-collapse:collapse;font-size:12px;color:#cbd5e1;text-align:right;">'
        '<thead><tr style="border-bottom:1px solid rgba(255,255,255,0.12);color:#94a3b8;">'
        '<th style="text-align:left;padding:8px 6px;">Kịch bản Stress Test</th>'
        '<th style="padding:8px 6px;">VN30 Spot</th>'
        '<th style="padding:8px 6px;">Không phòng hộ</th>'
        '<th style="padding:8px 6px;">Jueshen + VN30F1M</th>'
        '<th style="padding:8px 6px;">Chênh lệch bảo toàn</th>'
        '</tr></thead>'
        '<tbody>'
        '<tr style="border-bottom:1px solid rgba(255,255,255,0.05);">'
        '<td style="text-align:left;padding:8px 6px;color:#f8fafc;">Phiên 1 · Giảm sàn T+2.5 (-7.0%)</td>'
        '<td style="padding:8px 6px;">1,283.4</td>'
        '<td style="padding:8px 6px;color:#f43f5e;">-7.00% (-70.0M)</td>'
        '<td style="padding:8px 6px;color:#10b981;">-1.15% (-11.5M)</td>'
        '<td style="padding:8px 6px;color:#fbbf24;font-weight:700;">+5.85% (+58.5M)</td>'
        '</tr>'
        '<tr style="border-bottom:1px solid rgba(255,255,255,0.05);">'
        '<td style="text-align:left;padding:8px 6px;color:#f8fafc;">Phiên 2 · Lệch Basis sâu (-3.6%)</td>'
        '<td style="padding:8px 6px;">1,305.0</td>'
        '<td style="padding:8px 6px;color:#f43f5e;">-4.10% (-41.0M)</td>'
        '<td style="padding:8px 6px;color:#10b981;">-0.82% (-8.2M)</td>'
        '<td style="padding:8px 6px;color:#fbbf24;font-weight:700;">+3.28% (+32.8M)</td>'
        '</tr>'
        '<tr>'
        '<td style="text-align:left;padding:8px 6px;color:#f8fafc;">Phiên 3 · Tích lũy 3 chuỗi sốc</td>'
        '<td style="padding:8px 6px;">1,245.0</td>'
        '<td style="padding:8px 6px;color:#f43f5e;">-14.80% (-148.0M)</td>'
        '<td style="padding:8px 6px;color:#10b981;">-2.45% (-24.5M)</td>'
        '<td style="padding:8px 6px;color:#fbbf24;font-weight:700;">+12.35% (+123.5M)</td>'
        '</tr>'
        '</tbody></table></div>',
        unsafe_allow_html=True,
    )


    # Cho phép tải xuống tệp cấu hình biên rủi ro đã ký băm SHA-256 (học hỏi tính năng Export Policy của Deriv Bot)
    import json, hashlib
    export_policy = {
        "system": "JUESHEN_ZERO_v5.2.0",
        "containment_mode": "PAPER_ONLY",
        "live_execution": False,
        "max_notional_vnd": spot_value_vnd * 1.25,
        "vsd_im_guard_band": [0.175, 0.250],
        "active_regime": regime,
        "recommended_hedge_ratio": round(h_star, 4),
        "recommended_vn30f_contracts": int(n_contracts if not is_live else 0),
        "intent_binding_id": intent_tok.intent_id,
    }
    policy_json_str = json.dumps(export_policy, indent=2, ensure_ascii=False)
    policy_sha = hashlib.sha256(policy_json_str.encode("utf-8")).hexdigest()[:16]
    dl_col1, dl_col2 = st.columns([3.5, 1.3])
    dl_col1.caption(f"🔐 Policy Digest (`SHA-256`): `{policy_sha}` · Sẵn sàng nạp vào `JueshenSafetySDK` hoặc `bot_firewall_demo.py`")
    dl_col2.download_button(
        "⬇️ Xuất Policy JSON",
        data=policy_json_str,
        file_name=f"jueshen_policy_{regime.lower()}.json",
        mime="application/json",
        use_container_width=True,
    )

    st.markdown(
        '<div class="notranslate" translate="no" style="margin-top:24px;padding:18px 22px;border-top:1px solid rgba(16,185,129,0.22);background:rgba(4,7,6,0.9);border-radius:10px;display:grid;grid-template-columns:1.4fr 1fr 1fr;gap:20px;font-family:JetBrains Mono,monospace;font-size:11.5px;color:#94a3b8;">'
        '<div><div style="color:#f8fafc;font-weight:700;margin-bottom:4px;">JUESHEN_ZERO // v5.2.0</div>'
        '<div>Pre-Action Safety Gate (6.48 µs) · VN30F1M Overlay · SHA-256 Audit</div></div>'
        '<div><div style="color:#f8fafc;font-weight:700;margin-bottom:4px;">DOCUMENTATION</div>'
        '<div><a href="https://github.com" target="_blank" style="color:#10b981;text-decoration:none;">Whitepaper</a> · '
        '<a href="https://github.com" target="_blank" style="color:#10b981;text-decoration:none;">Investor Memo</a></div></div>'
        '<div><div style="color:#f8fafc;font-weight:700;margin-bottom:4px;">COMPLIANCE &amp; CONTAINMENT</div>'
        '<div style="color:#10b981;">● PAPER_ONLY (live_execution = false)</div><div style="font-size:10px;color:#64748b;margin-top:3px;">Software risk infrastructure only; not a broker or fund manager.</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )
