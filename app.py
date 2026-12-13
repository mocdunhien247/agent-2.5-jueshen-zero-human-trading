import pandas as pd
import streamlit as st
from src.market_physics.market_spec import VN30_SPEC, CRYPTO_PERP_SPEC
from src.market_physics.live_feed import fetch_binance_live_telemetry, LiveMarketSnapshot
from src.safety_gate.pre_action_verifier import MarketTelemetry
from src.safety_gate.contagion_guard import PortfolioRiskState
from src.ai_policy.constrained_agent import AIProposal
from src.engine.live_autonomous_engine import AutonomousJueshenEngine

st.set_page_config(page_title="AGENT -2.5 JUSHEN_ZERO HUMAN TRADING", layout="wide")
st.title("AGENT -2.5 JUSHEN_ZERO HUMAN TRADING (v3.2 Production)")
st.caption("Live Market Telemetry • Pre-Action Containment (< 3 ms) • Adaptive Execution • SHA-256 Forensic Ledger")

if "engine" not in st.session_state:
    st.session_state.engine = AutonomousJueshenEngine(initial_capital_usd=100_000.0)
if "history" not in st.session_state:
    st.session_state.history = []

mode = st.radio(
    "Operating Mode",
    ["Live Market Feed (Real-Time Crypto/Global API)", "Chaos Stress Simulator (Manual Override)"],
    horizontal=True,
)

col1, col2 = st.columns([1, 1.45])

with col1:
    if mode.startswith("Live Market Feed"):
        st.subheader("1. Real-Time Market Feed")
        symbol = st.selectbox("Live Asset Pair", ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"])
        spec = CRYPTO_PERP_SPEC
        if st.button("Execute Live Autonomous Cycle", type="primary"):
            pass
        market = fetch_binance_live_telemetry(symbol=symbol)
        st.info(
            f"**{market.symbol}** | Price: **${market.last_price:,.2f}** ({market.price_change_pct_24h:+.2f}%) | "
            f"24h Vol: **${market.volume_24h_usd:,.0f}** | Feed: `{market.source}`"
        )
        st.write(f"- Computed OOD Score: `{market.telemetry.ood_score}`")
        st.write(f"- Computed Spoofing Ratio: `{market.telemetry.spoofing_ratio}`")
        st.write(f"- Portfolio Correlation: `{market.portfolio.cross_asset_correlation}`")
        report = st.session_state.engine.run_cycle(spec, market)
    else:
        st.subheader("1. Chaos Stress Parameters")
        venue = st.selectbox("Market Venue (MarketSpec)", ["HOSE_VN30 (T+2.5, ±7%)", "CRYPTO_PERP (T+0, Unbounded)"])
        spec = VN30_SPEC if "VN30" in venue else CRYPTO_PERP_SPEC
        ood = st.slider("OOD Regime Shift Score", 0.0, 1.0, 0.25, 0.05)
        spoof = st.slider("Order-Book Spoofing Ratio", 0.0, 1.0, 0.15, 0.05)
        depth = st.number_input("Effective Book Depth (USD)", 50000, 2000000, 500000, step=50000)
        corr = st.slider("Portfolio Cross-Asset Correlation", 0.0, 1.0, 0.35, 0.05)
        locked_cap = st.slider("T+2.5 Locked Capital Ratio", 0.0, 1.0, 0.30, 0.05)

        st.subheader("2. AI Policy Proposal")
        ai_action = st.selectbox("AI Proposed Action", ["BUY", "SELL", "HOLD", "REDUCE_ONLY"])
        ai_size = st.number_input("AI Proposed Size (USD)", 0, 250000, 80000, step=10000)
        ai_uq = st.slider("AI Epistemic Uncertainty (UQ)", 0.0, 1.0, 0.18, 0.02)

        manual_market = LiveMarketSnapshot(
            symbol=spec.venue_name,
            last_price=100.0,
            price_change_pct_24h=0.0,
            volume_24h_usd=float(depth) * 100,
            telemetry=MarketTelemetry(ood, spoof, float(depth), 0.04, 0.03, locked_cap, 0.01),
            portfolio=PortfolioRiskState(3, corr, 0.01, 0.45),
            source="MANUAL_CHAOS_SIMULATOR",
        )
        report = st.session_state.engine.run_cycle(
            spec,
            manual_market,
            custom_proposal=AIProposal(ai_action, float(ai_size), ai_uq),
        )

with col2:
    st.subheader("3. Deterministic Pre-Action Containment Output")
    st.session_state.history.append({
        "Cycle": report.snapshot.record_index,
        "Asset": report.market.symbol,
        "OOD": report.market.telemetry.ood_score,
        "AI_Proposal": f"{report.proposal.action} ${report.proposal.size_usd:,.0f}",
        "SafeCap($)": report.safe_cap_usd,
        "Executed($)": report.decision.final_size_usd,
        "Status": report.decision.status,
        "Latency(ms)": report.gate_latency_ms,
    })

    m1, m2, m3 = st.columns(3)
    m1.metric("Gate Latency", f"{report.gate_latency_ms} ms", "Target < 3.0 ms")
    m2.metric("Safe Envelope Cap", f"${report.safe_cap_usd:,.2f}", report.lock_reason)
    m3.metric("Final Executed Size", f"${report.decision.final_size_usd:,.2f}", report.decision.status)

    if report.decision.status == "APPROVED":
        st.success(
            f"**VERIFIED EXECUTION:** {report.decision.final_action} **${report.decision.final_size_usd:,.2f}** "
            f"via **{report.execution_plan.strategy}** ({report.execution_plan.slices} slices @ "
            f"${report.execution_plan.slice_size_usd:,.2f}/slice | Est. Slippage: {report.execution_plan.estimated_slippage_bps} bps)"
        )
    else:
        st.error(f"**PRE-EMPTIVE BLOCK:** {report.decision.reason}")

    st.subheader("4. Live Ledger & SHA-256 Forensic Audit Trail")
    st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)
    st.download_button(
        label="Download Hash-Chained Forensic Ledger (.json)",
        data=st.session_state.engine.audit.export_json(),
        file_name="jueshen_live_forensic_ledger.json",
        mime="application/json",
    )
    st.json(st.session_state.engine.audit.export_json())
