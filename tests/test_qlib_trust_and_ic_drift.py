import hashlib
import tempfile
import unittest
from pathlib import Path
from src.audit.artifact_trust_guard import verify_trusted_artifact
from src.risk.ic_drift_monitor import RollingIcDriftMonitor

class TestQlibTrustAndIcDrift(unittest.TestCase):
    def test_artifact_trust_guard_defaults_untrusted_and_verifies_sha256(self):
        with tempfile.TemporaryDirectory() as tmp:
            fpath = Path(tmp) / "candidate_policy.json"
            content = b'{"max_notional": 100000}'
            fpath.write_bytes(content)
            sha = hashlib.sha256(content).hexdigest()

            # Default without opt-in -> fail-closed
            untrusted = verify_trusted_artifact(str(fpath), sha, allowed_base_dir=tmp, explicit_trust_opt_in=False)
            self.assertFalse(untrusted.trusted)
            self.assertEqual(untrusted.reason, "UNTRUSTED_ARTIFACT_DEFAULT_FAIL_CLOSED")

            # Tampered hash -> blocked
            tampered = verify_trusted_artifact(str(fpath), "0" * 64, allowed_base_dir=tmp, explicit_trust_opt_in=True)
            self.assertFalse(tampered.trusted)
            self.assertEqual(tampered.reason, "ARTIFACT_SHA256_MISMATCH_TAMPERED")

            # Valid hash + opt-in -> trusted
            ok = verify_trusted_artifact(str(fpath), sha, allowed_base_dir=tmp, explicit_trust_opt_in=True)
            self.assertTrue(ok.trusted)

    def test_rolling_ic_monitor_detects_concept_drift_and_throttles(self):
        mon = RollingIcDriftMonitor(window=10, min_samples=6, min_ic_threshold=-0.05)
        # Bot predicts positive returns while market moves inversely -> negative IC drift
        for i in range(8):
            pred = 0.01 * (i + 1)
            real = -0.01 * (i + 1)
            status = mon.update(pred, real)
        self.assertTrue(status.concept_drift_detected)
        self.assertLess(status.rolling_ic, -0.5)
        self.assertEqual(status.capital_scale, 0.25)

if __name__ == "__main__":
    unittest.main()
