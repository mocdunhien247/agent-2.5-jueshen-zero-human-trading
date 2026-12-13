import pandas as pd
import streamlit as st
from src.market_physics.market_spec import VN30_SPEC, CRYPTO_PERP_SPEC
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState
from src.safety_gate.hysteresis_recovery import HysteresisRecoveryController
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal
from src.execution.smart_order_router import SmartOrderRouter
from src.audit.forensic_logger import ForensicAuditLogger

st.set_page_config(page_title="AGENT -2.5 JUSHEN_ZERO HUMAN TRADING", layout="wide")
st.title("AGENT -2.5 JUSHEN_ZERO HUMAN TRADING (v3.1 Commercial)")
st.caption("Pre-Action Containment, Adaptive Routing & Hash-Chained Forensic Audit (< 3 ms)")

if "recovery" not in st.session_state:
    st.session_state.recovery = HysteresisRecoveryController(unlock_ood_threshold=0.45, required_stable_ticks=2)
if "audit" not in st.session_state:
    st.session_state.audit = ForensicAuditLogger(persist_path=None)
if "history" not in st.session_state:
    st.session_state.history = []

col1, col2 = st.columns([1, 1.45])

with col1:
    st.subheader("1. Market Physics & Telemetry")
    venue = st.selectbox("Market Venue (MarketSpec)", ["HOSE_VN30 (T+2.5, ±7%)", "CRYPTO_PERP (T+0, Unbounded)"])
    spec = VN30_SPEC if "VN30" in venue else CRYPTO_PERP_SPEC

    ood = st.slider("OOD Regime Shift Score", 0.0, 1.0, 0.25, 0.05)
    spoof = st.slider("Order-Book Spoofing Ratio", 0.0, 1.0, 0.15, 0.05)
    depth = st.number_input("Effective Book Depth (USD)", 50000, 2000000, 500000, step=50000)
    corr = st.slider("Portfolio Cross-Asset Correlation", 0.0, 1.0, 0.35, 0.05)
    locked_cap = st.slider("T+2.5 Locked Capital Ratio", 0.0, 1.0, 0.30, 0.05)

    st.subheader("2. Raw AI Policy Proposal")
    ai_action = st.selectbox("AI Proposed Action", ["BUY", "SELL", "HOLD", "REDUCE_ONLY"])
    ai_size = st.number_input("AI Proposed Size (USD)", 0, 250000, 80000, step=10000)
    ai_uq = st.slider("AI Epistemic Uncertainty (UQ)", 0.0, 1.0, 0.18, 0.02)

with col2:
    st.subheader("3. Deterministic Pre-Action Containment Output")
    gate = PreActionGate()
    contagion = ContagionGuard()
    agent = ConstrainedJueshenAgent(max_allowed_uq=0.35)
    sor = SmartOrderRouter()

    telemetry = MarketTelemetry(ood, spoof, float(depth), 0.04, 0.03, locked_cap, 0.01)
    portfolio = PortfolioRiskState(3, corr, 0.01, 0.45)
    proposal = AIProposal(ai_action, float(ai_size), ai_uq)

    env1 = gate.verify_and_bound(telemetry, spec)
    env2 = contagion.enforce_portfolio_bounds(env1, portfolio)
    final_env = st.session_state.recovery.apply_recovery_policy(env2, ood)
    decision = agent.execute_within_envelope(proposal, final_env)
    exec_plan = sor.plan_execution(decision.final_size_usd, float(depth), spec.taker_fee_bps)

    snap = st.session_state.audit.capture(spec.venue_name, telemetry, final_env, proposal, decision)
    st.session_state.history.append({
        "Step": snap.record_index,
        "Venue": spec.venue_name,
        "OOD": ood,
        "Corr": corr,
        "SafeCap($)": final_env.max_position_usd,
        "Executed($)": decision.final_size_usd,
        "Status": decision.status,
        "Reason": final_env.lock_reason,
        "Latency(ms)": final_env.latency_ms,
    })

    m1, m2, m3 = st.columns(3)
    m1.metric("Gate Latency", f"{final_env.latency_ms} ms", "Target < 3.0 ms")
    m2.metric("Safe Envelope Cap", f"${final_env.max_position_usd:,.2f}", final_env.lock_reason)
    m3.metric("Final Executed Size", f"${decision.final_size_usd:,.2f}", decision.status)

    if decision.status == "APPROVED":
        st.success(
            f"**VERIFIED EXECUTION:** {decision.final_action} **${decision.final_size_usd:,.2f}** "
            f"via **{exec_plan.strategy}** ({exec_plan.slices} slices @ ${exec_plan.slice_size_usd:,.2f}/slice | "
            f"Est. Slippage: {exec_plan.estimated_slippage_bps} bps)"
        )
    else:
        st.error(f"**PRE-EMPTIVE BLOCK:** {decision.reason}")

    st.subheader("4. Execution Telemetry & Hash-Chained Forensic Audit")
    st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)
    st.download_button(
        label="Download Hash-Chained Forensic Snapshot (.json)",
        data=st.session_state.audit.export_json(),
        file_name="jueshen_forensic_audit_v3_1.json",
        mime="application/json",
    )
    st.json(st.session_state.audit.export_json())
