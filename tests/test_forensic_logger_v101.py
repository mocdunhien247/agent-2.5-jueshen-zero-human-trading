import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from src.audit.chain_verifier import verify_forensic_chain
from src.audit.forensic_logger import AuditFailClosedError, ForensicAuditLogger
import json


class TestForensicLoggerV101(unittest.TestCase):
    def test_multithreaded_chain_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "mt.db")
            lg = ForensicAuditLogger(persist_path=db)
            def worker(idx: int):
                lg.capture("BINANCE", {"i": idx}, {"max_position_usd": 1000.0}, {"s": 1}, {"status": "APPROVED"})
            with ThreadPoolExecutor(max_workers=8) as ex:
                list(ex.map(worker, range(200)))
            lg.flush()
            ok, msg = verify_forensic_chain(json.loads(lg.export_json()))
            lg.close()
            self.assertTrue(ok, msg)

    def test_backpressure_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "bp.db")
            lg = ForensicAuditLogger(persist_path=db, max_queue_size=1, flush_interval_sec=1.0)
            lg._write_queue.put_nowait(None)  # Stop background writer immediately
            lg._writer_thread.join(timeout=1.0)
            lg.capture("HOSE", {}, {"max_position_usd": 100.0}, {}, {"status": "APPROVED"})
            with self.assertRaises(AuditFailClosedError):
                lg.capture("HOSE", {}, {"max_position_usd": 100.0}, {}, {"status": "APPROVED"})
            lg.close()

    def test_boot_tamper_locks_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "tamper.db")
            lg = ForensicAuditLogger(persist_path=db)
            lg.capture("HOSE", {"p": 100}, {"max_position_usd": 100.0}, {}, {"status": "APPROVED"})
            lg.close()

            conn = sqlite3.connect(db)
            conn.execute("UPDATE forensic_ledger SET venue = 'HACKED' WHERE record_index = 0")
            conn.commit()
            conn.close()

            lg_reopen = ForensicAuditLogger(persist_path=db)
            self.assertFalse(lg_reopen.is_healthy)
            with self.assertRaises(AuditFailClosedError):
                lg_reopen.capture("HOSE", {"p": 101}, {"max_position_usd": 100.0}, {}, {"status": "APPROVED"})
            lg_reopen.close()


if __name__ == "__main__":
    unittest.main()
