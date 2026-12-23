from __future__ import annotations

import json
import time
from pathlib import Path
import streamlit as st

from scripts.autolearn_daemon import run_isaac_parallel_gym
from scripts.controlled_knowledge_loop import LEDGER_PATH, ingest_knowledge_and_verify
from src.safety_gate.owner_guard import render_owner_lock_sidebar

st.set_page_config(
    page_title="JUESHEN_ZERO · Live Multi-Agent Obstacle Arena",
    page_icon="🧬",
    layout="wide",
)

st.markdown("""
<style>
  .block-container { padding-top: 1.8rem !important; max-width: 1340px !important; }
  div[data-testid="stMetricValue"] { font-size: 26px !important; }
  button[kind="primary"] {
    background-color: #10b981 !important;
    border-color: #10b981 !important;
    color: #040706 !important;
    font-weight: 800 !important;
  }
  .arena-header {
    display: flex; justify-content: space-between; align-items: center;
    padding: 13px 22px; border: 1px solid rgba(16, 185, 129, 0.35);
    background: rgba(4, 7, 6, 0.94); border-radius: 10px; margin-bottom: 14px;
    font-family: 'JetBrains Mono', monospace;
  }
</style>
<div class="arena-header notranslate" translate="no">
  <div style="font-size:15.5px;font-weight:800;color:#fff;">
    <span style="background:#10b981;color:#040706;padding:2px 8px;border-radius:4px;margin-right:10px;">ISAAC-SIM LIVE</span>
    JUESHEN_ZERO // SÂN ĐẤU TỰ HỌC VƯỢT CHƯỚNG NGẠI VẬT (100 WORLDS)
  </div>
  <div style="color:#10b981;font-size:12px;border:1px solid rgba(16,185,129,0.4);padding:4px 10px;border-radius:4px;">
    ● AUTO-EVOLVING · PAPER_ONLY
  </div>
</div>
""", unsafe_allow_html=True)

REGISTRY_PATH = Path("data/autolearn_registry.json")
is_admin = render_owner_lock_sidebar()

if "arena_frame" not in st.session_state:
    st.session_state["arena_frame"] = 0

ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([1.4, 1.4, 1.5, 1.7])
auto_evolve = ctrl1.toggle("🚀 Tự động học liên tục", value=is_admin, disabled=not is_admin)
if ctrl2.button("🔥 Tăng tốc +20 Thế hệ", type="primary", disabled=not is_admin, use_container_width=True):
    run_isaac_parallel_gym(generations=20, delay_sec=0.0)
    st.rerun()
if ctrl3.button("🔄 Đặt lại đường đua", use_container_width=True):
    st.session_state["arena_frame"] = 0
    st.rerun()
ctrl4.caption("Hệ thống tự động rèn luyện & chạy vượt dốc liên tục không cần bấm tay.")

if auto_evolve:
    run_isaac_parallel_gym(generations=1, delay_sec=0.0)
    st.session_state["arena_frame"] = (st.session_state["arena_frame"] + 1) % 10

try:
    state = json.loads(REGISTRY_PATH.read_text(encoding="utf-8")) if REGISTRY_PATH.exists() else {}
except Exception:
    state = {}
champ = state.get("champion", {})
hist = state.get("history", [])
total_gen = state.get("generations_completed", len(hist))
frame = st.session_state["arena_frame"]

# 1. Hàng 4 chỉ số tổng quan nằm ngay đầu trang
m1, m2, m3, m4 = st.columns(4)
m1.metric("Tổng thế hệ đã học", f"Gen #{total_gen}", "+1 Gen / nhịp")
m2.metric("Điểm Vô địch (100 Worlds)", f"{champ.get('robust_fitness', 0):+.4f}", f"Avg100: {champ.get('avg_100_worlds', 0):+.3f}")
m3.metric("Chống sập đuôi trái (Tail 5%)", f"{champ.get('worst_5pct_tail', 0):+.3f}", f"Hedge: {champ.get('base_h', 0.85)*100:.1f}%")
m4.metric("Hệ số Basis (Sens)", f"{champ.get('basis_sens', 1.5):.2f}x", f"OFI: {champ.get('ofi_trigger', -800):.0f}")

