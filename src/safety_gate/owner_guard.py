from __future__ import annotations

import hashlib
import os
import streamlit as st

# Mã băm SHA-256 của mật khẩu mặc định ("jueshen2026") nếu chưa đặt biến môi trường JUESHEN_ADMIN_PIN
DEFAULT_PIN_HASH = "634311a60a1b4ce619299b06a4c45d11247098f5d281bb18e13f78b8d58c543c"

def is_owner_unlocked() -> bool:
    """Kiểm tra xem phiên truy cập hiện tại có phải Chủ sở hữu (Admin) đã mở khóa hay không."""
    if st.session_state.get("cz_is_owner", False):
        return True
    env_pin = os.environ.get("JUESHEN_ADMIN_PIN", "").strip()
    entered = st.session_state.get("cz_owner_pin_input", "").strip()
    if not entered:
        return False
    if env_pin:
        ok = (entered == env_pin)
    else:
        ok = (hashlib.sha256(entered.encode("utf-8")).hexdigest() == DEFAULT_PIN_HASH)
    if ok:
        st.session_state["cz_is_owner"] = True
    return ok

def render_owner_lock_sidebar() -> bool:
    """Hiển thị hộp mở khóa Chủ sở hữu ở thanh bên trái (Sidebar)."""
    with st.sidebar:
        st.markdown("---")
        st.markdown("### 🔐 Phân Quyền Hệ Thống")
        if is_owner_unlocked():
            st.success("👑 **CHỦ SỞ HỮU (ADMIN):** Đã mở khóa quyền chỉnh sửa & nạp tri thức.")
            if st.button("🔒 Khóa lại (Về chế độ Khách xem)", use_container_width=True):
                st.session_state["cz_is_owner"] = False
                st.session_state["cz_owner_pin_input"] = ""
                st.rerun()
            return True
        else:
            st.info("👁️ **CHẾ ĐỘ KHÁCH (CHỈ XEM & DÙNG):** Người dùng chỉ được xem và chạy mô phỏng an toàn, không thể sửa hệ thống.")
            pin = st.text_input("Mật khẩu Chủ sở hữu (Admin PIN)", type="password", key="cz_owner_pin_input", placeholder="Nhập PIN để mở quyền sửa...")
            if pin and not is_owner_unlocked():
                st.error("Sai mật khẩu Chủ sở hữu.")
            elif is_owner_unlocked():
                st.rerun()
            return False
