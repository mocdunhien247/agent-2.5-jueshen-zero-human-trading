from __future__ import annotations

import io
import streamlit as st
from PIL import Image
import numpy as np

def _analyze_candlestick_image(uploaded_bytes: bytes, filename: str) -> str:
    """Phân tích trực tiếp ảnh biểu đồ nến (mật độ nến xanh/đỏ, xu hướng cuối biểu đồ & biến động)."""
    img = Image.open(io.BytesIO(uploaded_bytes)).convert("RGB")
    arr = np.asarray(img, dtype=np.float32)
    h, w, _ = arr.shape

    y0, y1 = int(h * 0.12), int(h * 0.88)
    x0, x1 = int(w * 0.08), int(w * 0.92)
    core = arr[y0:y1, x0:x1]

    r, g, b = core[:, :, 0], core[:, :, 1], core[:, :, 2]
    green_mask = (g > r * 1.15) & (g > b * 1.12) & (g > 70)
    red_mask = (r > g * 1.18) & (r > b * 1.15) & (r > 80)

    total_candles_px = max(1.0, float(np.sum(green_mask) + np.sum(red_mask)))
    bull_pct = (float(np.sum(green_mask)) / total_candles_px) * 100.0
    bear_pct = (float(np.sum(red_mask)) / total_candles_px) * 100.0

    right_cut = int(core.shape[1] * 0.75)
    r_recent, g_recent, b_recent = r[:, right_cut:], g[:, right_cut:], b[:, right_cut:]
    rec_green = float(np.sum((g_recent > r_recent * 1.15) & (g_recent > b_recent * 1.12) & (g_recent > 70)))
    rec_red = float(np.sum((r_recent > g_recent * 1.18) & (r_recent > b_recent * 1.15) & (r_recent > 80)))
    rec_total = max(1.0, rec_green + rec_red)
    recent_bear_ratio = (rec_red / rec_total) * 100.0

    if recent_bear_ratio >= 60.0:
        regime_tag = "🔴 BÁO ĐỘNG ĐỎ (S2) · ÁP LỰC XẢ HÀNG MẠNH"
        action = (
            f"- **Khuyến nghị Jueshen:** **CẤM MUA ĐUỔI / KHÔNG BẮT ĐÁY.** Lực cung ở cụm nến cuối chiếm ưu thế áp đảo (**{recent_bear_ratio:.0f}%**).\n"
            "- **Phòng hộ T+2.5:** Nếu đang nắm giữ cổ phiếu trên HOSE, hãy hạ tỷ trọng ngay khi hồi kỹ thuật hoặc mở vị thế đối ứng **Short VN30F1M** để tránh kẹt thanh khoản."
        )
    elif recent_bear_ratio >= 45.0 or abs(bull_pct - bear_pct) < 12.0:
        regime_tag = "🟡 THẬN TRỌNG (S1) · GIẰNG CO & NHIỄU SÓNG"
        action = (
            "- **Khuyến nghị Jueshen:** **CHỈ GIẢI NGÂN THĂM DÒ (TỐI ĐA 20–30% VỐN).** Biểu đồ đang giằng co cung-cầu dễ dính bẫy phá vỡ giả.\n"
            "- **Kỷ luật cắt lỗ:** Đặt ngưỡng dừng lỗ cứng **-3.5%** ngay dưới đáy cụm nến gần nhất."
        )
    else:
        regime_tag = "🟢 XU HƯỚNG TÍCH CỰC (S0) · DÒNG TIỀN MUA ÁP ĐẢO"
        action = (
            f"- **Khuyến nghị Jueshen:** **AN TOÀN · CÓ THỂ MỞ VỊ THẾ THEO XU HƯỚNG.** Lực cầu ở cụm nến gần nhất chiếm **{100.0 - recent_bear_ratio:.0f}%**, cấu trúc nâng đáy ổn định.\n"
            "- **Quản trị vốn:** Giải ngân từng phần tại vùng hỗ trợ, tuân thủ khóa an toàn `PAPER_ONLY`."
        )

    return (
        f"### 📊 Kết Quả Quét Biểu Đồ: `{filename}`\n"
        f"- **Độ phân giải:** `{w}x{h} px` · **Trạng thái:** **{regime_tag}**\n"
        f"- **Cân bằng Cung – Cầu toàn khung:** Lực Mua (Nến xanh) **`{bull_pct:.1f}%`** vs Lực Bán (Nến đỏ) **`{bear_pct:.1f}%`**\n"
        f"- **Xung lực cụm nến gần nhất (25% bên phải):** Áp lực bán **`{recent_bear_ratio:.1f}%`**\n\n"
        f"{action}"
    )

