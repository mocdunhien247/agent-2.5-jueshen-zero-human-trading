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

if __name__ == "__main__":
    unittest.main()