# 2. Đường đua 12 tác nhân vượt 4 dốc rủi ro
st.markdown(f"### 🏟️ Đường đua Thế hệ #{total_gen} · Nhịp chạy {frame + 1}/10 (12 Tác nhân vượt 4 Dốc Rủi ro)")

obstacles = [
    (210, "Dốc 1: T+2.5 Lock", "#fbbf24"),
    (380, "Dốc 2: Sập sàn -7%", "#f43f5e"),
    (550, "Dốc 3: Basis VN30F", "#38bdf8"),
    (720, "Dốc 4: VSD IM 25%", "#a855f7"),
]

grid_lines = "".join(f'<line x1="{x}" y1="25" x2="{x}" y2="335" stroke="rgba(255,255,255,0.04)" stroke-width="1"/>' for x in range(70, 860, 70))
ramps_svg = ""
for ox, otitle, ocol in obstacles:
    ramps_svg += (
        f'<path d="M {ox-48} 325 Q {ox} 255 {ox+48} 325 Z" fill="rgba(251,146,60,0.18)" stroke="{ocol}" stroke-width="1.6"/>'
        f'<text x="{ox}" y="19" text-anchor="middle" fill="{ocol}" font-family="JetBrains Mono,monospace" font-size="11" font-weight="bold">{otitle}</text>'
        f'<line x1="{ox}" y1="26" x2="{ox}" y2="325" stroke="{ocol}" stroke-dasharray="4,4" stroke-opacity="0.35"/>'
    )

recent_12 = hist[-12:] if len(hist) >= 12 else (hist + [{}] * (12 - len(hist)))
agents_svg = ""
for i in range(12):
    y_pos = 44 + i * 24
    is_champ = (i == 0)
    entry = recent_12[-(i + 1)] if i < len(recent_12) else {}
    cand_fit = float(entry.get("candidate", {}).get("robust_fitness", 0.30))
    champ_fit = float(champ.get("robust_fitness", 0.45))

    ratio = 1.0 if is_champ else max(0.28, min(0.98, cand_fit / max(0.1, champ_fit)))
    max_x = 120.0 + ratio * 725.0
    cur_x = min(max_x, 85.0 + ((frame + 1) / 10.0) * 760.0)
    fallen = (not is_champ) and (cur_x >= max_x) and (max_x < 780.0)

    lift = 0.0
    for ox, _, _ in obstacles:
        if abs(cur_x - ox) < 46:
            lift = (1.0 - abs(cur_x - ox) / 46.0) * 20.0

    cy = y_pos - lift
    if is_champ:
        color = "#10b981"
        status_txt = "🏆 ĐÍCH AN TOÀN" if cur_x >= 830 else "⚡ VÔ ĐỊCH VƯỢT DỐC"
    elif fallen:
        color = "#f43f5e"
        status_txt = f"💥 NGÃ ({cand_fit:+.2f})"
    else:
        color = "#34d399"
        status_txt = f"🏃 LEO DỐC ({cand_fit:+.2f})"

    rot = "rotate(78)" if fallen else ("rotate(-15)" if lift > 3 else "rotate(0)")

    agents_svg += (
        f'<line x1="65" y1="{y_pos}" x2="845" y2="{y_pos}" stroke="rgba(255,255,255,0.05)" stroke-width="1"/>'
        f'<g transform="translate({cur_x:.1f},{cy:.1f}) {rot}">'
        f'<rect x="-12" y="-8" width="24" height="14" rx="4" fill="{color}" stroke="#040706" stroke-width="1.5"/>'
        f'<circle cx="6" cy="-2" r="2.5" fill="#040706"/>'
        f'</g>'
        f'<text x="12" y="{y_pos+4}" fill="#94a3b8" font-family="monospace" font-size="10">Bot #{i+1:02d}</text>'
        f'<text x="855" y="{y_pos+4}" fill="{color}" font-family="monospace" font-size="10" font-weight="bold">{status_txt}</text>'
    )

