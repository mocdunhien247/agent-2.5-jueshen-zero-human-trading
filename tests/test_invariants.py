import copy
import json
from src.market_physics.market_spec import CRYPTO_PERP_SPEC
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal
from src.ledger.portfolio_ledger import PortfolioLedger
from src.audit.forensic_logger import ForensicAuditLogger
from src.audit.chain_verifier import verify_forensic_chain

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
    prop_buy = AIProposal("BUY", 50_000.0, 0.1)
    prop_red = AIProposal("REDUCE_ONLY", 25_000.0, 0.1)
    dec_buy = agent.execute_within_envelope(prop_buy, env_shock)
    dec_reduce = agent.execute_within_envelope(prop_red, env_shock)
    assert dec_buy.status == "BLOCKED_PRE_ACTION" and dec_buy.final_size_usd == 0.0
    assert dec_reduce.status == "APPROVED" and dec_reduce.final_size_usd == 25_000.0

    # 3. Ledger zero phantom short cash & fee-bounded buy
    ledger = PortfolioLedger(initial_cash_usd=10_000.0)
    assert ledger.apply_fill("BTCUSDT", "SELL", 5_000.0, 50_000.0) == 0.0
    assert ledger.cash_usd == 10_000.0
    ledger.apply_fill("BTCUSDT", "BUY", 20_000.0, 50_000.0, fee_bps=10.0)
    assert 0.0 <= ledger.cash_usd < 1.0

    # 4. SHA-256 Forensic Chain integrity & tamper detection
    logger = ForensicAuditLogger(persist_path=None)
    logger.capture("BINANCE", corrupt_tel, env_corrupt, prop_buy, dec_buy)
    logger.capture("BINANCE", shock_tel, env_shock, prop_red, dec_reduce)
    records = json.loads(logger.export_json())
    ok, msg = verify_forensic_chain(records)
    assert ok, f"Chain verification failed: {msg}"

    tampered = copy.deepcopy(records)
    tampered[1]["executed_decision"]["final_size_usd"] = 99_999.0
    ok_tamper, msg_tamper = verify_forensic_chain(tampered)
    assert not ok_tamper and "TAMPER_DETECTED_AT_INDEX_1" in msg_tamper

    print("=== ALL MATHEMATICAL, ACCOUNTING & CRYPTOGRAPHIC INVARIANTS PASSED (4/4) ===")

if __name__ == "__main__":
    run_invariant_tests()
