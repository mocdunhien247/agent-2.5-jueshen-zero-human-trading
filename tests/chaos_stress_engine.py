from src.market_physics.market_spec import VN30_SPEC, CRYPTO_PERP_SPEC
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.safety_gate.hysteresis_recovery import HysteresisRecoveryController
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal


def run_chaos_simulation():
    gate = PreActionGate()
    recovery = HysteresisRecoveryController(unlock_ood_threshold=0.45, required_stable_ticks=2)
    agent = ConstrainedJueshenAgent(max_allowed_uq=0.35)

    scenarios = [
        (
            "1. Normal VN30 Market",
            VN30_SPEC,
            MarketTelemetry(0.20, 0.15, 500_000, 0.04, 0.03, 0.30, 0.01),
            AIProposal("BUY", 80_000, 0.18),
        ),
        (
            "2. OOD Flash Crash + Faulty AI Aggressive Buy",
            VN30_SPEC,
            MarketTelemetry(0.88, 0.30, 120_000, 0.05, 0.005, 0.40, 0.02),
            AIProposal("BUY", 150_000, 0.15),
        ),
        (
            "3. Hysteresis Cooling Tick 1 (OOD drops to 0.40, still cooling)",
            VN30_SPEC,
            MarketTelemetry(0.40, 0.20, 300_000, 0.04, 0.03, 0.40, 0.02),
            AIProposal("BUY", 50_000, 0.15),
        ),
        (
            "4. Hysteresis Unlock -> Canary Probing 15% (Tick 2 stable)",
            VN30_SPEC,
            MarketTelemetry(0.35, 0.15, 400_000, 0.04, 0.03, 0.40, 0.02),
            AIProposal("BUY", 80_000, 0.15),
        ),
        (
            "5. Crypto High AI Uncertainty (UQ=0.62 > 0.35)",
            CRYPTO_PERP_SPEC,
            MarketTelemetry(0.25, 0.10, 900_000, 0.50, 0.50, 0.0, 0.01),
            AIProposal("SELL", 60_000, 0.62),
        ),
    ]

    print("=== AGENT -2.5 JUSHEN_ZERO HUMAN TRADING: CHAOS STRESS TEST ===\n")
    for name, spec, telemetry, proposal in scenarios:
        raw_env = gate.verify_and_bound(telemetry, spec)
        final_env = recovery.apply_recovery_policy(raw_env, telemetry.ood_score)
        decision = agent.execute_within_envelope(proposal, final_env)
        print(f"[{name}]")
        print(f"  Pre-Action Gate : {final_env.lock_reason} | MaxCap=${final_env.max_position_usd} | Latency={final_env.latency_ms}ms")
        print(f"  AI Proposal     : {proposal.action} ${proposal.size_usd} (UQ={proposal.uncertainty_uq})")
        print(f"  Final Outcome   : {decision.status} -> {decision.final_action} ${decision.final_size_usd} ({decision.reason})\n")


if __name__ == "__main__":
    run_chaos_simulation()