arena_svg = f"""
<svg viewBox="0 0 995 345" width="100%" height="345" style="background:linear-gradient(180deg,#08100d 0%,#0b1512 100%);border:1px solid rgba(16,185,129,0.35);border-radius:12px;">
  {grid_lines}
  {ramps_svg}
  <line x1="845" y1="25" x2="845" y2="335" stroke="#10b981" stroke-width="2.5"/>
  <text x="845" y="18" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="11" font-weight="bold">VẠCH ĐÍCH</text>
  {agents_svg}
</svg>
"""
st.markdown(f'<div class="notranslate" translate="no">{arena_svg}</div>', unsafe_allow_html=True)

# 3. Biểu đồ tiến hóa điểm số
st.markdown("### 📈 Biểu đồ Tiến hóa Điểm số qua từng Thế hệ")
if hist:
    chart_data = {
        "Điểm Ứng viên (Candidate)": [h.get("candidate", {}).get("robust_fitness", 0.0) for h in hist[-50:]],
        "Chống Sập Đuôi Trái (Tail 5%)": [h.get("candidate", {}).get("worst_5pct_tail", 0.0) for h in hist[-50:]],
    }
    st.line_chart(chart_data, height=180)

# 4. Khối Nạp Tri Thức – Kiểm Tra – Sửa Lỗi đặt gọn ở dưới cùng
st.markdown('<h3 class="notranslate" translate="no">🛡️ Vòng lặp Nạp Tri Thức – Kiểm Tra – Sửa Lỗi Có Kiểm Soát</h3>', unsafe_allow_html=True)
hc1, hc2, hc3 = st.columns([1.4, 1.4, 2.2])
if hc1.button("🧠 Nạp Tri Thức Mới", disabled=not is_admin, use_container_width=True):
    ingest_knowledge_and_verify("KNOWLEDGE_BASE_WARM_OPTIMIZATION", {"base_h": 0.012, "basis_sens": 0.15, "ofi_trigger": 20.0}, use_warm_start=True)
    st.rerun()
if hc2.button("🧪 Thử Nghiệm Tự Sửa Lỗi", disabled=not is_admin, use_container_width=True):
    ingest_knowledge_and_verify("ADVERSARIAL_NOISY_INPUT", {"base_h": -0.35, "basis_sens": -1.20, "ofi_trigger": -400.0})
    st.rerun()
hc3.caption("Mọi tri thức mới đều phải qua kiểm định mù OOS & bất biến toán học trước khi cập nhật.")

if LEDGER_PATH.exists():
    h_logs = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))[-5:][::-1]
    for item in h_logs:
        badge_col = "#10b981" if "PROMOTED" in item["status"] else "#f43f5e"
        err_html = (
            f"<br><span style='color:#fbbf24;'>⚠️ Mã lỗi phản hồi: {'; '.join(item.get('error_codes', []))}</span>"
            if item.get("error_codes")
            else ""
        )
        st.markdown(
            f"<div class='notranslate' translate='no' style='padding:8px 14px;margin-bottom:6px;border-left:3px solid {badge_col};background:rgba(10,16,14,0.85);font-family:JetBrains Mono,monospace;font-size:12px;color:#e2e8f0;'>"
            f"<b style='color:{badge_col};'>[{item['status']}]</b> Nguồn: <b>{item['knowledge_source']}</b> · "
            f"Fitness: {item['baseline_fitness']:+.4f} &rarr; {item['final_fitness']:+.4f} · SHA256: <code>{item['audit_sha256'][:12]}</code><br>"
            f"<span style='color:#94a3b8;'>↳ {' | '.join(item.get('actions', []))}</span>{err_html}</div>",
            unsafe_allow_html=True,
        )

if auto_evolve:
    time.sleep(0.85)
    st.rerun()
