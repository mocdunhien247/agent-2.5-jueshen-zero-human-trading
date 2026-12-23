from __future__ import annotations

import hashlib
import os
import streamlit as st

# Mã băm SHA-256 của mật khẩu Chủ sở hữu ("Ungyi.00")
DEFAULT_PIN_HASH = hashlib.sha256("Ungyi.00".encode("utf-8")).hexdigest()

def _check_secret_match(candidate: str) -> bool:
    if not candidate:
        return False
    env_pin = os.environ.get("JUESHEN_ADMIN_PIN", "").strip()
    if env_pin:
        return candidate == env_pin
    return hashlib.sha256(candidate.encode("utf-8")).hexdigest() == DEFAULT_PIN_HASH

def is_owner_unlocked() -> bool:
    """Kiểm tra quyền Chủ sở hữu qua session hoặc tham số URL bí mật (?admin=...)."""
    if st.session_state.get("cz_is_owner", False):
        return True
    url_admin = str(st.query_params.get("admin", "")).strip()
    if _check_secret_match(url_admin):
        st.session_state["cz_is_owner"] = True
        return True
    return False

def render_owner_lock_sidebar() -> bool:
    """Ẩn hoàn toàn khung nhập PIN khỏi sidebar để giao diện sạch tuyệt đối cho khách."""
    unlocked = is_owner_unlocked()
    if unlocked:
        with st.sidebar:
            st.success("👑 Đã mở khóa quyền Chủ sở hữu")
            if st.button("🔒 Khóa lại (Chế độ Khách)", use_container_width=True):
                st.session_state["cz_is_owner"] = False
                st.query_params.clear()
                st.rerun()
    return unlocked
