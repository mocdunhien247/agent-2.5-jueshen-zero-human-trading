from __future__ import annotations

import streamlit as st

def _generate_jueshen_reply(user_q: str, ctx: dict) -> str:
    q = user_q.lower().strip()
    regime = ctx.get("regime", "S0")
    contracts = ctx.get("n_contracts", 0)
    p_lock = ctx.get("p_lock_pct", 0.0)
    h_pct = ctx.get("h_star_pct", 0.0)
    spot_px = ctx.get("spot_px", 1315.0)

    if any(k in q for k in ["cách dùng", "sử dụng", "bắt đầu", "làm sao", "a-z", "hướng dẫn"]):
        return (
            "### 🧭 Hướng Dẫn Sử Dụng JUESHEN_ZERO Trong 3 Bước:\n"
            "1. **Xem Phần 1 (4 thẻ trên cùng):** Thẻ nào báo **🟢 AN TOÀN** là dòng tiền ổn định; thẻ nào báo **🔴 CẤM MUA · PHÒNG HỘ** là thị trường đang nguy hiểm.\n"
            "2. **Bấm thử 3 nút kịch bản phía trên:** `🟢 Thị trường Bình thường`, `🔴 Giả lập Sập sàn T+2.5`, hoặc `⚡ Dữ liệu Thật 24/7`.\n"
            "3. **An tâm trải nghiệm:** Hệ thống khóa cứng chế độ **PAPER_ONLY**, không bao giờ phát sinh lệnh tiền thật."
        )

    if any(k in q for k in ["báo đỏ", "cấm mua", "sập sàn", "t+2.5", "phòng hộ", "short", "vn30f"]):
        if regime in ("S2", "S3"):
            return (
                f"### 🔴 Giải Thích Trạng Thái Báo Động ({regime}):\n"
                f"- **Tình hình:** Chỉ số ở mức **{spot_px:,.1f}**, nguy cơ kẹt sàn lên tới **{p_lock:.0f}%** (> 50%).\n"
                f"- **Hành động của Jueshen:** Tự động **khóa chiều mua mới** và đề xuất **Short {contracts} HĐ VN30F1M** (tỷ lệ **{h_pct:.0f}%**) để bù lỗ cho danh mục 1 tỷ VND đang kẹt T+2.5."
            )
        return (
            "### 🟢 Hiện Tại Thị Trường Đang An Toàn (S0):\n"
            "- Chưa có dấu hiệu sập sàn. Bạn hãy bấm thử nút **`🔴 Giả lập Sập sàn T+2.5`** ở đầu trang để xem Jueshen kích hoạt báo động đỏ và mở hợp đồng phòng hộ cứu tài khoản nhé!"
        )

    if any(k in q for k in ["tiền thật", "mất tiền", "paper_only", "an toàn", "rủi ro"]):
        return (
            "### 🛡️ Cam Kết An Toàn (`PAPER_ONLY`):\n"
            "- **Không giữ tiền, không đặt lệnh thật:** JUESHEN_ZERO chỉ phân tích và cảnh báo rủi ro (`live_execution = false`), bạn bấm thử thoải mái mà không lo mất tiền."
        )

    if any(k in q for k in ["đồng hồ", "ký quỹ", "vsd", "kẹt sàn", "chỉ số"]):
        return (
            "### ⏱️ Ý Nghĩa 3 Đồng Hồ Đo:\n"
            f"1. **Nguy cơ Kẹt sàn (`{p_lock:.0f}%`):** Vượt **50%** là tự động cấm mua mới.\n"
            f"2. **Tỷ lệ Phòng hộ (`{h_pct:.0f}%`):** Tỷ trọng danh mục được bảo vệ bằng phái sinh `VN30F1M`.\n"
            "3. **Mức Dùng Tiền Ký Quỹ:** Giữ tỷ lệ ký quỹ VSD trong ngưỡng an toàn (17.5% – 25%)."
        )

    return (
        f"Hiện hệ thống đang ở trạng thái **{regime}** (Nguy cơ kẹt sàn: **{p_lock:.0f}%**, Phòng hộ: **{contracts} HĐ VN30F1M**).\n\n"
        "Bạn có thể bấm các nút gợi ý phía trên hoặc hỏi mình về: *cách dùng web*, *tại sao báo cấm mua*, *ý nghĩa 3 đồng hồ đo*, hoặc *chế độ an toàn PAPER_ONLY*."
    )

