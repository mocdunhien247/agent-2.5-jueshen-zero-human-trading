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
            "### 🧭 Hướng Dẫn Sử Dụng JUESHEN_ZERO Trong 3 Bước Đơn Giản:\n"
            "1. **Xem ngay Phần 1 (4 thẻ trên cùng):** Đây là kết quả Jueshen tự động quét thị trường. Thẻ nào báo **🟢 AN TOÀN** là dòng tiền ổn định; thẻ nào báo **🔴 CẤM MUA · PHÒNG HỘ** là thị trường đang nguy hiểm.\n"
            "2. **Bấm thử 3 nút kịch bản phía trên:**\n"
            "   - **`🟢 Thị trường Bình thường`:** Xem trạng thái êm đềm (không tốn phí phòng hộ).\n"
            "   - **`🔴 Giả lập Sập sàn T+2.5`:** Xem AI tự động khóa mua và tính số hợp đồng phái sinh cứu tài khoản.\n"
            "   - **`⚡ Dữ liệu Thật 24/7`:** Xem giá thật của Bitcoin, Ethereum, Vàng cập nhật từng nhịp.\n"
            "3. **An tâm trải nghiệm:** Hệ thống đang khóa cứng chế độ **PAPER_ONLY**, bạn bấm thử thoải mái mà không phát sinh lệnh tiền thật."
        )

    if any(k in q for k in ["báo đỏ", "cấm mua", "sập sàn", "t+2.5", "phòng hộ", "short", "vn30f"]):
        if regime in ("S2", "S3"):
            return (
                f"### 🔴 Giải Thích Trạng Thái Báo Động Hiện Tại ({regime}):\n"
                f"- **Chuyện gì đang xảy ra?** Chỉ số cơ sở đang ở mức **{spot_px:,.1f}**, nguy cơ kẹt sàn mất thanh khoản bên mua đã vọt lên **{p_lock:.0f}%** (vượt ngưỡng an toàn 50%).\n"
                f"- **Jueshen bảo vệ bạn thế nào?** Hệ thống lập tức **khóa chiều mua mới** để bạn không bắt đáy sai lầm, đồng thời đề xuất tỷ lệ phòng hộ **{h_pct:.0f}%** (tương đương **Bán khống / Short {contracts} HĐ VN30F1M**) để lấy lãi phái sinh bù lỗ cho danh mục cổ phiếu 1 tỷ VND đang kẹt T+2.5."
            )
        return (
            "### 🟢 Hiện Tại Thị Trường Đang An Toàn (S0):\n"
            "- Lúc này chưa có dấu hiệu sập sàn nên Jueshen không kích hoạt báo đỏ.\n"
            "- Bạn hãy thử bấm nút **`🔴 Giả lập Sập sàn T+2.5`** ở trên cùng để tận mắt xem Jueshen tự động bật báo động đỏ và mở hợp đồng phòng hộ cứu tài khoản như thế nào nhé!"
        )

    if any(k in q for k in ["tiền thật", "mất tiền", "paper_only", "an toàn", "rủi ro", "lừa đảo"]):
        return (
            "### 🛡️ Cam Kết An Toàn Tuyệt Đối (`PAPER_ONLY`):\n"
            "- **Không bao giờ mất tiền:** JUESHEN_ZERO là phần mềm phân tích và quản trị rủi ro, **không giữ tiền của bạn** và **không tự ý đặt lệnh tiền thật** (`live_execution = false`).\n"
            "- Bạn có thể bấm bất kỳ nút nào trên trang web để kiểm tra thuật toán mà hoàn toàn yên tâm về tài chính."
        )

    if any(k in q for k in ["đồng hồ", "ký quỹ", "vsd", "kẹt sàn", "chỉ số"]):
        return (
            "### ⏱️ Ý Nghĩa 3 Đồng Hồ Đo Trên Màn Hình:\n"
            f"1. **Nguy cơ Kẹt sàn (Hiện tại: `{p_lock:.0f}%`):** Đo áp lực bán tháo trên sổ lệnh. Cứ vượt **50%** là Jueshen tự động cấm mua mới.\n"
            f"2. **Tỷ lệ Phòng hộ Đề xuất (Hiện tại: `{h_pct:.0f}%`):** Tỷ trọng danh mục cần được bảo vệ bằng hợp đồng tương lai `VN30F1M`.\n"
            "3. **Mức Dùng Tiền Ký Quỹ An Toàn:** Đảm bảo tiền ký quỹ tại VSD luôn nằm trong vùng an toàn (17.5% – 25%), tránh bị Call Margin."
        )

    if any(k in q for k in ["bot", "telegram", "kết nối", "tích hợp", "json", "sửa", "admin", "mật khẩu"]):
        return (
            "### 🤖 Kết Nối Thực Tế & Phân Quyền:\n"
            "- **Nhận cảnh báo về điện thoại:** Bấm nút **`📲 Gửi Cảnh Báo Này Về Điện Thoại (Telegram)`** ngay dưới 3 đồng hồ đo.\n"
            "- **Tải cấu hình cho Bot riêng:** Mở mục **`⚙️ Xem Chi Tiết Kỹ Thuật...`** ở cuối trang và bấm **`⬇️ Tải Cấu Hình Bảo Vệ Cho Bot (Policy JSON)`**.\n"
            "- **Quyền chỉnh sửa:** Khách tham quan chỉ được xem và dùng thử. Chỉ Chủ sở hữu nhập đúng mật khẩu ở thanh bên trái (`>`) mới có quyền sửa cấu hình hệ thống."
        )

    return (
        "### 💬 Trợ Lý Hướng Dẫn JUESHEN_ZERO:\n"
        f"Hiện hệ thống đang ở trạng thái **{regime}** (Nguy cơ kẹt sàn: **{p_lock:.0f}%**, Đề xuất phòng hộ: **{contracts} HĐ VN30F1M**).\n\n"
        "Bạn có thể hỏi mình bất cứ điều gì về trang web này, ví dụ:\n"
        "- *\"Cách dùng web này như thế nào?\"*\n"
        "- *\"Tại sao lại báo Cấm mua & Phòng hộ?\"*\n"
        "- *\"Ý nghĩa của 3 đồng hồ đo là gì?\"*\n"
        "- *\"Dùng web này có mất tiền thật không?\"*"
    )

