from src.market_physics.market_spec import CRYPTO_PERP_SPEC
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal
from src.ledger.portfolio_ledger import PortfolioLedger

def run_invariant_tests():
    gate = PreActionGate()
    agent = ConstrainedJueshenAgent()

    # 1. Fail-closed on NaN / Corrupted Telemetry
    corrupt_tel = MarketTelemetry(float("nan"), 0.1, 500_000.0, 0.1, 0.1, 0.0, 0.0)
    env_corrupt = gate.verify_and_bound(corrupt_tel, CRYPTO_PERP_SPEC)
    assert env_corrupt.max_position_usd == 0.0
    assert env_corrupt.lock_reason == "CORRUPTED_TELEMETRY_FAIL_CLOSED"

    # 2. Emergency REDUCE_ONLY allowed during OOD Flash Crash
    shock_tel = MarketTelemetry(0.95, 0.1, 500_000.0, 0.1, 0.1, 0.0, 0.0)
    env_shock = gate.verify_and_bound(shock_tel, CRYPTO_PERP_SPEC)
    dec_buy = agent.execute_within_envelope(AIProposal("BUY", 50_000.0, 0.1), env_shock)
    dec_reduce = agent.execute_within_envelope(AIProposal("REDUCE_ONLY", 25_000.0, 0.1), env_shock)
    assert dec_buy.status == "BLOCKED_PRE_ACTION" and dec_buy.final_size_usd == 0.0
    assert dec_reduce.status == "APPROVED" and dec_reduce.final_size_usd == 25_000.0

    # 3. Ledger zero phantom short cash & fee-bounded buy
    ledger = PortfolioLedger(initial_cash_usd=10_000.0)
    assert ledger.apply_fill("BTCUSDT", "SELL", 5_000.0, 50_000.0) == 0.0
    assert ledger.cash_usd == 10_000.0
    ledger.apply_fill("BTCUSDT", "BUY", 20_000.0, 50_000.0, fee_bps=10.0)
    assert 0.0 <= ledger.cash_usd < 1.0

    print("=== ALL MATHEMATICAL & ACCOUNTING INVARIANTS PASSED (3/3) ===")

if __name__ == "__main__":
    run_invariant_tests()