@st.dialog("🧠 Trợ Lý Hướng Dẫn JUESHEN_ZERO", width="large")
def _open_floating_chat_dialog(ctx: dict) -> None:
    if "jueshen_chat_history" not in st.session_state:
        st.session_state["jueshen_chat_history"] = [
            {
                "role": "assistant",
                "content": "Xin chào! Mình là **Trợ lý hướng dẫn riêng của JUESHEN_ZERO**. Hãy chọn nhanh một câu hỏi bên dưới hoặc gõ thắc mắc của bạn về cách sử dụng trang web này nhé!",
            }
        ]

    q1, q2 = st.columns(2)
    q3, q4 = st.columns(2)
    quick_prompt = None
    if q1.button("🧭 Cách dùng web từ A-Z", use_container_width=True, key="dlg_q1"):
        quick_prompt = "Cách dùng web này từ A-Z như thế nào?"
    if q2.button("🔴 Tại sao báo Cấm mua?", use_container_width=True, key="dlg_q2"):
        quick_prompt = "Tại sao đang báo Cấm mua & Phòng hộ?"
    if q3.button("⏱️ Ý nghĩa 3 đồng hồ đo", use_container_width=True, key="dlg_q3"):
        quick_prompt = "Ý nghĩa 3 đồng hồ đo trên màn hình là gì?"
    if q4.button("💰 Có mất tiền thật không?", use_container_width=True, key="dlg_q4"):
        quick_prompt = "Dùng web này có mất tiền thật không?"

    with st.form("jueshen_floating_chat_form", clear_on_submit=True):
        c_in, c_btn = st.columns([4.2, 1.1])
        typed_q = c_in.text_input(
            "Hỏi trợ lý...",
            placeholder="Nhập câu hỏi về cách dùng Jueshen...",
            label_visibility="collapsed",
        )
        submitted = c_btn.form_submit_button("Gửi ➤", type="primary", use_container_width=True)

    active_q = quick_prompt or (typed_q.strip() if submitted and typed_q.strip() else None)
    if active_q:
        st.session_state["jueshen_chat_history"].append({"role": "user", "content": active_q})
        st.session_state["jueshen_chat_history"].append(
            {"role": "assistant", "content": _generate_jueshen_reply(active_q, ctx)}
        )
        st.session_state["jueshen_chat_history"] = st.session_state["jueshen_chat_history"][-8:]

    with st.container(height=280, border=True):
        for msg in st.session_state["jueshen_chat_history"]:
            with st.chat_message(msg["role"], avatar="🧠" if msg["role"] == "assistant" else "👤"):
                st.markdown(msg["content"])

def render_jueshen_guide_chat(ctx: dict) -> None:
    """Ghim nút trợ lý hình bộ não ở cạnh phải màn hình (kiểu floating tab)."""
    st.markdown("""
    <style>
      div.st-key-jueshen_side_dock {
        position: fixed !important;
        right: 0 !important;
        top: 46% !important;
        transform: translateY(-50%) !important;
        z-index: 999999 !important;
        width: auto !important;
      }
      div.st-key-jueshen_side_dock button {
        background: #ffffff !important;
        border: 2px solid #e2e8f0 !important;
        border-right: none !important;
        border-radius: 32px 0 0 32px !important;
        padding: 10px 14px 10px 16px !important;
        box-shadow: -4px 4px 18px rgba(0, 0, 0, 0.45) !important;
        font-size: 24px !important;
        line-height: 1 !important;
        min-height: 54px !important;
        transition: transform 0.15s ease !important;
      }
      div.st-key-jueshen_side_dock button:hover {
        transform: translateX(-4px) !important;
        background: #f8fafc !important;
      }
    </style>
    """, unsafe_allow_html=True)

    with st.container(key="jueshen_side_dock"):
        if st.button("🧠", help="Mở Trợ Lý Hướng Dẫn JUESHEN_ZERO", key="open_brain_dock_btn"):
            _open_floating_chat_dialog(ctx)
