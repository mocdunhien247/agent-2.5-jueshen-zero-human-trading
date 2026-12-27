import hashlib, hmac, json, os, tempfile, threading, time, unittest, urllib.error, urllib.request
from http.server import HTTPServer
from pathlib import Path
from src.api.rest_server import JueshenAPIHandler, RISK_CONTROLLER
from src.safety_gate.durable_risk_controller import CorruptRiskStateLockedError, DurableRiskController

class TestDurableRiskControllerV101(unittest.TestCase):
    def test_missing_or_corrupt_locks_corrupt_and_never_reseeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "missing_risk.json")
            ctrl = DurableRiskController(state_path=path)
            self.assertTrue(ctrl.state.trading_halted)
            self.assertEqual(ctrl.state.status, "LOCKED_CORRUPT")
            self.assertFalse(os.path.exists(path))
            with self.assertRaises(CorruptRiskStateLockedError):
                ctrl.release_stop(expected_revision=0, max_notional_usd=50_000.0)

    def test_http_stop_unconditional_and_release_conflict_409(self):
        with tempfile.TemporaryDirectory() as tmp:
            RISK_CONTROLLER.state_path = str(Path(tmp) / "http_risk.json")
            RISK_CONTROLLER._load_strict()
            RISK_CONTROLLER.audited_recover("op_test", "TKT-1", 50_000.0)
            os.environ["JUSHEN_API_HMAC_SECRET"] = "secret_v101"
            server = HTTPServer(("127.0.0.1", 0), JueshenAPIHandler)
            port = server.server_address[1]
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                req_stop = urllib.request.Request(f"http://127.0.0.1:{port}/v1/risk/stop", data=b'{"reason":"STALE_FEED"}', method="POST")
                with urllib.request.urlopen(req_stop) as resp:
                    body = json.loads(resp.read().decode())
                    self.assertTrue(body["trading_halted"])
                    cur_rev = body["revision"]

                ts = str(time.time())
                payload = b'{"max_notional_usd":50000}'
                sig = hmac.new(b"secret_v101", ts.encode() + b"." + payload, hashlib.sha256).hexdigest()
                req_rel = urllib.request.Request(
                    f"http://127.0.0.1:{port}/v1/risk/release", data=payload, method="POST",
                    headers={"X-Timestamp": ts, "X-Signature": sig, "X-Risk-Revision": str(cur_rev + 99)},
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(req_rel)
                self.assertEqual(ctx.exception.code, 409)
            finally:
                os.environ.pop("JUSHEN_API_HMAC_SECRET", None)
                server.shutdown()
                server.server_close()

if __name__ == "__main__":
    unittest.main()
