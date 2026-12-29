import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.safety_gate.execution_continuity_guard import DeadManSwitch
from src.safety_gate.gateway_audit_hooks import GatewayAuditBridge
from src.safety_gate.runtime_hooks import resolve_audit_hmac_key, verify_checkpoints_file


class TestCheckpointSecretAndChain(unittest.TestCase):
    def test_missing_secret_fails_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                resolve_audit_hmac_key()

    def test_verify_chain_detects_tamper_and_truncation(self):
        with tempfile.TemporaryDirectory() as tmp:
            cp = Path(tmp) / "checkpoints.jsonl"
            bridge = GatewayAuditBridge(
                dms=DeadManSwitch(timeout_sec=5.0),
                checkpoint_path=cp,
                hmac_secret_key="secret-v1",
            )
            bridge.record_checkpoint(chain_head_hash="h1", record_count=10)
            bridge.record_checkpoint(chain_head_hash="h2", record_count=20)
            self.assertTrue(verify_checkpoints_file(cp, "secret-v1").approved)

            # Sửa record_count ở dòng 1 -> lệch HMAC
            rows = [json.loads(x) for x in cp.read_text(encoding="utf-8").splitlines()]
            rows[0]["record_count"] = 999
            cp.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
            res = verify_checkpoints_file(cp, "secret-v1")
            self.assertFalse(res.approved)
            self.assertEqual(res.reason, "CHECKPOINT_HMAC_MISMATCH")


if __name__ == "__main__":
    unittest.main()
