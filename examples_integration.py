"""Commercial SDK Integration Example (< 3 ms pre-trade firewall for external bots)."""
from src.market_physics.market_spec import CRYPTO_PERP_SPEC, VN30_SPEC
from src.market_physics.live_feed import fetch_multi_market_telemetry
from src.ai_policy.constrained_agent import AIProposal
from src.api.jueshen_sdk import JueshenSafetySDK
from src.execution.live_broker_bridge import LiveBrokerBridge


def _run_asset_verification(sdk: JueshenSafetySDK, broker: LiveBrokerBridge, symbol: str, spec, proposal: AIProposal):
    live_data = fetch_multi_market_telemetry(symbol)
    verification = sdk.verify_and_route_order(
        spec=spec,
        telemetry=live_data.telemetry,
        portfolio=live_data.portfolio,
        proposal=proposal,
    )
    receipt = broker.submit_verified_order(
        symbol=live_data.symbol,
        side=verification.decision.final_action,
        approved_size_usd=verification.decision.final_size_usd,
        reference_price=live_data.last_price,
    )
    print(f"--- {live_data.symbol} ({live_data.source}) ---")
    print(f"Price        : ${live_data.last_price:,.2f}")
    print(f"Latency      : {verification.gate_latency_ms} ms")
    print(f"Decision     : {verification.decision.status} -> {verification.decision.final_action} ${verification.decision.final_size_usd:,.2f}")
    print(f"Routing Plan : {verification.execution_plan.strategy} ({verification.execution_plan.slices} slices)")
    print(f"Broker Status: {receipt.status} | Order ID: {receipt.order_id}")
    print(f"SHA-256 Hash : {verification.audit_snapshot.record_hash_sha256}")


def run_commercial_integration_demo():
    sdk = JueshenSafetySDK(max_allowed_uq=0.35, audit_persist_path=None)
    broker = LiveBrokerBridge()

    print("=== JUESHEN COMMERCIAL SDK MULTI-MARKET VERIFICATION ===")
    _run_asset_verification(
        sdk=sdk,
        broker=broker,
        symbol="BTCUSDT",
        spec=CRYPTO_PERP_SPEC,
        proposal=AIProposal(action="BUY", size_usd=75_000.0, uncertainty_uq=0.20),
    )
    _run_asset_verification(
        sdk=sdk,
        broker=broker,
        symbol="SPY",
        spec=VN30_SPEC,
        proposal=AIProposal(action="BUY", size_usd=40_000.0, uncertainty_uq=0.15),
    )


if __name__ == "__main__":
    run_commercial_integration_demo()
