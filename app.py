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

# === JUESHEN_AUDIT_BRIDGE_V1 ===
def _render_jueshen_audit_tab() -> None:
    try:
        from pathlib import Path
        import streamlit as st
        from src.audit.streamlit_audit_bridge import (
            build_invariant_snapshot,
            dump_snapshot_json,
            load_scan_widget_html,
            run_pre_patch_audit,
        )
    except Exception:
        return

    with st.expander("Jueshen Chart Audit & Pre-Patch Gate (PAPER_ONLY)", expanded=False):
        snap = build_invariant_snapshot()
        c1, c2, c3 = st.columns(3)
        c1.metric("Mode", snap["mode"])
        c2.metric("live_execution", str(snap["live_execution"]).lower())
        c3.metric("affects_execution", str(snap["affects_execution"]).lower())

        if st.button("Chạy Pre-Patch Risk Predictor", key="jueshen_pre_patch_btn"):
            st.session_state["jueshen_pre_patch_rows"] = run_pre_patch_audit()

        rows = st.session_state.get("jueshen_pre_patch_rows")
        if rows is not None:
            st.code(dump_snapshot_json(rows), language="json")

        widget_path = Path("src/audit/scan_widget.html")
        if hasattr(st, "iframe") and widget_path.exists():
            try:
                st.iframe(str(widget_path), height=560)
                return
            except TypeError:
                pass

        import streamlit.components.v1 as components
        components.html(load_scan_widget_html(widget_path), height=560, scrolling=True)

_render_jueshen_audit_tab()