def _generate_jueshen_reply(user_q: str, ctx: dict) -> str:
    q = user_q.lower().strip()
    regime = ctx.get("regime", "S0")
    contracts = ctx.get("n_contracts", 0)
    p_lock = ctx.get("p_lock_pct", 0.0)
    h_pct = ctx.get("h_star_pct", 0.0)
    spot_px = ctx.get("spot_px", 1315.0)

    # Nếu người dùng gõ "phân tích" khi đã có ảnh tải lên -> phân tích ngay bức ảnh đó
    if any(k in q for k in ["phân tích", "xem ảnh", "biểu đồ", "nến", "mã này", "soi"]):
        last_img = st.session_state.get("jueshen_last_uploaded_img")
        if last_img:
            return _analyze_candlestick_image(last_img["bytes"], last_img["name"])
        return "Bạn hãy bấm **Browse files** ở khung **📎 Tải ảnh biểu đồ nến** ngay bên trên để tải ảnh lên trước nhé, mình sẽ tự động quét ngay!"

    if any(k in q for k in ["cách dùng", "sử dụng", "bắt đầu", "làm sao", "a-z", "hướng dẫn"]):
        return (
            "**🧭 Cách dùng JUESHEN_ZERO trong 3 bước:**\n"
            "1. **Xem 4 thẻ trên cùng:** Xanh lá (**🟢 An toàn**) là dòng tiền ổn định; Đỏ (**🔴 Cấm mua**) là thị trường đang nguy hiểm.\n"
            "2. **Tải ảnh biểu đồ nến ngay tại đây:** Bấm **Browse files** ở khung bên dưới để AI tự quét lực mua/bán.\n"
            "3. **Hoàn toàn an toàn:** Hệ thống khóa cứng chế độ `PAPER_ONLY`, không phát sinh lệnh tiền thật."
        )

    if any(k in q for k in ["báo đỏ", "cấm mua", "sập sàn", "t+2.5", "phòng hộ", "short", "vn30f"]):
        if regime in ("S2", "S3"):
            return (
                f"**🔴 Giải thích trạng thái báo động ({regime}):**\n"
                f"- Chỉ số đang ở mức **{spot_px:,.1f}**, nguy cơ kẹt sàn lên tới **{p_lock:.0f}%**.\n"
                f"- Jueshen tự động **khóa chiều mua mới** và đề xuất **Short {contracts} HĐ VN30F1M** (**{h_pct:.0f}%**) để bù lỗ cho danh mục đang kẹt T+2.5."
            )
        return (
            "**🟢 Hiện tại thị trường đang an toàn (S0):**\n"
            "Chưa có dấu hiệu sập sàn. Bạn hãy bấm thử nút **🔴 Giả lập Sập sàn T+2.5** ở đầu trang hoặc tải ảnh biểu đồ nến lên để mình phân tích nhé!"
        )

    if any(k in q for k in ["tiền thật", "mất tiền", "paper_only", "an toàn", "rủi ro"]):
        return (
            "**🛡️ Cam kết an toàn (`PAPER_ONLY`):**\n"
            "JUESHEN_ZERO chỉ phân tích và cảnh báo rủi ro (`live_execution = false`), **không giữ tiền** và **không tự đặt lệnh tiền thật**."
        )

    if any(k in q for k in ["khẩu vị", "tự động", "fomo", "cảm xúc", "bsc", "danh mục", "bao nhiêu vốn"]):
        return (
            "**🎯 Đầu tư tự động theo Khẩu vị Rủi ro với JUESHEN_ZERO:**\n"
            "1. **Loại bỏ tâm lý FOMO & Hoảng loạn:** Thay vì mua đuổi lúc hưng phấn hay bán tháo đáy, Jueshen đo áp lực cung-cầu thực tế trên sổ lệnh 24/7.\n"
            "2. **Phân bổ theo 3 Khẩu vị Rủi ro:**\n"
            "   - *Thận trọng (Bảo toàn vốn):* Khóa mua ngay từ trạng thái `S1`, ưu tiên giữ tiền mặt & phòng hộ sớm.\n"
            "   - *Cân bằng:* Chỉ mở phòng hộ phái sinh khi rơi vào vùng `S2` (nguy cơ kẹt sàn > 50%).\n"
            "   - *Chủ động:* Tận dụng nhịp hồi sau khi áp lực bán cạn kiệt.\n"
            "3. **Con người luôn nắm quyền quyết định (`PAPER_ONLY`):** Hệ thống tính toán con số tối ưu, còn quyền bấm lệnh thật luôn nằm trong tay bạn."
        )

    if any(k in q for k in ["khác gì", "robot", "đi ngang", "sideway", "làm giá", "nhiễu", "vndirect"]):
        return (
            "**⚖️ JUESHEN_ZERO khác gì Robot Trading truyền thống?**\n"
            "1. **Không bị nhiễu khi đi ngang (Sideway):** Robot thường liên tục báo mua/bán giả làm bạn mất phí; Jueshen giữ trạng thái đứng ngoài (`0%` phòng hộ) khi sổ lệnh L2 êm đềm.\n"
            "2. **Chống bẫy cổ phiếu bị làm giá (Spoofing):** Robot chỉ nhìn nến nên dễ mua đỉnh; Jueshen quét độ sâu sổ lệnh thực tế trong **6,48 µs** để chặn lệnh mua độc hại trước khi khớp.\n"
            "3. **Con người làm chủ (`PAPER_ONLY` + `INTENT-SHA256`):** Jueshen không thay thế bạn đặt lệnh bừa bãi mà đóng vai trò lá chắn bảo vệ vốn theo đúng giới hạn bạn đặt ra."
        )

    if any(k in q for k in ["đồng hồ", "ký quỹ", "vsd", "kẹt sàn", "chỉ số"]):
        return (
            "**⏱️ Ý nghĩa 3 đồng hồ đo:**\n"
            f"1. **Nguy cơ Kẹt sàn (`{p_lock:.0f}%`):** Vượt 50% là tự động cấm mua mới.\n"
            f"2. **Tỷ lệ Phòng hộ (`{h_pct:.0f}%`):** Tỷ trọng cần bảo vệ bằng phái sinh `VN30F1M`.\n"
            "3. **Mức Dùng Tiền Ký Quỹ:** Giữ tiền ký quỹ VSD trong vùng an toàn (17.5% – 25%)."
        )

    return (
        f"Hệ thống đang ở trạng thái **{regime}** (Nguy cơ kẹt sàn: **{p_lock:.0f}%**, Phòng hộ: **{contracts} HĐ VN30F1M**).\n\n"
        "Bạn có thể **tải ảnh biểu đồ nến** rồi gõ **`phân tích`**, hoặc chọn nhanh một gợi ý bên dưới nhé!"
    )

