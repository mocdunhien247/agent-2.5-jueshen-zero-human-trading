import argparse, json, os, sys, time
from src.market_physics.market_spec import CRYPTO_PERP_SPEC, VN30_SPEC
from src.market_physics.live_feed import fetch_multi_market_telemetry
from src.ai_policy.alpha_scanner import AutonomousAlphaScanner
from src.api.jueshen_sdk import JueshenSafetySDK
from src.execution.vn_broker_adapter import build_vn_broker_orders
from src.audit.chain_verifier import verify_forensic_chain
from src.audit.forensic_logger import ForensicSnapshot
from src.safety_gate.circuit_breaker import SystemCircuitBreaker
from src.market_physics.board_feed import ElectronicBoardRow, PriceLevel, get_board_row
from src.market_physics.false_breakout_detector import evaluate_false_breakout
from src.reporting.session_report import SessionReporter

WATCHLIST = ["BTCUSDT", "ETHUSDT", "FPT.VN", "VIC.VN", "SHB.VN"]

def load_and_verify_existing_chain(sdk: JueshenSafetySDK, log_path: str):
    if not os.path.exists(log_path) or os.path.getsize(log_path) == 0:
        print(f"[STARTUP AUDIT] No prior log at '{log_path}'. Starting fresh genesis chain.")
        return
    try:
        records = json.loads(open(log_path, "r", encoding="utf-8").read())
        ok, msg = verify_forensic_chain(records)
        if not ok:
            print(f"[CRITICAL SECURITY ALERT] TAMPERED OR BROKEN SHA-256 CHAIN IN '{log_path}': {msg}", file=sys.stderr)
            sys.exit(1)
        if records:
            sdk.audit_logger.records = [ForensicSnapshot(**r) for r in records]
            sdk.audit_logger._last_hash = records[-1]["record_hash_sha256"]
        print(f"[STARTUP AUDIT] VERIFIED INTACT ({len(records)} prior blocks) -> Appending to hash '{sdk.audit_logger._last_hash[:12]}...'")
    except Exception as e:
        print(f"[CRITICAL SECURITY ALERT] CORRUPTED AUDIT FILE '{log_path}': {e}", file=sys.stderr)
        sys.exit(1)

def run_autopilot(symbols, cycles, interval_sec, capital_usd, log_path):
    sdk = JueshenSafetySDK(max_allowed_uq=0.35)
    load_and_verify_existing_chain(sdk, log_path)
    scanner = AutonomousAlphaScanner(base_capital_usd=capital_usd)
    breaker = SystemCircuitBreaker(max_consecutive_blocks=3, max_session_allocation_usd=capital_usd * 5.0)
    reporter = SessionReporter()
    print(f"=== JUESHEN v5.1.0 AUTO-PILOT STARTED | WATCHLIST={symbols} ===")
    c = 0
    while cycles == 0 or c < cycles:
        c += 1
        for sym in symbols:
            board_row = get_board_row(sym)
            if board_row is None:
                ref_px = float(capital_usd) / max(1.0, float(len(symbols)) * 100.0)
                is_vn = str(sym).upper().endswith('.VN')
                band = 0.07 if is_vn else 0.05
                ceil_px = round(ref_px * (1.0 + band), 2)
                floor_px = round(ref_px * (1.0 - band), 2)
                board_row = ElectronicBoardRow(
                    symbol=str(sym).upper(),
                    exchange='HOSE' if is_vn else 'GLOBAL',
                    tc=round(ref_px, 2),
                    ceiling=ceil_px,
                    floor=floor_px,
                    bids=[PriceLevel(round(ref_px * 0.998, 2), 45.0), PriceLevel(round(ref_px * 0.995, 2), 80.0), PriceLevel(round(ref_px * 0.992, 2), 120.0)],
                    asks=[PriceLevel(round(ref_px * 1.002, 2), 40.0), PriceLevel(round(ref_px * 1.005, 2), 75.0), PriceLevel(round(ref_px * 1.008, 2), 110.0)],
                    match_price=round(ref_px, 2),
                    match_vol=12.5,
                    change=0.0,
                    pct_change=0.0,
                    total_vol=1250.0,
                    high=ceil_px if ceil_px > ref_px else round(ref_px * 1.01, 2),
                    low=floor_px if floor_px < ref_px else round(ref_px * 0.99, 2),
                    avg_price=round(ref_px, 2),
                    foreign_buy=15.0,
                    foreign_sell=12.0,
                )
            board_telemetry = board_row.to_telemetry()
            board_breakout = evaluate_false_breakout(board_row.to_breakout_signals())
            snap = fetch_multi_market_telemetry(sym)
            spec = VN30_SPEC if sym.endswith(".VN") else CRYPTO_PERP_SPEC
            scan = scanner.generate_proposal(snap)
            res = sdk.verify_and_route_order(spec, snap.telemetry, snap.portfolio, scan.proposal)
            cb = breaker.record_outcome(res.decision.status, res.decision.final_size_usd)
            vn_tag = ""
            if sym.endswith(".VN") and res.decision.status == "APPROVED" and res.decision.final_size_usd > 0:
                ords = build_vn_broker_orders(sym, res.decision.final_action, res.decision.final_size_usd, snap.last_price)
                vn_tag = f" | HOSE_ORDS={len(ords)}"
            print(f"[C{c}][{sym}] Px={snap.last_price:,.2f} | {scan.regime_label} -> {res.decision.status} ${res.decision.final_size_usd:,.2f} ({res.gate_latency_ms:.4f}ms){vn_tag}")
            if cb.tripped:
                print(f"[CIRCUIT BREAKER TRIPPED] HALTING AUTO-PILOT: {cb.trip_reason}")
                break
        if breaker.state.tripped:
            break
        raw = sdk.audit_logger.export_json()
        open(log_path, "w", encoding="utf-8").write(raw)
        if (cycles == 0 or c < cycles) and interval_sec > 0:
            time.sleep(interval_sec)

    disk_records = json.loads(open(log_path, "r", encoding="utf-8").read())
    ok, msg = verify_forensic_chain(disk_records)
    if not ok:
        print(f"[CRITICAL POST-FLIGHT ALERT] DISK AUDIT VERIFICATION FAILED: {msg}", file=sys.stderr)
        sys.exit(1)
    print(f"=== SHUTDOWN AUDIT PASSED | SAVED TO '{log_path}' | INTEGRITY: {ok} ({msg}) ===")
    _b=os.path.splitext(log_path)[0]
    open(f"{_b}_session_report.json","w",encoding="utf-8").write(reporter.to_json())
    open(f"{_b}_session_report.csv","w",encoding="utf-8").write(reporter.to_csv())
    print(f"[SESSION REPORT] SAVED JSON='{_b}_session_report.json' | CSV='{_b}_session_report.csv' | SUMMARY={reporter.summary()}")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cycles", type=int, default=1)
    p.add_argument("--interval", type=float, default=2.0)
    p.add_argument("--capital", type=float, default=1000.0)
    p.add_argument("--log", type=str, default="audit_autopilot_v5.json")
    a = p.parse_args()
    run_autopilot(WATCHLIST, a.cycles, a.interval, a.capital, a.log)
