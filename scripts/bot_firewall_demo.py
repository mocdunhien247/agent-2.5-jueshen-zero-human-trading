from src.market_physics.market_spec import CRYPTO_PERP_SPEC
from src.market_physics.live_feed import fetch_binance_live_telemetry
from src.ai_policy.constrained_agent import AIProposal
from src.api.jueshen_sdk import JueshenSafetySDK
from src.safety_gate.intent_verifier import bind_and_verify_intent

firewall = JueshenSafetySDK(max_allowed_uq=0.35)

HUMAN_POLICY = {
    "max_notional_vnd": 1_000_000_000.0,
    "live_execution": False,
    "allowed_actions_by_regime": {
        "S0": ["BUY", "SELL", "SHORT_VN30F"],
        "S1": ["SELL", "SHORT_VN30F"],
        "S2": ["SHORT_VN30F"],
        "S3": [],
    },
}

def safe_execute_bot_order(bot_action: str, size_usd: float, uq_score: float, regime: str = "S0"):
    intent_token = bind_and_verify_intent(
        human_constraints=HUMAN_POLICY,
        ai_proposed_action=bot_action,
        ai_proposed_notional_vnd=size_usd * 25_400.0,
        market_regime=regime,
    )
    if not intent_token.is_valid:
        print(f"🛑 [INTENT BLOCKED] {intent_token.reject_reason}")
        return False

    live = fetch_binance_live_telemetry("BTCUSDT")
    verdict = firewall.verify_and_route_order(
        spec=CRYPTO_PERP_SPEC,
        telemetry=live.telemetry,
        portfolio=live.portfolio,
        proposal=AIProposal(action=bot_action, size_usd=size_usd, uncertainty_uq=uq_score),
    )

    if verdict.decision.status == "APPROVED":
        print(f"✅ [PASSED {verdict.gate_latency_ms:.3f}ms] Token: {intent_token.intent_id} | SHA256: {verdict.audit_snapshot.record_hash_sha256[:12]}")
        return True
    print(f"🛑 [GATE VETOED] {verdict.decision.reason}")
    return False

if __name__ == "__main__":
    print("--- 1. Kiểm thử qua Python SDK ---")
    safe_execute_bot_order("BUY", size_usd=15_000.0, uq_score=0.18, regime="S0")
    safe_execute_bot_order("BUY", size_usd=15_000.0, uq_score=0.18, regime="S2")
