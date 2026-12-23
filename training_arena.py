from __future__ import annotations

import json
import time
from pathlib import Path
import streamlit as st

from scripts.autolearn_daemon import run_isaac_parallel_gym

st.set_page_config(
    page_title="JUESHEN_ZERO · 100-World Training Arena",
    page_icon="🧬",
    layout="wide",
)

st.markdown("""
<style>
  @import url('https://googleapis.com');
  .block-container { padding-top: 2rem !important; max-width: 1320px !important; }
  button[kind="primary"] {
    background-color: #10b981 !important;
    border-color: #10b981 !important;
    color: #040706 !important;
    font-weight: 800 !important;
  }
  div[data-testid="stMetricValue"] { font-size: 26px !important; }
  .arena-header {
    display: flex; justify-content: space-between; align-items: center;
    padding: 14px 22px; border: 1px solid rgba(16, 185, 129, 0.35);
    background: rgba(4, 7, 6, 0.94); border-radius: 10px; margin-bottom: 18px;
    font-family: 'JetBrains Mono', monospace;
  }
</style>
<div class="arena-header notranslate" translate="no">
  <div style="font-size:16px;font-weight:800;color:#fff;">
    <span style="background:#10b981;color:#040706;padding:2px 8px;border-radius:4px;margin-right:10px;">ISAAC-GYM</span>
    JUESHEN_ZERO // 100-WORLD PARALLEL TRAINING ARENA
  </div>
  <div style="color:#10b981;font-size:12px;border:1px solid rgba(16,185,129,0.4);padding:4px 10px;border-radius:4px;">
    ● SANDBOXED · PAPER_ONLY
  </div>
</div>
""", unsafe_allow_html=True)

REGISTRY_PATH = Path("data/autolearn_registry.json")
LOG_PATH = Path("/tmp/jueshen_gym.log")

# Thanh điều khiển phòng tập
ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([1.4, 1.4, 1.4, 1.8])
if ctrl1.button("⚡ Rèn luyện ngay +5 Thế hệ", type="primary", use_container_width=True):
    with st.spinner("Đang mô phỏng song song qua 100 vũ trụ thị trường..."):
        run_isaac_parallel_gym(generations=5, delay_sec=0.0)
    st.rerun()

if ctrl2.button("🔥 Rèn luyện sâu +20 Thế hệ", use_container_width=True):
    with st.spinner("Đang chạy 2,000 kịch bản biến thể ngẫu nhiên..."):
        run_isaac_parallel_gym(generations=20, delay_sec=0.0)
    st.rerun()

auto_watch = ctrl3.toggle("🔄 Tự động theo dõi (2s)", value=False)
ctrl4.caption("Bật để tự động cập nhật biểu đồ & nhật ký từ tiến trình chạy ngầm 24/7.")

# Đọc dữ liệu nhà vô địch & lịch sử tiến hóa
if REGISTRY_PATH.exists():
    state = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
else:
    run_isaac_parallel_gym(generations=3, delay_sec=0.0)
    state = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))

champ = state.get("champion", {})
hist = state.get("history", [])
total_gen = state.get("generations_completed", len(hist))

# 4 Chỉ số Vô địch hiện tại
m1, m2, m3, m4 = st.columns(4)
m1.metric("Tổng thế hệ đã rèn luyện", f"Gen #{total_gen}", "100 Worlds / Gen")
m2.metric("Điểm Thích nghi Vô địch", f"{champ.get('robust_fitness', 0):+.4f}", f"Avg100: {champ.get('avg_100_worlds', 0):+.3f}")
m3.metric("Chống sập đuôi trái (Tail 5%)", f"{champ.get('worst_5pct_tail', 0):+.3f}", f"Base Hedge: {champ.get('base_h', 0.85)*100:.1f}%")
m4.metric("Hệ số Basis (Sens)", f"{champ.get('basis_sens', 1.5):.2f}x", f"OFI: {champ.get('ofi_trigger', -800):.0f}")

st.markdown("### 📈 Biểu đồ Tiến hóa Điểm số qua từng Thế hệ")
if hist:
    chart_data = {
        "Điểm Ứng viên (Candidate)": [h.get("candidate", {}).get("robust_fitness", 0.0) for h in hist[-50:]],
        "Chống Sập Đuôi Trái (Tail 5%)": [h.get("candidate", {}).get("worst_5pct_tail", 0.0) for h in hist[-50:]],
    }
    st.line_chart(chart_data, height=220)

col_left, col_right = st.columns([1.45, 1])

with col_left:
    st.markdown("### 🏆 Lịch sử 10 Thế hệ Gần nhất")
    recent = hist[-10:][::-1]
    rows_html = "".join(
        f"<tr style='border-bottom:1px solid rgba(255,255,255,0.07);'>"
        f"<td style='padding:7px;color:#10b981;font-weight:700;'>Gen #{h.get('gen')}</td>"
        f"<td style='padding:7px;'>h={h.get('candidate',{}).get('base_h',0):.3f} · sens={h.get('candidate',{}).get('basis_sens',0):.2f}</td>"
        f"<td style='padding:7px;'>{h.get('candidate',{}).get('robust_fitness',0):+.4f}</td>"
        f"<td style='padding:7px;'>{'🏆 THĂNG CẤP' if h.get('promoted') else '🛡️ GIỮ NGUYÊN'}</td>"
        f"<td style='padding:7px;color:#64748b;'>{h.get('champion_sha256','')[:12]}</td>"
        f"</tr>"
        for h in recent
    )
    st.markdown(
        f"<table class='notranslate' translate='no' style='width:100%;font-family:JetBrains Mono,monospace;font-size:12px;color:#e2e8f0;border-collapse:collapse;background:rgba(10,16,14,0.85);border-radius:8px;'>"
        f"<thead><tr style='color:#94a3b8;border-bottom:1px solid rgba(255,255,255,0.15);text-align:left;'>"
        f"<th style='padding:8px;'>Thế hệ</th><th style='padding:8px;'>Tham số</th><th style='padding:8px;'>Fitness</th><th style='padding:8px;'>Quyết định</th><th style='padding:8px;'>SHA-256</th>"
        f"</tr></thead><tbody>{rows_html}</tbody></table>",
        unsafe_allow_html=True,
    )

with col_right:
    st.markdown("### 🖥️ Luồng Nhật ký Trực tiếp (`/tmp/jueshen_gym.log`)")
    if LOG_PATH.exists():
        log_lines = LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()[-14:]
        st.code("\n".join(log_lines) if log_lines else "Đang chờ nhịp log tiếp theo...", language="text")
    else:
        st.info("Tiến trình nền chưa ghi log. Bấm 'Rèn luyện ngay +5 Thế hệ' để chạy trực tiếp.")

if auto_watch:
    time.sleep(2.0)
    st.rerun()
