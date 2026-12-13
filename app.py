import pandas as pd
import streamlit as st
from src.market_physics.market_spec import VN30_SPEC, CRYPTO_PERP_SPEC
from src.market_physics.live_feed import fetch_binance_live_telemetry
from src.engine.live_autonomous_engine import AutonomousJueshenEngine
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState
from src.safety_gate.hysteresis_recovery import HysteresisRecoveryController
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal
from src.execution.smart_order_router import SmartOrderRouter
from src.audit.forensic_logger import ForensicAuditLogger

st.set_page_config(page_title="AGENT -2.5 JUSHEN_ZERO HUMAN TRADING", layout="wide")
st.title("AGENT -2.5 JUSHEN_ZERO HUMAN TRADING (v3.2 Live & Stress)")
st.caption("Real-Time Market Feed, Pre-Action Containment (< 3 ms) & SHA-256 Forensic Ledger")

if "live_engine" not in st.session_state:
    st.session_state.live_engine = AutonomousJueshenEngine(initial_capital_usd=100_000.0)
if "live_history" not in st.session_state:
    st.session_state.live_history = []
if "recovery" not in st.session_state:
    st.session_state.recovery = HysteresisRecoveryController(unlock_ood_threshold=0.45, required_stable_ticks=2)
if "audit" not in st.session_state:
    st.session_state.audit = ForensicAuditLogger(persist_path=None)
if "history" not in st.session_state:
    st.session_state.history = []

tab_live, tab_stress = st.tabs(["📡 Chế độ 1: Live Market Feed (Thực chiến)", "🧪 Chế độ 2: Chaos Stress Simulator"])

with tab_live:
    c1, c2 = st.columns([1, 2])
    with c1:
        symbol = st.selectbox("Cặp giao dịch thực tế (Binance Public API)", ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"])
        capital = st.number_input("Vốn danh mục (USD)", 10_000, 5_000_000, 100_000, step=10_000)
        st.session_state.live_engine.capital_usd = float(capital)
        run_tick = st.button("⚡ Chạy 1 chu kỳ Live Autonomous Tick", type="primary", use_container_width=True)

    if run_tick or not st.session_state.live_history:
        snap_mkt = fetch_binance_live_telemetry(symbol=symbol)
        report = st.session_state.live_engine.run_cycle(CRYPTO_PERP_SPEC, snap_mkt)
        st.session_state.live_history.append({
            "Step": report.snapshot.record_index,
            "Symbol": snap_mkt.symbol,
            "Price($)": snap_mkt.last_price,
            "24h(%)": snap_mkt.price_change_pct_24h,
            "OOD": snap_mkt.telemetry.ood_score,
            "AI_Size($)": report.proposal.size_usd,
            "SafeCap($)": report.safe_cap_usd,
            "Executed($)": report.decision.final_size_usd,
            "Status": report.decision.status,
            "Latency(ms)": report.gate_latency_ms,
        })

    latest = st.session_state.live_history[-1]
    with c2:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric(f"Giá {latest['Symbol']}", f"${latest['Price($)']:,.2f}", f"{latest['24h(%)']}%")
        k2.metric("OOD Regime Score", f"{latest['OOD']}", f"Latency {latest['Latency(ms)']} ms")
        k3.metric("AI Đề xuất vs SafeCap", f"${latest['SafeCap($)']:,.0f}", f"AI đòi ${latest['AI_Size($)']:,.0f}")
        k4.metric("Lệnh Thực Thi", f"${latest['Executed($)']:,.0f}", latest["Status"])

    df_live = pd.DataFrame(st.session_state.live_history)
    st.dataframe(df_live, use_container_width=True)
    if len(df_live) > 1:
        st.line_chart(df_live.set_index("Step")[["AI_Size($)", "SafeCap($)", "Executed($)"]])

with tab_stress:
    col1, col2 = st.columns([1, 1.45])
    with col1:
        venue = st.selectbox("Market Venue (MarketSpec)", ["HOSE_VN30 (T+2.5, ±7%)", "CRYPTO_PERP (T+0, Unbounded)"])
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
            "SafeCap($)": final_env.max_position_usd,
            "Executed($)": decision.final_size_usd,
            "Status": decision.status,
            "Reason": final_env.lock_reason,
        })

        m1, m2, m3 = st.columns(3)
        m1.metric("Gate Latency", f"{final_env.latency_ms} ms")
        m2.metric("Safe Envelope Cap", f"${final_env.max_position_usd:,.2f}", final_env.lock_reason)
        m3.metric("Final Executed Size", f"${decision.final_size_usd:,.2f}", decision.status)
        st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)