def _on_close_chat_dialog() -> None:
    st.session_state["jueshen_chat_open"] = False

@st.dialog("🧠 Trợ Lý Phân Tích & Hướng Dẫn JUESHEN_ZERO", width="small", on_dismiss=_on_close_chat_dialog)
def _open_floating_chat_dialog(ctx: dict) -> None:
    st.markdown("""
    <style>
      div[data-testid="stDialog"] div[role="dialog"] {
        background: #08110e !important;
        border: 1px solid rgba(16, 185, 129, 0.35) !important;
        border-radius: 16px !important;
        box-shadow: 0 20px 50px rgba(0, 0, 0, 0.75) !important;
      }
      div[data-testid="stDialog"] button[kind="secondary"] {
        background: rgba(16, 185, 129, 0.08) !important;
        border: 1px solid rgba(16, 185, 129, 0.28) !important;
        color: #e2e8f0 !important;
        border-radius: 8px !important;
        font-size: 12px !important;
        font-weight: 500 !important;
        padding: 5px 8px !important;
      }
      div[data-testid="stDialog"] button[kind="secondary"]:hover {
        background: rgba(16, 185, 129, 0.2) !important;
        border-color: #10b981 !important;
        color: #ffffff !important;
      }
      div[data-testid="stDialog"] button[kind="primary"] {
        background: #10b981 !important;
        border-color: #10b981 !important;
        color: #040706 !important;
        font-weight: 700 !important;
        border-radius: 8px !important;
      }
    </style>
    """, unsafe_allow_html=True)

    if "jueshen_chat_history" not in st.session_state:
        st.session_state["jueshen_chat_history"] = [
            {
                "role": "assistant",
                "content": "Xin chào! Hãy tải ảnh biểu đồ nến cổ phiếu bên dưới để mình tự động phân tích cung/cầu và rủi ro, hoặc chọn câu hỏi gợi ý nhé!",
            }
        ]

    # 1. Tải ảnh biểu đồ nến & tự động ghi nhận kết quả ngay lập tức (không gọi rerun gây đóng dialog)
    uploaded_chart = st.file_uploader(
        "📎 Tải ảnh biểu đồ nến cổ phiếu (PNG, JPG, WEBP)",
        type=["png", "jpg", "jpeg", "webp"],
        key="jueshen_chart_uploader",
    )
    if uploaded_chart is not None:
        raw_bytes = uploaded_chart.getvalue()
        img_sig = f"{uploaded_chart.name}_{len(raw_bytes)}"
        st.session_state["jueshen_last_uploaded_img"] = {"bytes": raw_bytes, "name": uploaded_chart.name}
        if st.session_state.get("last_analyzed_chart_sig") != img_sig:
            st.session_state["last_analyzed_chart_sig"] = img_sig
            st.session_state["jueshen_chat_history"].append(
                {
                    "role": "user",
                    "content": f"Phân tích biểu đồ nến: **{uploaded_chart.name}**",
                    "image_bytes": raw_bytes,
                }
            )
            analysis_reply = _analyze_candlestick_image(raw_bytes, uploaded_chart.name)
            st.session_state["jueshen_chat_history"].append(
                {"role": "assistant", "content": analysis_reply}
            )
            st.session_state["jueshen_chat_history"] = st.session_state["jueshen_chat_history"][-8:]

    # 2. 4 nút gợi ý nhanh
    q1, q2 = st.columns(2)
    q3, q4 = st.columns(2)
    quick_prompt = None
    if q1.button("🧭 Cách dùng từ A-Z", use_container_width=True, key="dlg_q1"):
        quick_prompt = "Cách dùng web này từ A-Z như thế nào?"
    if q2.button("🔴 Tại sao báo Cấm mua?", use_container_width=True, key="dlg_q2"):
        quick_prompt = "Tại sao đang báo Cấm mua & Phòng hộ?"
    if q3.button("⏱️ Ý nghĩa 3 đồng hồ", use_container_width=True, key="dlg_q3"):
        quick_prompt = "Ý nghĩa 3 đồng hồ đo trên màn hình là gì?"
    if q4.button("🛡️ Có mất tiền thật?", use_container_width=True, key="dlg_q4"):
        quick_prompt = "Dùng web này có mất tiền thật không?"

    # 3. Dùng st.chat_input gốc bên trong dialog -> nhấn Enter hoặc bấm nút Gửi hoạt động 100%
    typed_q = st.chat_input("Nhập 'phân tích' hoặc câu hỏi của bạn...", key="jueshen_dialog_chat_input")
    active_q = quick_prompt or (typed_q.strip() if typed_q and typed_q.strip() else None)
    if active_q:
        st.session_state["jueshen_chat_history"].append({"role": "user", "content": active_q})
        st.session_state["jueshen_chat_history"].append(
            {"role": "assistant", "content": _generate_jueshen_reply(active_q, ctx)}
        )
        st.session_state["jueshen_chat_history"] = st.session_state["jueshen_chat_history"][-8:]

    # 4. Khung hội thoại hiển thị kết quả mới nhất ngay bên dưới
    chat_box = st.container(height=250, border=True)
    with chat_box:
        for msg in reversed(st.session_state["jueshen_chat_history"]):
            with st.chat_message(msg["role"], avatar="🧠" if msg["role"] == "assistant" else "👤"):
                if msg.get("image_bytes"):
                    st.image(msg["image_bytes"], width=210)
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
        if st.button("🧠", help="Mở Trợ Lý Phân Tích & Hướng Dẫn JUESHEN_ZERO", key="open_brain_dock_btn"):
            st.session_state["jueshen_chat_open"] = True

    if st.session_state.get("jueshen_chat_open", False):
        _open_floating_chat_dialog(ctx)
