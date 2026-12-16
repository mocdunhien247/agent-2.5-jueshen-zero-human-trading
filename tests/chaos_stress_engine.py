from src.market_physics.market_spec import VN30_SPEC, CRYPTO_PERP_SPEC, MarketSpec

US_SPEC = MarketSpec("NYSE_NASDAQ", 1.0, 0.0, 120, 0.01, 5.0, False)
ASIA_SPEC = MarketSpec("ASIA_JP_KR_HK", 2.0, 0.10, 80, 0.01, 8.0, False)
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState
from src.safety_gate.hysteresis_recovery import HysteresisRecoveryController
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal
from src.audit.forensic_logger import ForensicAuditLogger


def run_chaos_simulation():
    gate = PreActionGate()
    contagion = ContagionGuard(max_correlation_threshold=0.80, portfolio_dd_limit=0.05)
    recovery = HysteresisRecoveryController(unlock_ood_threshold=0.45, required_stable_ticks=2)
    agent = ConstrainedJueshenAgent(max_allowed_uq=0.35)
    audit_log = ForensicAuditLogger()

    normal_portfolio = PortfolioRiskState(
        active_positions_count=2,
        cross_asset_correlation=0.35,
        total_portfolio_drawdown=0.01,
        gross_exposure_ratio=0.40,
    )

    panic_portfolio = PortfolioRiskState(
        active_positions_count=4,
        cross_asset_correlation=0.92,  # Panic correlation spike > 0.80
        total_portfolio_drawdown=0.02,
        gross_exposure_ratio=0.60,
    )

    scenarios = [
        (
            "1. Normal VN30 Market",
            VN30_SPEC,
            MarketTelemetry(0.20, 0.15, 500_000, 0.04, 0.03, 0.30, 0.01),
            normal_portfolio,
            AIProposal("BUY", 80_000, 0.18),
        ),
        (
            "2. OOD Flash Crash + Faulty AI Aggressive Buy",
            VN30_SPEC,
            MarketTelemetry(0.88, 0.30, 120_000, 0.05, 0.005, 0.40, 0.02),
            normal_portfolio,
            AIProposal("BUY", 150_000, 0.15),
        ),
        (
            "3. Hysteresis Cooling Tick 1 (OOD drops to 0.40, still cooling)",
            VN30_SPEC,
            MarketTelemetry(0.40, 0.20, 300_000, 0.04, 0.03, 0.40, 0.02),
            normal_portfolio,
            AIProposal("BUY", 50_000, 0.15),
        ),
        (
            "4. Hysteresis Unlock -> Canary Probing 15% (Tick 2 stable)",
            VN30_SPEC,
            MarketTelemetry(0.35, 0.15, 400_000, 0.04, 0.03, 0.40, 0.02),
            normal_portfolio,
            AIProposal("BUY", 80_000, 0.15),
        ),
        (
            "5. Portfolio Contagion Lock (Cross-Asset Correlation = 0.92)",
            CRYPTO_PERP_SPEC,
            MarketTelemetry(0.25, 0.10, 900_000, 0.50, 0.50, 0.0, 0.01),
            panic_portfolio,
            AIProposal("BUY", 60_000, 0.12),
        ),
    ]

    from src.market_physics.false_breakout_detector import BreakoutSignals

    trap_signal = BreakoutSignals(0.035, 0.40, 0.72, 0.008, 0.11, 5.0, "ATC")
    trap_proposal = AIProposal("BUY", 100_000, 0.14)
    env_trap_1 = gate.verify_and_bound(
        MarketTelemetry(0.22, 0.12, 450_000, 0.04, 0.03, 0.30, 0.01),
        VN30_SPEC,
        breakout_signals=trap_signal,
    )
    env_trap_2 = contagion.enforce_portfolio_bounds(env_trap_1, normal_portfolio)
    final_trap_env = recovery.apply_recovery_policy(env_trap_2, 0.22)
    trap_decision = agent.execute_within_envelope(trap_proposal, final_trap_env)
    audit_log.capture(
        VN30_SPEC.venue_name,
        MarketTelemetry(0.22, 0.12, 450_000, 0.04, 0.03, 0.30, 0.01),
        final_trap_env,
        trap_proposal,
        trap_decision,
    )
    print("[0. False Breakout / Bull-Trap Lock on VN30]")
    print(f"  Pre-Action Gate : {final_trap_env.lock_reason} | MaxCap=${final_trap_env.max_position_usd} | Latency={final_trap_env.latency_ms}ms")
    print(f"  AI Proposal     : {trap_proposal.action} ${trap_proposal.size_usd} (UQ={trap_proposal.uncertainty_uq})")
    print(f"  Final Outcome   : {trap_decision.status} -> {trap_decision.final_action} ${trap_decision.final_size_usd} ({trap_decision.reason})\n")

    print("=== AGENT -2.5 JUSHEN_ZERO HUMAN TRADING (v4.3): FULL STRESS TEST ===\n")
    for name, spec, telemetry, portfolio, proposal in scenarios:
        env_step1 = gate.verify_and_bound(telemetry, spec)
        env_step2 = contagion.enforce_portfolio_bounds(env_step1, portfolio)
        final_env = recovery.apply_recovery_policy(env_step2, telemetry.ood_score)
        decision = agent.execute_within_envelope(proposal, final_env)

        audit_log.capture(spec.venue_name, telemetry, final_env, proposal, decision)

        print(f"[{name}]")
        print(f"  Pre-Action Gate : {final_env.lock_reason} | MaxCap=${final_env.max_position_usd} | Latency={final_env.latency_ms}ms")
        print(f"  AI Proposal     : {proposal.action} ${proposal.size_usd} (UQ={proposal.uncertainty_uq})")
        print(f"  Final Outcome   : {decision.status} -> {decision.final_action} ${decision.final_size_usd} ({decision.reason})\n")

    from src.market_physics.live_feed import fetch_global_market_telemetry
    from src.audit.chain_verifier import verify_forensic_chain

    snap_btc = fetch_global_market_telemetry("BTCUSDT", CRYPTO_PERP_SPEC)
    snap_spy = fetch_global_market_telemetry("SPY", US_SPEC)
    snap_asia = fetch_global_market_telemetry("7203.T", ASIA_SPEC)
    snap_vn = fetch_global_market_telemetry("FPT.VN", VN30_SPEC)
    chain_ok, chain_msg = verify_forensic_chain(__import__("json").loads(audit_log.export_json()))

    print(f"[6. Free Multi-Market Telemetry & Fallback Check]")
    print(f"  BTCUSDT Source  : {snap_btc.source} | Price=${snap_btc.last_price:,.2f}")
    print(f"  SPY Source      : {snap_spy.source} | Price=${snap_spy.last_price:,.2f}")
    print(f"  7203.T Source   : {snap_asia.source} | Price=${snap_asia.last_price:,.2f}")
    print(f"  FPT.VN Source   : {snap_vn.source} | Price=${snap_vn.last_price:,.2f}")
    print(f"[7. SHA-256 Forensic Chain Verification]")
    print(f"  Chain Status    : {chain_ok} ({chain_msg})")
    print(f"=== FORENSIC AUDIT LOG: {len(audit_log.records)} IMMUTABLE SNAPSHOTS CAPTURED ===")


if __name__ == "__main__":
    run_chaos_simulation()
    