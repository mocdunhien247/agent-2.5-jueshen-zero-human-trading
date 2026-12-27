from __future__ import annotations

import json
from typing import Any

import streamlit as st

from src.audit.council_verifier import (
    build_demo_snapshot,
    build_regime_diff,
    verify_local_audit_chain,
)
from src.audit.xai_attributor import compute_risk_feature_attribution
from src.market_physics.hurst_regime import RollingHurstEstimator
from src.market_physics.lob_integrity import evaluate_lob_toxicity
from src.risk.basis_cointegration import BasisCointegrationMonitor
from src.risk.hmm_regime_detector import OnlineTwoStateHMM
from src.risk.inv_vol_and_halflife import compute_inv_vol_and_half_life
from src.risk.kalman_microprice import KalmanMicroPriceFilter
from src.risk.recovery_stoploss import compute_drawdown_recovery_budget

def render_v101_council_bar(
    *,
    tag: str = "v104.0.0",
    commit: str = "local-v104",
    regime: str = "S0",
    spot_value_vnd: float = 1_000_000_000.0,
    uncertainty_uq: float = 0.18,
    audit_entries: list[dict[str, Any]] | None = None,
) -> None:
    st.markdown("### 🛡️ Zero-Trust Council & Quantitative Alpha-Shield Console (v104.0.0)")
    b1, b2, b3, b4 = st.columns(4)
    b1.caption("MODE: **PAPER_ONLY**")
    b2.caption("LIVE_EXECUTION: **FALSE**")
    b3.caption(f"TAG: **{tag}**")
    b4.caption(f"COMMIT: **{commit}**")

    uq_clamped = max(0.0, min(1.0, float(uncertainty_uq)))
    st.progress(uq_clamped, text=f"OOD / Bayesian UQ Score: {uq_clamped:.2f} (Ngưỡng khóa: 0.35)")
    if uq_clamped > 0.35:
        st.warning("Regime Drift > 0.35: Khóa tăng quy mô lệnh (fail-closed).")

    c_left, c_right = st.columns(2)
    with c_left:
        feed_age_ms = st.slider("Giả lập độ trễ feed (ms) – Stale-Feed Drill", 0, 5000, 250, 50)
        if feed_age_ms > 2000:
            st.error("STALE FEED (>2000ms): Nút lệnh bị khóa cứng theo fail-closed.")

        lob = evaluate_lob_toxicity(buy_volume=620.0, sell_volume=380.0, canceled_volume=180.0, executed_volume=300.0)
        kf = KalmanMicroPriceFilter(process_variance=1e-4, measurement_variance=1e-2)
        for px in (1485.2, 1484.8, 1485.5, 1485.0):
            smooth_px = kf.update(px)
        coint = BasisCointegrationMonitor(alpha=0.1, z_threshold=3.0, min_samples=3)
        for pt in (1485.0, 1485.1, 1484.9, 1485.0):
            c_stat = coint.update(148_500.0, pt)

        m1, m2, m3 = st.columns(3)
        m1.metric("LOB VPIN Score", f"{lob.vpin_score:.2f}", lob.reason)
        m2.metric("Kalman Micro-Price", f"{smooth_px:.2f}", "Denoised O(1)")
        m3.metric("Basis Coint Z-Score", f"{c_stat.z_score:.2f}", c_stat.reason)

        hmm = OnlineTwoStateHMM()
        p_stress = hmm.update(0.002)
        hurst = RollingHurstEstimator(window=16)
        for i in range(16):
            h_val = hurst.update(100.0 + (0.5 if i % 2 == 0 else -0.5))
        rec_budget = compute_drawdown_recovery_budget(0.015, 0.008)
        iv_hl = compute_inv_vol_and_half_life(futures_vol_pct=0.012, ar1_phi=0.82)

        q1, q2, q3 = st.columns(3)
        q1.metric("HMM Stress Prob", f"{p_stress:.2%}", "2-State Bayes")
        q2.metric("Rolling Hurst (H)", f"{h_val:.2f}", f"Throttle: {rec_budget.capital_throttle_scale:.0%}")
        q3.metric("OU Basis Half-Life", f"{iv_hl.ou_half_life_bars:.1f} bars", f"InvVol Wt: {iv_hl.inv_vol_hedge_weight:.2f}x")

    with c_right:
        xai = compute_risk_feature_attribution(
            ood_score=uq_clamped,
            spoofing_ratio=0.15,
            locked_capital_ratio=0.35,
            drawdown_pct=0.015,
            posterior_uq=uq_clamped * 0.8,
        )
        st.caption("Phân rã tỷ trọng rủi ro XAI (Shapley Attribution %)")
        st.bar_chart(xai, height=220)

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
    snap["quant_telemetry_v104"] = {
        "vpin_score": lob.vpin_score,
        "kalman_micro_price": round(smooth_px, 4),
        "basis_z_score": c_stat.z_score,
        "hmm_stress_prob": p_stress,
        "rolling_hurst": h_val,
        "ou_half_life_bars": iv_hl.ou_half_life_bars,
        "inv_vol_hedge_weight": iv_hl.inv_vol_hedge_weight,
        "xai_attribution_pct": xai,
    }
    st.download_button(
        "Tải Snapshot Demo (JSON)",
        data=json.dumps(snap, indent=2, ensure_ascii=False),
        file_name=f"jueshen_{tag}_{regime.lower()}.json",
        mime="application/json",
    )
