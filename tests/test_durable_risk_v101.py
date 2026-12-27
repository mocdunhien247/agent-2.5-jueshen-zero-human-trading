import sqlite3
import tempfile
import unittest
from pathlib import Path
from src.safety_gate.durable_risk_state import DurableRiskController, RiskRevisionConflictError

class TestDurableRiskV101(unittest.TestCase):
    def test_starts_stopped_and_never_reseeds_when_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "missing_risk.sqlite")
            ctrl = DurableRiskController(db_path=db)
            self.assertTrue(ctrl.current.stopped)
            self.assertEqual(ctrl.current.max_notional_usd, 0.0)

    def test_revision_lock_and_unconditional_emergency_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "risk.sqlite")
            ctrl = DurableRiskController(db_path=db)
            snap1 = ctrl.bootstrap_initial_stopped(max_notional_usd=50_000.0)
            self.assertTrue(snap1.stopped)
            self.assertEqual(snap1.revision, 1)

            with self.assertRaises(RiskRevisionConflictError):
                ctrl.release_or_update(expected_revision=999, max_notional_usd=50_000.0)

            snap2 = ctrl.release_or_update(expected_revision=1, max_notional_usd=50_000.0)
            self.assertFalse(snap2.stopped)
            self.assertEqual(snap2.revision, 2)

            snap3 = ctrl.trigger_emergency_stop("FLASH_CRASH_DETECTED")
            self.assertTrue(snap3.stopped)
            self.assertEqual(snap3.revision, 3)

            ctrl_reopen = DurableRiskController(db_path=db)
            self.assertTrue(ctrl_reopen.current.stopped)
            self.assertEqual(ctrl_reopen.current.revision, 3)

    def test_tampered_risk_db_locks_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "tamper_risk.sqlite")
            ctrl = DurableRiskController(db_path=db)
            ctrl.bootstrap_initial_stopped(50_000.0)
            ctrl.release_or_update(1, 50_000.0)

            conn = sqlite3.connect(db)
            conn.execute("UPDATE risk_control_state SET max_notional_usd = 999999999.0 WHERE id = 1")
            conn.commit()
            conn.close()

            ctrl2 = DurableRiskController(db_path=db)
            self.assertTrue(ctrl2.current.stopped)
            self.assertIn("TAMPERED", ctrl2.current.reason)

if __name__ == "__main__":
    unittest.main()
