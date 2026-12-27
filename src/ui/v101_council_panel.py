from __future__ import annotations

import json
from typing import Any

import streamlit as st

from src.audit.council_verifier import (
    build_demo_snapshot,
    build_regime_diff,
    verify_local_audit_chain,
)


def render_v101_council_bar(
    *,
    tag: str = "v100.0.0-council",
    commit: str = "5d2dc6b",
    regime: str = "S0",
    spot_value_vnd: float = 1_000_000_000.0,
    uncertainty_uq: float = 0.18,
    audit_entries: list[dict[str, Any]] | None = None,
) -> None:
    b1, b2, b3, b4 = st.columns(4)
    b1.caption("MODE: **PAPER_ONLY**")
    b2.caption("LIVE_EXECUTION: **FALSE**")
    b3.caption(f"TAG: **{tag}**")
    b4.caption(f"COMMIT: **{commit}**")

    uq_clamped = max(0.0, min(1.0, float(uncertainty_uq)))
    st.progress(uq_clamped, text=f"OOD / UQ Score: {uq_clamped:.2f} (Ngưỡng khóa: 0.35)")
    if uq_clamped > 0.35:
        st.warning("Regime Drift > 0.35: Khóa tăng quy mô lệnh (fail-closed).")

    feed_age_ms = st.slider("Giả lập độ trễ feed (ms) – Stale-Feed Drill", 0, 5000, 250, 50)
    if feed_age_ms > 2000:
        st.error("STALE FEED (>2000ms): Nút lệnh bị khóa cứng theo fail-closed.")

    diff_rows = build_regime_diff(spot_value_vnd)
    st.dataframe(diff_rows, use_container_width=True, hide_index=True)

    chain = verify_local_audit_chain(audit_entries or [])
    st.caption(f"Audit Chain: **{chain.status}** ({chain.checked_entries} bản ghi) — {chain.reason}")

    snap = build_demo_snapshot(
        tag=tag,
        commit=commit,
        regime=regime,
        uncertainty_uq=uq_clamped,
        feed_age_ms=feed_age_ms,
        regime_rows=diff_rows,
        chain_result=chain,
    )
    st.download_button(
        "Tải Snapshot Demo (JSON)",
        data=json.dumps(snap, indent=2, ensure_ascii=False),
        file_name=f"jueshen_{tag}_{regime.lower()}.json",
        mime="application/json",
    )
