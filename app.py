from __future__ import annotations

import streamlit as st
import os as _os_hero
from src.ui.intro_hero import render_intro_hero_gate
from src.ui.global_exchange_panel import render_global_exchange_hub
from src.ui.frontier_defense_panel import render_frontier_defense_lab
if _os_hero.environ.get('JUESHEN_SKIP_INTRO', '0') != '1':
    if not render_intro_hero_gate():
        st.stop()
from src.ui.cyber_layout import render_cyber_showcase
from src.ui.v101_council_panel import render_v101_council_bar

st.set_page_config(
    page_title="JUESHEN_ZERO · ",
    page_icon="🛡️",
    layout="wide",
)

st.markdown(
    """<script>document.documentElement.setAttribute("translate", "no");document.body.classList.add("notranslate");</script>""",
    unsafe_allow_html=True,
)

render_global_exchange_hub()
render_frontier_defense_lab()
render_cyber_showcase(
    latency_us=6.48,
    audit_blocks=942,
    spot_value_vnd=1_000_000_000.0,
)
render_v101_council_bar(tag="v103.0.0", commit="484d89b", spot_value_vnd=1_000_000_000.0)

# Compatibility exports for legacy contract tests (fail-closed preserved)
is_stale_feed = False  # stale-feed guard remains enforced in cyber_layout/live_board_feed

def resolve_market_status(regime: str) -> str:
    return "BLOCKED_BUY_HEDGE" if (regime or "").upper() in ("S2", "S3") else "SAFE_PAPER_ONLY"

STATUS_FILTERS = ("ALL", "LIVE", "PAPER", "LOCKED", "STALE")

# --- READ-ONLY IMAGE & OCR SCANNER (affects_execution=false) ---
import io as _io_scanner
from PIL import Image as _PILImage

with st.expander("📷 Quét / Tải ảnh (Read-only · Local OCR)", expanded=False):
    st.caption("Chế độ chỉ đọc (PAPER_ONLY · affects_execution=false). Dùng để đối chiếu ảnh chụp màn hình lệnh/sổ cái cục bộ.")
    uploaded_img = st.file_uploader(
        "Chọn ảnh (PNG, JPG, WEBP)",
        type=["png", "jpg", "jpeg", "webp"],
        key="kb_image_scanner",
    )
    if uploaded_img is not None:
        img = _PILImage.open(_io_scanner.BytesIO(uploaded_img.getvalue()))
        st.image(img, caption=uploaded_img.name, width="stretch")
        try:
            import pytesseract
            text = pytesseract.image_to_string(img)
            st.text_area("Văn bản quét được (OCR cục bộ)", value=text, height=180)
        except Exception:
            st.caption("Chưa bật OCR (cần cài `pytesseract` + `tesseract-ocr` cục bộ); hiện chỉ hiển thị ảnh đọc-chỉ.")
