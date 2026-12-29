import tempfile
import unittest
from pathlib import Path

from src.safety_gate.execution_continuity_guard import DeadManSwitch
from src.safety_gate.gateway_audit_hooks import GatewayAuditBridge


class TestGatewayAuditHooks(unittest.TestCase):
    def test_disconnect_calls_cancel_all_and_blocks(self):
        called = {"n": 0}

        def on_cancel_all():
            called["n"] += 1

        with tempfile.TemporaryDirectory() as tmp:
            bridge = GatewayAuditBridge(
                dms=DeadManSwitch(timeout_sec=2.0),
                checkpoint_path=Path(tmp) / "checkpoints.jsonl",
                hmac_secret_key="test-key",
                cancel_all_callback=on_cancel_all,
            )
            bridge.dms.heartbeat(now=10.0)
            self.assertTrue(bridge.pre_dispatch_check(now=11.0).approved)
            self.assertEqual(called["n"], 0)

            res = bridge.pre_dispatch_check(now=13.5)
            self.assertFalse(res.approved)
            self.assertEqual(res.reason, "GATEWAY_DISCONNECT_CANCEL_ALL")
            self.assertEqual(called["n"], 1)

    def test_checkpoint_appends_chained_hmac_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            cp_file = Path(tmp) / "checkpoints.jsonl"
            bridge = GatewayAuditBridge(
                dms=DeadManSwitch(timeout_sec=5.0),
                checkpoint_path=cp_file,
                hmac_secret_key="test-key",
            )
            e1 = bridge.record_checkpoint(chain_head_hash="h1", record_count=5)
            e2 = bridge.record_checkpoint(chain_head_hash="h2", record_count=10)
            self.assertEqual(e2["prev_checkpoint_hash"], e1["checkpoint_hmac_sha256"])


if __name__ == "__main__":
    unittest.main()
