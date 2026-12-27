"""Zero-dependency HTTP REST API server for commercial B2B bot integration."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import hashlib, hmac, json, os, threading, time
from dataclasses import asdict
from src.api.webhook_adapter import normalize_external_webhook
from src.market_physics.market_spec import VN30_SPEC, CRYPTO_PERP_SPEC
from src.safety_gate.pre_action_verifier import MarketTelemetry
from src.safety_gate.contagion_guard import PortfolioRiskState
from src.safety_gate.durable_risk_controller import CorruptRiskStateLockedError, DurableRiskController, RiskRevisionConflictError
from src.ai_policy.constrained_agent import AIProposal
from src.api.jueshen_sdk import JueshenSafetySDK
from src.audit.chain_verifier import verify_forensic_chain

SDK_INSTANCE = JueshenSafetySDK(max_allowed_uq=0.35, audit_persist_path="b2b_api_audit.sqlite")

def _log_risk_event(event: str, detail: dict) -> None:
    SDK_INSTANCE.audit_logger.capture("RISK_CONTROL_PLANE", {"event": event}, {"max_position_usd": 0.0}, detail, {"status": "BLOCKED_PRE_ACTION" if event != "RELEASE_STOP" else "APPROVED"})

RISK_CONTROLLER = DurableRiskController(state_path=os.environ.get("JUSHEN_RISK_STATE_PATH", "durable_risk_state.json"), audit_callback=_log_risk_event)

class AntiReplayGuard:
    def __init__(self, ttl_sec: float = 65.0, max_entries: int = 10_000):
        self.ttl_sec, self.max_entries, self._seen, self._lock = ttl_sec, max_entries, {}, threading.Lock()
    def check_and_record(self, sig_digest: str, now_ts: float) -> bool:
        with self._lock:
            for k in [k for k, exp in self._seen.items() if exp <= now_ts]: del self._seen[k]
            if sig_digest in self._seen: return False
            if len(self._seen) >= self.max_entries: del self._seen[next(iter(self._seen))]
            self._seen[sig_digest] = now_ts + self.ttl_sec
            return True

class TokenBucketRateLimiter:
    def __init__(self, rate_per_sec: float = 25.0, burst: float = 50.0):
        self.rate, self.burst, self._buckets, self._lock = rate_per_sec, burst, {}, threading.Lock()
    def allow(self, client_key: str, now_ts: float | None = None) -> bool:
        now = time.monotonic() if now_ts is None else now_ts
        with self._lock:
            tokens, last_ts = self._buckets.get(client_key, (self.burst, now))
            tokens = min(self.burst, tokens + max(0.0, now - last_ts) * self.rate)
            if tokens < 1.0:
                self._buckets[client_key] = (tokens, now)
                return False
            self._buckets[client_key] = (tokens - 1.0, now)
            return True

REPLAY_GUARD = AntiReplayGuard()
RATE_LIMITER = TokenBucketRateLimiter()

def verify_hmac_request(secret: str, timestamp_header: str, signature_header: str, body_bytes: bytes, max_skew_seconds: int = 30, now_ts: float | None = None, replay_guard: AntiReplayGuard | None = REPLAY_GUARD) -> tuple[bool, str]:
    if not secret or not timestamp_header or not signature_header: return False, "MISSING_AUTH_HEADERS"
    try: req_ts = float(timestamp_header)
    except ValueError: return False, "INVALID_TIMESTAMP"
    now = time.time() if now_ts is None else float(now_ts)
    if abs(now - req_ts) > max_skew_seconds: return False, "TIMESTAMP_SKEW_EXCEEDED"
    expected = hmac.new(secret.encode("utf-8"), timestamp_header.encode("utf-8") + b"." + body_bytes, hashlib.sha256).hexdigest()
    provided = signature_header.strip().lower().removeprefix("sha256=")
    if not hmac.compare_digest(expected, provided): return False, "INVALID_SIGNATURE"
    if replay_guard is not None and not replay_guard.check_and_record(expected, now): return False, "REPLAY_DETECTED"
    return True, "OK"

class JueshenAPIHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, payload: dict):
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _check_hmac(self, raw_body: bytes, force_require: bool = False) -> bool:
        secret = os.environ.get("JUSHEN_API_HMAC_SECRET", "").strip()
        req = force_require or os.environ.get("JUSHEN_REQUIRE_HMAC", "0").strip().lower() in ("1", "true", "yes")
        if secret or req:
            ok, reason = verify_hmac_request(secret, self.headers.get("X-Timestamp", ""), self.headers.get("X-Signature", ""), raw_body)
            if not ok:
                self._send_json(401, {"error": reason})
                return False
        return True

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, {"status": "ONLINE", "product": "AGENT-2.5 JUSHEN_ZERO v101.0.0", "execution_mode": "PAPER_ONLY", "live_execution": False, "trading_halted": RISK_CONTROLLER.state.trading_halted, "risk_revision": RISK_CONTROLLER.state.revision, "audit_healthy": SDK_INSTANCE.audit_logger.is_healthy})
        elif self.path == "/v1/risk":
            self._send_json(200, asdict(RISK_CONTROLLER.state))
        elif self.path == "/v1/audit/verify":
            raw_records = json.loads(SDK_INSTANCE.audit_logger.export_json())
            ok, msg = verify_forensic_chain(raw_records)
            self._send_json(200, {"valid": ok, "verification_status": msg, "total_records": len(raw_records)})
        else:
            self._send_json(404, {"error": "Endpoint not found"})

    def do_POST(self):
        if self.path not in ("/v1/verify-order", "/v1/webhook/tradingview", "/v1/webhook/mt5", "/v1/webhook/ctrader", "/v1/risk/stop", "/v1/risk/release"):
            self._send_json(404, {"error": "Endpoint not found"})
            return
        if not RATE_LIMITER.allow(self.client_address[0] if self.client_address else "unknown"):
            self._send_json(429, {"error": "RATE_LIMIT_EXCEEDED"})
            return
        length = int(self.headers.get("Content-Length", 0))
        if length < 0 or length > 262_144:
            self._send_json(413, {"error": "INVALID_OR_OVERSIZED_PAYLOAD"})
            return
        raw_body = self.rfile.read(length) if length > 0 else b"{}"

        if self.path == "/v1/risk/stop":
            try: data = json.loads(raw_body.decode("utf-8")) if raw_body else {}
            except Exception: data = {}
            self._send_json(200, asdict(RISK_CONTROLLER.emergency_stop(reason=str(data.get("reason") or "API_EMERGENCY_STOP"))))
            return

        if self.path == "/v1/risk/release":
            if not self._check_hmac(raw_body, force_require=True): return
            try: expected_rev = int(self.headers.get("X-Risk-Revision", "").strip())
            except ValueError:
                self._send_json(400, {"error": "MISSING_OR_INVALID_X_RISK_REVISION"})
                return
            try:
                data = json.loads(raw_body.decode("utf-8"))
                st = RISK_CONTROLLER.release_stop(expected_rev, float(data.get("max_notional_usd", 100_000.0)), reason=str(data.get("reason") or "API_OPERATOR_RELEASE"))
                self._send_json(200, asdict(st))
            except CorruptRiskStateLockedError as exc: self._send_json(423, {"error": str(exc)})
            except RiskRevisionConflictError as exc: self._send_json(409, {"error": str(exc), "current_revision": RISK_CONTROLLER.state.revision})
            except Exception as exc: self._send_json(400, {"error": str(exc)})
            return

        if length == 0:
            self._send_json(413, {"error": "EMPTY_PAYLOAD"})
            return
        if not self._check_hmac(raw_body, force_require=False): return
        if RISK_CONTROLLER.state.trading_halted:
            self._send_json(423, {"status": "BLOCKED_PRE_ACTION", "error": "TRADING_HALTED_FAIL_CLOSED", "risk_status": RISK_CONTROLLER.state.status, "reason": RISK_CONTROLLER.state.reason, "execution_mode": "PAPER_ONLY", "live_execution": False})
            return

        try:
            data = json.loads(raw_body.decode("utf-8"))
            if data.get("live_execution") is True:
                self._send_json(403, {"error": "LIVE_EXECUTION_LOCKED_PAPER_ONLY"})
                return
            if self.path in ("/v1/webhook/tradingview", "/v1/webhook/mt5", "/v1/webhook/ctrader"):
                src = "ctrader" if self.path.endswith("/ctrader") else ("mt5" if self.path.endswith("/mt5") else "tradingview")
                norm = normalize_external_webhook(data, source=src)
                if "VN30" in norm["symbol"]: data.setdefault("venue", "HOSE_VN30")
                data.setdefault("proposal", {"action": norm["action"], "size_usd": norm["size_usd"], "uncertainty_uq": norm["uncertainty_uq"]})
                data.setdefault("telemetry", {"mid_price": float(data.get("price") or data.get("close") or 96500.0), "spread_bps": 2.0, "volatility_1m": 0.015, "order_book_imbalance": 0.0, "feed_age_ms": 120.0})
                data.setdefault("portfolio", {"equity_usd": 100_000.0, "current_exposure_usd": 0.0, "daily_pnl_usd": 0.0, "open_positions": 0})
            spec = VN30_SPEC if data.get("venue") == "HOSE_VN30" else CRYPTO_PERP_SPEC
            res = SDK_INSTANCE.verify_and_route_order(spec, MarketTelemetry(**data["telemetry"]), PortfolioRiskState(**data["portfolio"]), AIProposal(**data["proposal"]))
            self._send_json(200, {"status": res.decision.status, "final_action": res.decision.final_action, "final_size_usd": res.decision.final_size_usd, "reason": res.decision.reason, "gate_latency_ms": res.gate_latency_ms, "execution_strategy": res.execution_plan.strategy, "slices": res.execution_plan.slices, "execution_mode": "PAPER_ONLY", "live_execution": False, "audit_hash_sha256": res.audit_snapshot.record_hash_sha256 if res.audit_snapshot else None})
        except Exception as exc:
            self._send_json(400, {"error": str(exc)})

def run_server(port: int = 8080):
    server = HTTPServer(("0.0.0.0", port), JueshenAPIHandler)
    print(f"Jueshen Commercial REST API running on http://0.0.0:{port} [PAPER_ONLY]")
    server.serve_forever()

if __name__ == "__main__":
    run_server()
