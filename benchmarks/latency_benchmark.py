import statistics
import time
from src.market_physics.market_spec import VN30_SPEC, CRYPTO_PERP_SPEC
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal
from src.execution.smart_order_router import SmartOrderRouter

def run_benchmark(iterations: int = 10_000):
    gate = PreActionGate()
    contagion = ContagionGuard()
    agent = ConstrainedJueshenAgent(max_allowed_uq=0.35)
    sor = SmartOrderRouter()

    telemetry = MarketTelemetry(0.22, 0.12, 850_000.0, 0.05, 0.05, 0.20, 0.01)
    portfolio = PortfolioRiskState(3, 0.32, 0.01, 0.40)
    proposal = AIProposal("BUY", 65_000.0, 0.18)

    latencies_us = []
    for i in range(iterations):
        spec = CRYPTO_PERP_SPEC if i % 2 == 0 else VN30_SPEC
        t0 = time.perf_counter_ns()
        env1 = gate.verify_and_bound(telemetry, spec)
        env2 = contagion.enforce_portfolio_bounds(env1, portfolio)
        dec = agent.execute_within_envelope(proposal, env2)
        _ = sor.plan_execution(dec.final_size_usd, telemetry.effective_depth_usd, spec.taker_fee_bps)
        t1 = time.perf_counter_ns()
        latencies_us.append((t1 - t0) / 1_000.0)

    latencies_us.sort()
    p50 = statistics.median(latencies_us)
    p95 = latencies_us[int(iterations * 0.95)]
    p99 = latencies_us[int(iterations * 0.99)]

    print("=== JUESHEN INSTITUTIONAL LATENCY BENCHMARK (10,000 CYCLES) ===")
    print(f"p50 Latency : {p50:.2f} us ({p50/1000:.4f} ms)")
    print(f"p95 Latency : {p95:.2f} us ({p95/1000:.4f} ms)")
    print(f"p99 Latency : {p99:.2f} us ({p99/1000:.4f} ms)")
    assert p99 < 1000.0, f"SLA VIOLATION: p99 ({p99:.2f} us) exceeded 1000 us"
    print("STATUS      : PASSED (p99 < 1.0 ms Institutional SLA)")

if __name__ == "__main__":
    run_benchmark(10_000)
