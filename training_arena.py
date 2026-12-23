from __future__ import annotations

import json
import random
import time
from pathlib import Path
import streamlit as st

from scripts.autolearn_daemon import run_isaac_parallel_gym

st.set_page_config(
    page_title="JUESHEN_ZERO · Visual Multi-Agent Obstacle Arena",
    page_icon="🧬",
    layout="wide",
)

st.markdown("""
<style>
  @import url('https://googleapis.com');
  .block-container { padding-top: 2rem !important; max-width: 1340px !important; }
  div[data-testid="stMetricValue"] { font-size: 26px !important; }
  button[kind="primary"] {
    background-color: #10b981 !important;
    border-color: #10b981 !important;
    color: #040706 !important;
    font-weight: 800 !important;
  }
  .arena-header {
    display: flex; justify-content: space-between; align-items: center;
    padding: 14px 22px; border: 1px solid rgba(16, 185, 129, 0.35);
    background: rgba(4, 7, 6, 0.94); border-radius: 10px; margin-bottom: 16px;
    font-family: 'JetBrains Mono', monospace;
  }
</style>
<div class="arena-header notranslate" translate="no">
  <div style="font-size:16px;font-weight:800;color:#fff;">
    <span style="background:#10b981;color:#040706;padding:2px 8px;border-radius:4px;margin-right:10px;">ISAAC-SIM 2D</span>
    JUESHEN_ZERO // PHÒNG TẬP VƯỢT CHƯỚNG NGẠI VẬT ĐA TÁC NHÂN
  </div>
  <div style="color:#10b981;font-size:12px;border:1px solid rgba(16,185,129,0.4);padding:4px 10px;border-radius:4px;">
    ● SANDBOXED · PAPER_ONLY
  </div>
</div>
""", unsafe_allow_html=True)

REGISTRY_PATH = Path("data/autolearn_registry.json")
LOG_PATH = Path("/tmp/jueshen_gym.log")

ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([1.4, 1.4, 1.4, 1.8])
if ctrl1.button("⚡ Rèn luyện +5 Thế hệ", type="primary", use_container_width=True):
    with st.spinner("Đang thả 12 tác nhân vào 100 vũ trụ chướng ngại vật..."):
        run_isaac_parallel_gym(generations=5, delay_sec=0.0)
    st.rerun()

if ctrl2.button("🔥 Rèn luyện sâu +20 Thế hệ", use_container_width=True):
    with st.spinner("Đang mô phỏng 2,000 kịch bản sập sàn & lệch Basis..."):
        run_isaac_parallel_gym(generations=20, delay_sec=0.0)
    st.rerun()

auto_watch = ctrl3.toggle("🔄 Tự động xem trực tiếp (1.5s)", value=True)
ctrl4.caption("Xem trực tiếp các tác nhân AI leo qua 4 con dốc rủi ro thị trường.")

if REGISTRY_PATH.exists():
    state = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
else:
    run_isaac_parallel_gym(generations=3, delay_sec=0.0)
    state = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))

champ = state.get("champion", {})
hist = state.get("history", [])
total_gen = state.get("generations_completed", len(hist))

m1, m2, m3, m4 = st.columns(4)
m1.metric("Tổng thế hệ đã học", f"Gen #{total_gen}", "100 Worlds / Gen")
m2.metric("Điểm Thích nghi Vô địch", f"{champ.get('robust_fitness', 0):+.4f}", f"Avg100: {champ.get('avg_100_worlds', 0):+.3f}")
m3.metric("Chống sập đuôi trái (Tail 5%)", f"{champ.get('worst_5pct_tail', 0):+.3f}", f"Hedge: {champ.get('base_h', 0.85)*100:.1f}%")
m4.metric("Hệ số Basis (Sens)", f"{champ.get('basis_sens', 1.5):.2f}x", f"OFI: {champ.get('ofi_trigger', -800):.0f}")

# === SÂN ĐẤU MÔ PHỎNG TRỰC QUAN 12 TÁC NHÂN VƯỢT 4 DỐC CHƯỚNG NGẠI VẬT (KIỂU ISAAC LAB) ===
st.markdown("### 🏟️ Mô phỏng Trực quan: 12 Tác nhân AI Vượt 4 Dốc Rủi ro Thị trường")

rng = random.Random(total_gen * 17 + int(time.time() * 2))
lanes_svg = []
obstacles = [
    (180, "Dốc 1: T+2.5 Lock", "#fbbf24"),
    (360, "Dốc 2: Sập sàn -7%", "#f43f5e"),
    (540, "Dốc 3: Basis VN30F", "#38bdf8"),
    (720, "Dốc 4: VSD IM 25%", "#a855f7"),
]

