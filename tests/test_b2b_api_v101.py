import hashlib
import hmac
import time
import unittest
from src.api.rest_server import AntiReplayGuard, TokenBucketRateLimiter, verify_hmac_request


class TestB2BApiV101(unittest.TestCase):
    def test_hmac_anti_replay_blocks_duplicate_signature(self):
        secret = "test_secret_key"
        ts = str(time.time())
        body = b'{"venue":"HOSE_VN30"}'
        sig = hmac.new(secret.encode(), ts.encode() + b"." + body, hashlib.sha256).hexdigest()
        guard = AntiReplayGuard(ttl_sec=60.0)

        ok1, msg1 = verify_hmac_request(secret, ts, sig, body, replay_guard=guard)
        self.assertTrue(ok1, msg1)

        ok2, msg2 = verify_hmac_request(secret, ts, sig, body, replay_guard=guard)
        self.assertFalse(ok2)
        self.assertEqual(msg2, "REPLAY_DETECTED")

    def test_token_bucket_rate_limiter_blocks_burst_spam(self):
        limiter = TokenBucketRateLimiter(rate_per_sec=1.0, burst=2.0)
        self.assertTrue(limiter.allow("10.0.0.1", now_ts=100.0))
        self.assertTrue(limiter.allow("10.0.0.1", now_ts=100.0))
        self.assertFalse(limiter.allow("10.0.0.1", now_ts=100.0))
        self.assertTrue(limiter.allow("10.0.0.1", now_ts=101.5))


if __name__ == "__main__":
    unittest.main()
