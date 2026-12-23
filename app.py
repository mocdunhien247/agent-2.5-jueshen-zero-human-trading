from __future__ import annotations

import streamlit as st
from src.ui.cyber_layout import render_cyber_showcase

st.set_page_config(
    page_title="JUESHEN_ZERO · Trợ Lý AI Tự Dò Sóng & Bảo Vệ Tài Khoản",
    page_icon="🛡️",
    layout="wide",
)

st.markdown(
    """<script>document.documentElement.setAttribute("translate", "no");document.body.classList.add("notranslate");</script>""",
    unsafe_allow_html=True,
)

render_cyber_showcase(
    latency_us=6.48,
    audit_blocks=942,
    spot_value_vnd=1_000_000_000.0,
)
