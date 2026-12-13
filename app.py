import json
import time
import pandas as pd
import streamlit as st
from src.market_physics.market_spec import VN30_SPEC, CRYPTO_PERP_SPEC
from src.market_physics.live_feed import fetch_binance_live_telemetry, LiveMarketSnapshot
from src.safety_gate.pre_action_verifier import MarketTelemetry
from src.safety_gate.contagion_guard import PortfolioRiskState
from src.ai_policy.constrained_agent import AIProposal
from src.engine.live_autonomous_engine import AutonomousJueshenEngine
from src.ledger.portfolio_ledger import PortfolioLedger
from src.execution.live_broker_bridge import LiveBrokerBridge
from src.audit.chain_verifier import verify_forensic_chain

st.set_page_config(page_title="AGENT -2.5 JUSHEN_ZERO HUMAN TRADING", layout="wide")
st.title("AGENT -2.5 JUSHEN_ZERO HUMAN TRADING (v3.5 Complete Product)")
st.caption("Autonomous Live Execution • Real-Time PnL Ledger • Pre-Action Containment (< 3 ms) • Tamper-Evident SHA-256 Audit")

if "engine" not in st.session_state:
    st.session_state.engine = AutonomousJueshenEngine(initial_capital_usd=100_000.0)
if "ledger" not in st.session_state:
    st.session_state.ledger = PortfolioLedger(initial_cash_usd=100_000.0)
if "broker" not in st.session_state:
    st.session_state.broker = LiveBrokerBridge()
if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.header("Broker & Capital Settings")
    api_key = st.text_input("Binance Testnet API Key (Optional)", type="password")
    api_secret = st.text_input("Binance Testnet Secret (Optional)", type="password")
    if api_key and api_secret:
        st.session_state.broker = LiveBrokerBridge(api_key=api_key, api_secret=api_secret)
        st.success("Connected to Binance Spot Testnet")
    else:
        st.info("Running in 0-Cost Deterministic Paper Ledger Mode")

    auto_ticks = st.number_input("Autonomous Multi-Tick Batch", min_value=1, max_value=10, value=1)

mode = st.radio(
    "Operating Mode",
    ["Live Autonomous Trading (Real-Time Market API)", "Chaos Stress Simulator (Adversarial Override)"],
    horizontal=True,
)

col1, col2 = st.columns([1, 1.5])

with col1:
    if mode.startswith("Live Autonomous"):
        st.subheader("1. Real-Time Market & Autonomous Runner")
        symbol = st.selectbox("Live Asset Pair", ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"])
        spec = CRYPTO_PERP_SPEC
        run_clicked = st.button(f"Run {auto_ticks} Autonomous Cycle(s)", type="primary")

        market = fetch_binance_live_telemetry(symbol=symbol)
        st.info(
            f"**{market.symbol}** | Last: **${market.last_price:,.2f}** ({market.price_change_pct_24h:+.2f}%) | "
            f"24h Vol: **${market.volume_24h_usd:,.0f}**"
        )
        st.write(f"- Live OOD Score: `{market.telemetry.ood_score}` | Spoofing: `{market.telemetry.spoofing_ratio}`")
        st.write(f"- Cross-Asset Correlation: `{market.portfolio.cross_asset_correlation}`")

        cycles = auto_ticks if run_clicked else 1
        for i in range(cycles):
            if i > 0:
                time.sleep(0.3)
                market = fetch_binance_live_telemetry(symbol=symbol)
            report = st.session_state.engine.run_cycle(spec, market)
            receipt = st.session_state.broker.submit_verified_order(
                symbol=market.symbol,
                side=report.decision.final_action,
                approved_size_usd=report.decision.final_size_usd,
                reference_price=market.last_price,
            )
            if receipt.executed_usd > 0:
                st.session_state.ledger.apply_fill(
                    symbol=market.symbol,
                    side=receipt.side,
                    filled_usd=receipt.executed_usd,
                    fill_price=market.last_price,
                    fee_bps=spec.taker_fee_bps,
                )
            st.session_state.history.append({
                "Cycle": report.snapshot.record_index,
                "Asset": report.market.symbol,
                "Price($)": report.market.last_price,
                "OOD": report.market.telemetry.ood_score,
                "SafeCap($)": report.safe_cap_usd,
                "Executed($)": report.decision.final_size_usd,
                "Status": report.decision.status,
                "Broker": receipt.status,
                "Latency(ms)": report.gate_latency_ms,
            })
        mark_prices = {market.symbol: market.last_price}
    else:
        st.subheader("1. Adversarial Market Stress Controls")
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
        st.session_state.history.append({
            "Cycle": report.snapshot.record_index,
            "Asset": report.market.symbol,
            "Price($)": 100.0,
            "OOD": ood,
            "SafeCap($)": report.safe_cap_usd,
            "Executed($)": report.decision.final_size_usd,
            "Status": report.decision.status,
            "Broker": "SIMULATOR",
            "Latency(ms)": report.gate_latency_ms,
        })
        mark_prices = {spec.venue_name: 100.0}

with col2:
    st.subheader("3. Portfolio Equity & Pre-Action Containment")
    eq = st.session_state.ledger.get_equity_summary(mark_prices)
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Total Equity", f"${eq['total_equity_usd']:,.2f}", f"{eq['net_return_pct']:+.2f}%")
    e2.metric("Cash Balance", f"${eq['cash_usd']:,.2f}")
    e3.metric("Gate Latency", f"{report.gate_latency_ms} ms", "Target < 3.0 ms")
    e4.metric("Safe Envelope Cap", f"${report.safe_cap_usd:,.2f}", report.lock_reason)

    if report.decision.status == "APPROVED":
        st.success(
            f"**VERIFIED EXECUTION:** {report.decision.final_action} **${report.decision.final_size_usd:,.2f}** "
            f"via **{report.execution_plan.strategy}** ({report.execution_plan.slices} slices @ "
            f"${report.execution_plan.slice_size_usd:,.2f}/slice | Slippage: {report.execution_plan.estimated_slippage_bps} bps)"
        )
    else:
        st.error(f"**PRE-EMPTIVE BLOCK:** {report.decision.reason}")

    st.subheader("4. Live Execution Ledger & Cryptographic Chain Verification")
    raw_audit = json.loads(st.session_state.engine.audit.export_json())
    chain_ok, chain_msg = verify_forensic_chain(raw_audit)
    if chain_ok:
        st.caption(f"SHA-256 Forensic Chain Integrity: **{chain_msg}**")
    else:
        st.warning(f"SHA-256 Forensic Chain Alert: **{chain_msg}**")

    st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)
    st.download_button(
        label="Download Verified Forensic Ledger (.json)",
        data=st.session_state.engine.audit.export_json(),
        file_name="jueshen_v3_5_verified_ledger.json",
        mime="application/json",
    )
