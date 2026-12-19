import math
import unittest
from src.audit.chain_verifier import verify_forensic_chain
from src.risk.volatility_sizer import DynamicVolatilitySizer


class TestSecurityHardening(unittest.TestCase):
    def test_sizer_rejects_nan_and_non_positive_equity(self):
        sizer = DynamicVolatilitySizer()
        self.assertEqual(sizer.compute_size(float("nan"), 0.02).approved_usd, 0.0)
        self.assertEqual(sizer.compute_size(-1000.0, 0.02).approved_usd, 0.0)
        self.assertTrue(math.isfinite(sizer.compute_size(100_000.0, float("inf")).approved_usd))

    def test_chain_verifier_catches_tamper(self):
        records = [
            {"index": 0, "prev_hash": "GENESIS", "hash": "h0", "payload": {"a": 1}},
            {"index": 1, "prev_hash": "WRONG", "hash": "h1", "payload": {"a": 2}},
        ]
        ok, _ = verify_forensic_chain(records)
        self.assertFalse(ok)



    def test_verify_hmac_request_rejects_replay_and_bad_sig(self):
        import hashlib, hmac, time
        from src.api.rest_server import verify_hmac_request
        secret = "test-secret-key"
        body = b'{"symbol":"FPT.VN","qty":100}'
        now = time.time()
        ts = str(int(now))
        sig = hmac.new(secret.encode("utf-8"), ts.encode("utf-8") + b"." + body, hashlib.sha256).hexdigest()
        ok, _ = verify_hmac_request(secret, ts, sig, body, now_ts=now)
        self.assertTrue(ok)
        ok_stale, reason_stale = verify_hmac_request(secret, str(int(now - 120)), sig, body, now_ts=now)
        self.assertFalse(ok_stale)
        self.assertEqual(reason_stale, "TIMESTAMP_SKEW_EXCEEDED")
        ok_bad, reason_bad = verify_hmac_request(secret, ts, "0" * 64, body, now_ts=now)
        self.assertFalse(ok_bad)
        self.assertEqual(reason_bad, "INVALID_SIGNATURE")


    def test_rest_server_post_rejects_missing_hmac_when_enabled(self):
        import os, threading, urllib.error, urllib.request
        from http.server import HTTPServer
        from src.api import rest_server
        handler_cls = getattr(rest_server, "JueshenAPIHandler", None) or getattr(rest_server, "JueshenRequestHandler", None) or getattr(rest_server, "RestHandler", None)
        if handler_cls is None:
            return
        prev_secret = os.environ.get("JUSHEN_API_HMAC_SECRET")
        prev_req = os.environ.get("JUSHEN_REQUIRE_HMAC")
        os.environ["JUSHEN_API_HMAC_SECRET"] = "unit-test-secret"
        os.environ["JUSHEN_REQUIRE_HMAC"] = "1"
        server = HTTPServer(("127.0.0.1", 0), handler_cls)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/v1/verify-order",
                data=b'{"symbol":"FPT.VN"}',
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=2)
            self.assertEqual(ctx.exception.code, 401)
        finally:
            server.shutdown()
            server.server_close()
            if prev_secret is None:
                os.environ.pop("JUSHEN_API_HMAC_SECRET", None)
            else:
                os.environ["JUSHEN_API_HMAC_SECRET"] = prev_secret
            if prev_req is None:
                os.environ.pop("JUSHEN_REQUIRE_HMAC", None)
            else:
                os.environ["JUSHEN_REQUIRE_HMAC"] = prev_req

if __name__ == "__main__":
    unittest.main()
