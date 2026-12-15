from src.market_physics.market_spec import CRYPTO_PERP_SPEC, VN30_SPEC
from src.market_physics.live_feed import fetch_global_market_telemetry
from src.ai_policy.constrained_agent import AIProposal
from src.api.jueshen_sdk import JueshenSafetySDK

def run_sdk_and_routing_tests():
    sdk = JueshenSafetySDK(max_allowed_uq=0.35)

    # 1. Kiểm thử SDK với Crypto Perp
    btc = fetch_global_market_telemetry("BTCUSDT")
    res_btc = sdk.verify_and_route_order(
        spec=CRYPTO_PERP_SPEC,
        telemetry=btc.telemetry,
        portfolio=btc.portfolio,
        proposal=AIProposal("BUY", 50_000.0, 0.15),
    )
    assert res_btc.gate_latency_ms < 1.0, f"SLA breached: {res_btc.gate_latency_ms} ms"
    assert len(res_btc.audit_snapshot.record_hash_sha256) == 64

    # 2. Kiểm thử định tuyến thị trường Việt Nam (VIC.VN)
    vic = fetch_global_market_telemetry("VIC.VN")
    assert vic.symbol == "VIC.VN" and vic.last_price > 0.0
    res_vic = sdk.verify_and_route_order(
        spec=VN30_SPEC,
        telemetry=vic.telemetry,
        portfolio=vic.portfolio,
        proposal=AIProposal("BUY", 20_000.0, 0.10),
    )
    assert res_vic.gate_latency_ms < 1.0

    print("=== ALL B2B SDK & MULTI-MARKET ROUTING TESTS PASSED (< 1.0 ms SLA) ===")

if __name__ == "__main__":
    run_sdk_and_routing_tests()
