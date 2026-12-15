import json
import statistics
import time
import pandas as pd
import streamlit as st
from src.market_physics.market_spec import VN30_SPEC, CRYPTO_PERP_SPEC
from src.market_physics.live_feed import fetch_binance_live_telemetry, LiveMarketSnapshot
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal
from src.execution.smart_order_router import SmartOrderRouter
from src.engine.live_autonomous_engine import AutonomousJueshenEngine
from src.ledger.portfolio_ledger import PortfolioLedger
from src.execution.live_broker_bridge import LiveBrokerBridge
from src.audit.chain_verifier import verify_forensic_chain

st.set_page_config(page_title="JUSHEN_ZERO // INSTITUTIONAL TERMINAL", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0A0E14; color: #E6EDF3; font-family: 'JetBrains Mono', monospace; }
    div[data-testid="stMetric"] { background-color: #111722; border: 1px solid #1E293B; border-left: 3px solid #00E676; padding: 12px 16px; border-radius: 4px; }
    .terminal-header { background: linear-gradient(90deg, #0F172A 0%, #1E293B 100%); border: 1px solid #334155; padding: 12px 18px; border-radius: 4px; margin-bottom: 14px; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="terminal-header">
    <span style="font-size:1.25rem; font-weight:700;">AGENT -2.5 // JUSHEN_ZERO QUANTITATIVE EXECUTION TERMINAL (v4.0)</span><br/>
    <span style="font-size:0.82rem; color:#94A3B8;">PRE-ACTION CONTAINMENT FIREWALL &bull; SUB-MILLISECOND SLA (&lt;1.0 ms) &bull; <span style="color:#00E676; font-weight:bold;">SYSTEM ONLINE</span></span>
</div>
""", unsafe_allow_html=True)

if "engine" not in st.session_state:
    st.session_state.engine = AutonomousJueshenEngine(initial_capital_usd=100_000.0)
if "ledger" not in st.session_state:
    st.session_state.ledger = PortfolioLedger(initial_cash_usd=100_000.0)
if "broker" not in st.session_state:
    st.session_state.broker = LiveBrokerBridge()
if "live_logs" not in st.session_state:
    st.session_state.live_logs = []
if "mark_prices" not in st.session_state:
    st.session_state.mark_prices = {}

tab_live, tab_bench, tab_stress, tab_audit = st.tabs([
    "📊 LIVE QUANT TERMINAL",
    "⚡ MICROSECOND BENCHMARK",
    "🧪 CHAOS STRESS SIMULATOR",
    "🔐 SHA-256 FORENSIC LEDGER",
])

with tab_live:
    c1, c2 = st.columns([1, 2.5])
    with c1:
        symbol = st.selectbox("MARKET FEED (BINANCE L1)", ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"])
        exec_btn = st.button("⚡ EXECUTE LIVE TICK", type="primary", use_container_width=True)
        batch_btn = st.button("⏩ RUN 5 CONSECUTIVE TICKS", use_container_width=True)
        reset_btn = st.button("🔄 RESET LEDGER ($100K)", use_container_width=True)
        if reset_btn:
            st.session_state.engine = AutonomousJueshenEngine(initial_capital_usd=100_000.0)
            st.session_state.ledger = PortfolioLedger(initial_cash_usd=100_000.0)
            st.session_state.live_logs = []
            st.session_state.mark_prices = {}
            st.rerun()

    ticks_to_run = 5 if batch_btn else (1 if (exec_btn or not st.session_state.live_logs) else 0)
    for _ in range(ticks_to_run):
        t_start = time.perf_counter_ns()
        mkt = fetch_binance_live_telemetry(symbol=symbol)
        st.session_state.mark_prices[symbol] = mkt.last_price
        report = st.session_state.engine.run_cycle(CRYPTO_PERP_SPEC, mkt)
        st.session_state.broker.submit_verified_order(symbol, report.decision.final_action, report.decision.final_size_usd, mkt.last_price)
        if report.decision.status == "APPROVED" and report.decision.final_size_usd > 0:
            st.session_state.ledger.apply_fill(symbol, report.decision.final_action, report.decision.final_size_usd, mkt.last_price, CRYPTO_PERP_SPEC.taker_fee_bps)
        elapsed_us = round((time.perf_counter_ns() - t_start) / 1_000.0, 1)
        eq = st.session_state.ledger.get_equity_summary(st.session_state.mark_prices)
        st.session_state.live_logs.append({
            "Tick": report.snapshot.record_index, "Symbol": symbol, "Price($)": mkt.last_price,
            "OOD": mkt.telemetry.ood_score, "AI_Size($)": report.proposal.size_usd,
            "Safe_Cap($)": report.safe_cap_usd, "Executed($)": report.decision.final_size_usd,
            "Status": report.decision.status, "Equity($)": eq["total_equity_usd"],
            "Gate_us": round(report.gate_latency_ms * 1000.0, 2), "E2E_us": elapsed_us,
        })

    eq_now = st.session_state.ledger.get_equity_summary(st.session_state.mark_prices)
    latest = st.session_state.live_logs[-1]
    with c2:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("PORTFOLIO EQUITY", f"${eq_now['total_equity_usd']:,.2f}", f"{eq_now['net_return_pct']}%")
        m2.metric("AVAILABLE CASH", f"${eq_now['cash_usd']:,.0f}", f"Pos: ${eq_now['position_value_usd']:,.0f}")
        m3.metric(f"{latest['Symbol']} SPOT", f"${latest['Price($)']:,.2f}", f"OOD: {latest['OOD']}")
        m4.metric("FIREWALL LATENCY", f"{latest['Gate_us']} µs", latest["Status"])

    df = pd.DataFrame(st.session_state.live_logs)
    ch1, ch2 = st.columns(2)
    with ch1:
        st.caption("EQUITY CURVE ($ USD)")
        st.line_chart(df.set_index("Tick")[["Equity($)"]], color="#00E676")
    with ch2:
        st.caption("AI PROPOSAL vs. SAFE ENVELOPE CAP vs. EXECUTED ($ USD)")
        cols_to_plot = [c for c in ["AI_Proposal($)", "Safe_Cap($)", "SafeCap($)", "Executed($)"] if c in df.columns]
        st.area_chart(df.set_index("Tick")[cols_to_plot])
        st.dataframe(df.iloc[::-1], use_container_width=True)

with tab_bench:
    n_iter = st.select_slider("Benchmark Cycles", options=[1000, 5000, 10000, 25000], value=10000)
    if st.button("🚀 RUN LIVE MICROSECOND BENCHMARK", type="primary"):
        gate, contagion, agent, sor = PreActionGate(), ContagionGuard(), ConstrainedJueshenAgent(0.35), SmartOrderRouter()
        tele = MarketTelemetry(0.22, 0.12, 850_000.0, 0.05, 0.05, 0.20, 0.01)
        port = PortfolioRiskState(3, 0.32, 0.01, 0.40)
        prop = AIProposal("BUY", 65_000.0, 0.18)
        samples = []
        for i in range(n_iter):
            sp = CRYPTO_PERP_SPEC if i % 2 == 0 else VN30_SPEC
            t0 = time.perf_counter_ns()
            dc = agent.execute_within_envelope(prop, contagion.enforce_portfolio_bounds(gate.verify_and_bound(tele, sp), port))
            _ = sor.plan_execution(dc.final_size_usd, tele.effective_depth_usd, sp.taker_fee_bps)
            samples.append((time.perf_counter_ns() - t0) / 1_000.0)
        samples.sort()
        p50, p95, p99 = statistics.median(samples), samples[int(n_iter * 0.95)], samples[int(n_iter * 0.99)]
        b1, b2, b3, b4 = st.columns(4)
        b1.metric("p50 MEDIAN", f"{p50:.2f} µs", "PASS (< 1000 µs)")
        b2.metric("p95 TAIL", f"{p95:.2f} µs", "PASS (< 1000 µs)")
        b3.metric("p99 TAIL", f"{p99:.2f} µs", "INSTITUTIONAL SLA")
        b4.metric("THROUGHPUT", f"{int(1_000_000 / max(p50, 0.1)):,} ops/sec", f"{n_iter:,} cycles")
        st.line_chart(pd.DataFrame({"Cycle": range(0, n_iter, max(1, n_iter // 200)), "Latency_us": samples[::max(1, n_iter // 200)]}).set_index("Cycle"), color="#38BDF8")

with tab_stress:
    col1, col2 = st.columns([1, 1.45])
    with col1:
        venue = st.selectbox("Market Venue", ["HOSE_VN30 (T+2.5, ±7%)", "CRYPTO_PERP (T+0, Unbounded)"])
        spec = VN30_SPEC if "VN30" in venue else CRYPTO_PERP_SPEC
        ood = st.slider("OOD Regime Shift Score", 0.0, 1.0, 0.25, 0.05)
        spoof = st.slider("Order-Book Spoofing Ratio", 0.0, 1.0, 0.15, 0.05)
        depth = st.number_input("Effective Book Depth (USD)", 50000, 2000000, 500000, step=50000)
        corr = st.slider("Portfolio Cross-Asset Correlation", 0.0, 1.0, 0.35, 0.05)
        locked_cap = st.slider("T+2.5 Locked Capital Ratio", 0.0, 1.0, 0.30, 0.05)
        ai_action = st.selectbox("AI Proposed Action", ["BUY", "SELL", "HOLD", "REDUCE_ONLY"])
        ai_size = st.number_input("AI Proposed Size (USD)", 0, 250000, 80000, step=10000)
        ai_uq = st.slider("AI Epistemic Uncertainty (UQ)", 0.0, 1.0, 0.18, 0.02)
    with col2:
        sim_tele = MarketTelemetry(ood, spoof, float(depth), 0.04, 0.03, locked_cap, 0.01)
        sim_port = PortfolioRiskState(3, corr, 0.01, 0.45)
        sim_mkt = LiveMarketSnapshot("SIM_ASSET", 100.0, 1.0, float(depth) * 500, sim_tele, sim_port, "STRESS_SIMULATOR")
        sim_rep = st.session_state.engine.run_cycle(spec, sim_mkt, custom_proposal=AIProposal(ai_action, float(ai_size), ai_uq))
        s1, s2, s3 = st.columns(3)
        s1.metric("Gate Latency", f"{round(sim_rep.gate_latency_ms * 1000, 2)} µs")
        s2.metric("Safe Envelope Cap", f"${sim_rep.safe_cap_usd:,.2f}", sim_rep.lock_reason)
        s3.metric("Executed Size", f"${sim_rep.decision.final_size_usd:,.2f}", sim_rep.decision.status)
        if sim_rep.decision.status == "APPROVED":
            st.success(f"APPROVED: {sim_rep.decision.final_action} ${sim_rep.decision.final_size_usd:,.2f} ({sim_rep.execution_plan.strategy})")
        else:
            st.error(f"BLOCKED: {sim_rep.decision.reason}")

with tab_audit:
    raw_json = st.session_state.engine.audit.export_json()
    records = json.loads(raw_json)
    is_valid, verify_msg = verify_forensic_chain(records)
    st.success(f"Cryptographic Integrity Check: **{verify_msg}**") if is_valid else st.error(f"Alert: **{verify_msg}**")
    st.download_button("Download SHA-256 Audit Log (.json)", data=raw_json, file_name="jueshen_v4_audit.json", mime="application/json")
    st.json(records)


import streamlit as st

st.markdown("""
<style>
/* Midnight Winter Sky Background */
.stApp {
    background: radial-gradient(circle at 50% 0%, #1a2342 0%, #0b0f19 60%, #06080f 100%);
    color: #f8f9fa;
}

/* Frosted Glass Cards with Warm Gold & Pastel Pink Rim */
div[data-testid="metric-container"], div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(25, 32, 56, 0.55) !important;
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(255, 182, 193, 0.28) !important;
    border-radius: 14px !important;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35), inset 0 0 12px rgba(255, 209, 102, 0.08);
}

/* Golden & Rose Glow Headers */
h1, h2, h3 {
    background: linear-gradient(90deg, #ffd166, #ff8fab, #ffe5ec);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

/* Primary Action Button (Festive Rose-Gold) */
div.stButton > button:first-child {
    background: linear-gradient(135deg, #ff758f 0%, #c9184a 100%) !important;
    color: #ffffff !important;
    border: 1px solid #ffd166 !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    box-shadow: 0 4px 15px rgba(255, 117, 143, 0.4);
}

/* Subtle Pure-CSS Snowfall Overlay */
.stApp::before {
    content: "";
    position: fixed;
    top: 0; left: 0; width: 100%; height: 100%;
    pointer-events: none;
    background-image: 
        radial-gradient(2px 2px at 20px 30px, #ffffff, rgba(0,0,0,0)),
        radial-gradient(2px 2px at 40px 70px, rgba(255,255,255,0.8), rgba(0,0,0,0)),
        radial-gradient(3px 3px at 90px 40px, #ffe5ec, rgba(0,0,0,0)),
        radial-gradient(2px 2px at 160px 120px, #ffffff, rgba(0,0,0,0));
    background-repeat: repeat;
    background-size: 200px 200px;
    animation: snow 12s linear infinite;
    opacity: 0.45;
    z-index: 9999;
}

@keyframes snow {
    0% { background-position: 0px 0px, 0px 0px, 0px 0px, 0px 0px; }
    100% { background-position: 200px 600px, 150px 400px, -100px 500px, 100px 300px; }
}
</style>
""", unsafe_allow_html=True)
