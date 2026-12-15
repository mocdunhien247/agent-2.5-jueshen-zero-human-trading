import argparse, json, time
from src.market_physics.market_spec import CRYPTO_PERP_SPEC, VN30_SPEC
from src.market_physics.live_feed import fetch_multi_market_telemetry
from src.ai_policy.alpha_scanner import AutonomousAlphaScanner
from src.api.jueshen_sdk import JueshenSafetySDK
from src.execution.vn_broker_adapter import build_vn_broker_orders
from src.audit.chain_verifier import verify_forensic_chain

WATCHLIST = ["BTCUSDT", "ETHUSDT", "FPT.VN", "VIC.VN", "SHB.VN"]

def run_autopilot(symbols, cycles, interval_sec, capital_usd, log_path):
    sdk = JueshenSafetySDK(max_allowed_uq=0.35)
    scanner = AutonomousAlphaScanner(base_capital_usd=capital_usd)
    print(f"=== JUESHEN v5.0.0 AUTO-PILOT STARTED | WATCHLIST={symbols} ===")
    c = 0
    while cycles == 0 or c < cycles:
        c += 1
        for sym in symbols:
            snap = fetch_multi_market_telemetry(sym)
            spec = VN30_SPEC if sym.endswith(".VN") else CRYPTO_PERP_SPEC
            scan = scanner.generate_proposal(snap)
            res = sdk.verify_and_route_order(spec, snap.telemetry, snap.portfolio, scan.proposal)
            vn_tag = ""
            if sym.endswith(".VN") and res.decision.status == "APPROVED" and res.decision.final_size_usd > 0:
                ords = build_vn_broker_orders(sym, res.decision.final_action, res.decision.final_size_usd, snap.last_price)
                vn_tag = f" | HOSE_ORDS={len(ords)}"
            print(f"[C{c}][{sym}] Px={snap.last_price:,.2f} | {scan.regime_label} -> {res.decision.status} ${res.decision.final_size_usd:,.2f} ({res.gate_latency_ms:.4f}ms){vn_tag}")
        raw = sdk.audit_logger.export_json()
        open(log_path, "w").write(raw)
        if (cycles == 0 or c < cycles) and interval_sec > 0:
            time.sleep(interval_sec)
    ok, msg = verify_forensic_chain(json.loads(raw))
    print(f"=== SAVED SHA-256 LOG TO {log_path} | INTEGRITY: {ok} ({msg}) ===")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cycles", type=int, default=1)
    p.add_argument("--interval", type=float, default=2.0)
    p.add_argument("--capital", type=float, default=1000.0)
    p.add_argument("--log", type=str, default="audit_autopilot_v5.json")
    a = p.parse_args()
    run_autopilot(WATCHLIST, a.cycles, a.interval, a.capital, a.log)