def render_jueshen_guide_chat(ctx: dict) -> None:
    """Hiển thị khung Trợ Lý AI Hướng Dẫn chuyên biệt ngay trên giao diện web."""
    st.markdown("### 💬 Trợ Lý Hướng Dẫn Sử Dụng JUESHEN_ZERO (Hỏi Đáp Trực Tiếp)")

    if "jueshen_chat_history" not in st.session_state:
        st.session_state["jueshen_chat_history"] = [
            {
                "role": "assistant",
                "content": "Xin chào! Mình là **Trợ lý hướng dẫn riêng của JUESHEN_ZERO**. Bạn mới vào trang và chưa biết bấm vào đâu? Hãy chọn nhanh một câu hỏi bên dưới hoặc gõ câu hỏi của bạn nhé!",
            }
        ]

    # 4 nút hỏi nhanh 1 chạm để người dùng mới không cần gõ phím
    q1, q2, q3, q4 = st.columns(4)
    quick_prompt = None
    if q1.button("🧭 Cách dùng web từ A-Z", use_container_width=True, key="chat_q1"):
        quick_prompt = "Cách dùng web này từ A-Z như thế nào?"
    if q2.button("🔴 Tại sao báo Cấm mua?", use_container_width=True, key="chat_q2"):
        quick_prompt = "Tại sao đang báo Cấm mua & Phòng hộ?"
    if q3.button("⏱️ Ý nghĩa 3 đồng hồ đo", use_container_width=True, key="chat_q3"):
        quick_prompt = "Ý nghĩa 3 đồng hồ đo trên màn hình là gì?"
    if q4.button("💰 Có mất tiền thật không?", use_container_width=True, key="chat_q4"):
        quick_prompt = "Dùng web này có mất tiền thật không?"

    # Ô nhập câu hỏi tự do dành riêng cho trang web
    with st.form("jueshen_guide_form", clear_on_submit=True):
        in_col, btn_col = st.columns([4.5, 1.0])
        typed_q = in_col.text_input(
            "Hỏi trợ lý cách dùng web...",
            placeholder="Ví dụ: Bấm nút nào để thử sập sàn? Số hợp đồng VN30F1M tính sao?...",
            label_visibility="collapsed",
        )
        submitted = btn_col.form_submit_button("Gửi hỏi ➤", type="primary", use_container_width=True)

    active_q = quick_prompt or (typed_q.strip() if submitted and typed_q.strip() else None)
    if active_q:
        st.session_state["jueshen_chat_history"].append({"role": "user", "content": active_q})
        reply = _generate_jueshen_reply(active_q, ctx)
        st.session_state["jueshen_chat_history"].append({"role": "assistant", "content": reply})
        st.session_state["jueshen_chat_history"] = st.session_state["jueshen_chat_history"][-8:]

    # Hiển thị hội thoại gọn gàng trong khung bo viền
    chat_box = st.container(border=True)
    with chat_box:
        for msg in st.session_state["jueshen_chat_history"]:
            with st.chat_message(msg["role"], avatar="🛡️" if msg["role"] == "assistant" else "👤"):
                st.markdown(msg["content"])
