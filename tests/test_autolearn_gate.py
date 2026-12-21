import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import autolearn


class TestAutolearnGate(unittest.TestCase):
    def test_rejects_high_drawdown_and_failed_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifacts = root / "artifacts"
            artifacts.mkdir()
            best = artifacts / "best_candidate.json"
            promoted = artifacts / "promoted_config.json"

            bad_payload = {
                "source_mode": "synthetic_fallback",
                "best_validation": {
                    "gate_pass": False,
                    "return_pct": 2.5,
                    "max_dd_pct": 14.2,
                    "fail_closed_rate": 100.0,
                    "params": {"noise_filter": 0.5},
                },
            }
            best.write_text(json.dumps(bad_payload), encoding="utf-8")

            with (
                mock.patch.object(autolearn, "ARTIFACTS", artifacts),
                mock.patch.object(autolearn, "BEST_FILE", best),
                mock.patch.object(autolearn, "PROMOTED_FILE", promoted),
            ):
                res = autolearn.promote_if_safe()

            self.assertFalse(res["promoted"])
            self.assertFalse(promoted.exists())


if __name__ == "__main__":
    unittest.main()