# Vẽ nền sàn lưới 3D giả lập & 4 ngọn đồi chướng ngại vật (giống sân tập robot NVIDIA)
grid_lines = "".join(f'<line x1="{x}" y1="25" x2="{x}" y2="335" stroke="rgba(255,255,255,0.04)" stroke-width="1"/>' for x in range(60, 880, 60))
ramps_svg = ""
for ox, otitle, ocol in obstacles:
    ramps_svg += (
        f'<path d="M {ox-45} 325 Q {ox} 265 {ox+45} 325 Z" fill="rgba(251,146,60,0.16)" stroke="{ocol}" stroke-width="1.5"/>'
        f'<text x="{ox}" y="20" text-anchor="middle" fill="{ocol}" font-family="JetBrains Mono,monospace" font-size="11" font-weight="bold">{otitle}</text>'
        f'<line x1="{ox}" y1="28" x2="{ox}" y2="325" stroke="{ocol}" stroke-dasharray="4,4" stroke-opacity="0.35"/>'
    )

# Vẽ 12 tác nhân AI đang chạy đua vượt chướng ngại vật
agents_svg = ""
for i in range(12):
    y_pos = 44 + i * 24
    is_champ = (i == 0)
    # Tác nhân vô địch luôn vượt qua cả 4 dốc; các ứng viên khác có xác suất ngã ở dốc 1-3 để rút kinh nghiệm
    if is_champ:
        prog = rng.uniform(760, 835)
        fallen = False
    else:
        skill = min(0.95, 0.45 + (total_gen / 300.0) + rng.uniform(-0.25, 0.25))
        prog = 95 + skill * 730
        fallen = prog < 700 and rng.random() < 0.55

    # Tính độ cao nhún lên khi leo qua từng con dốc
    lift = 0.0
    for ox, _, _ in obstacles:
        if abs(prog - ox) < 42:
            lift = (1.0 - abs(prog - ox) / 42.0) * 18.0

    cy = y_pos - lift
    color = "#10b981" if is_champ else ("#f43f5e" if fallen else "#34d399")
    status_txt = "🏆 VÔ ĐỊCH (SỐNG SÓT)" if is_champ else ("💥 NGÃ (HỌC BÀI HỌC)" if fallen else "⚡ ĐANG VƯỢT DỐC")
    rot = "rotate(75)" if fallen else ("rotate(-12)" if lift > 3 else "rotate(0)")

    agents_svg += (
        f'<line x1="55" y1="{y_pos}" x2="845" y2="{y_pos}" stroke="rgba(255,255,255,0.05)" stroke-width="1"/>'
        f'<g transform="translate({prog:.1f},{cy:.1f}) {rot}">'
        f'<rect x="-11" y="-8" width="22" height="14" rx="4" fill="{color}" stroke="#040706" stroke-width="1.5"/>'
        f'<circle cx="6" cy="-2" r="2.5" fill="#040706"/>'
        f'</g>'
        f'<text x="12" y="{y_pos+4}" fill="#94a3b8" font-family="monospace" font-size="10">Bot #{i+1:02d}</text>'
        f'<text x="855" y="{y_pos+4}" fill="{color}" font-family="monospace" font-size="10" font-weight="bold">{status_txt}</text>'
    )

arena_svg = f"""
<svg viewBox="0 0 990 345" width="100%" height="345" style="background:linear-gradient(180deg,#08100d 0%,#0b1512 100%);border:1px solid rgba(16,185,129,0.3);border-radius:12px;">
  {grid_lines}
  {ramps_svg}
  <line x1="845" y1="25" x2="845" y2="335" stroke="#10b981" stroke-width="2.5"/>
  <text x="845" y="18" text-anchor="middle" fill="#10b981" font-family="monospace" font-size="11" font-weight="bold">ĐÍCH AN TOÀN</text>
  {agents_svg}
</svg>
"""
st.markdown(f'<div class="notranslate" translate="no">{arena_svg}</div>', unsafe_allow_html=True)

st.markdown("### 📈 Biểu đồ Tiến hóa Điểm số qua từng Thế hệ")
if hist:
    chart_data = {
        "Điểm Ứng viên (Candidate)": [h.get("candidate", {}).get("robust_fitness", 0.0) for h in hist[-50:]],
        "Chống Sập Đuôi Trái (Tail 5%)": [h.get("candidate", {}).get("worst_5pct_tail", 0.0) for h in hist[-50:]],
    }
    st.line_chart(chart_data, height=190)

if auto_watch:
    time.sleep(1.5)
    st.rerun()
