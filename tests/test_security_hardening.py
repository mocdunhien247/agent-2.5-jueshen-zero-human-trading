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


if __name__ == "__main__":
    unittest.main()
