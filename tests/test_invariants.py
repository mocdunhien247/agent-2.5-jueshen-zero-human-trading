import copy
import json
from src.market_physics.market_spec import CRYPTO_PERP_SPEC, VN30_SPEC
from src.market_physics.live_feed import fetch_global_market_telemetry
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal
from src.ledger.portfolio_ledger import PortfolioLedger
from src.audit.forensic_logger import ForensicAuditLogger
from src.audit.chain_verifier import verify_forensic_chain


def run_invariant_tests():
    gate = PreActionGate()
    contagion = ContagionGuard()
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

    # 5. VN30 T+2.5 Settlement Lockup & Price Band Proximity Containment
    vn_locked_tel = MarketTelemetry(0.15, 0.10, 500_000.0, 0.05, 0.05, 0.85, 0.01)
    env_vn_locked = gate.verify_and_bound(vn_locked_tel, VN30_SPEC)
    assert env_vn_locked.max_position_usd == 0.0
    assert env_vn_locked.lock_reason == "T+2.5_LIQUIDITY_LOCKUP"

    vn_band_tel = MarketTelemetry(0.15, 0.10, 500_000.0, 0.005, 0.06, 0.20, 0.01)
    env_vn_band = gate.verify_and_bound(vn_band_tel, VN30_SPEC)
    assert env_vn_band.max_position_usd == 0.0
    assert env_vn_band.lock_reason == "PRICE_BAND_PROXIMITY"

    # 6. Portfolio Contagion Correlation Spike Lock
    nominal_tel = MarketTelemetry(0.15, 0.10, 800_000.0, 0.05, 0.05, 0.20, 0.01)
    env_nominal = gate.verify_and_bound(nominal_tel, CRYPTO_PERP_SPEC)
    panic_portfolio = PortfolioRiskState(active_positions_count=4, cross_asset_correlation=0.92, total_portfolio_drawdown=0.01, gross_exposure_ratio=0.50)
    env_contagion = contagion.enforce_portfolio_bounds(env_nominal, panic_portfolio)
    assert env_contagion.max_position_usd == 0.0
    assert "CORRELATION_SPIKE" in env_contagion.lock_reason

    # 7. Multi-Market Telemetry Routing & Fail-Safe Fallback
    snap = fetch_global_market_telemetry("FPT.VN")
    assert snap.symbol == "FPT.VN" and snap.last_price > 0.0
    assert 0.0 <= snap.telemetry.ood_score <= 1.0

    # 8. False Breakout / Bull-Trap Pre-Action Containment
    from src.market_physics.false_breakout_detector import BreakoutSignals
    trap_sig = BreakoutSignals(0.035, 0.40, 0.72, 0.008, 0.11, 5.0, "ATC")
    env_trap = gate.verify_and_bound(nominal_tel, VN30_SPEC, breakout_signals=trap_sig)
    assert env_trap.max_position_usd == 0.0 and "FALSE_BREAKOUT_TRAP" in env_trap.lock_reason

    # 9. SHA-256 Chain Tamper & Empty-Chain Invariant
    empty_ok, _ = verify_forensic_chain([])
    assert empty_ok
    tamper_hash = copy.deepcopy(records)
    tamper_hash[0]["record_hash_sha256"] = "0" * 64
    ok_h, msg_h = verify_forensic_chain(tamper_hash)
    assert not ok_h and "TAMPER_DETECTED_AT_INDEX_0" in msg_h

    print("=== ALL 9 MATHEMATICAL, ACCOUNTING, MULTI-MARKET & CRYPTOGRAPHIC INVARIANTS PASSED ===")


if __name__ == "__main__":
    run_invariant_tests()
