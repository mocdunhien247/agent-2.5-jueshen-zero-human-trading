import atexit
import hashlib
import json
import math
import os
import queue
import signal
import sqlite3
import tempfile
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class AuditFailClosedError(RuntimeError):
    """Raised when forensic logging cannot guarantee integrity."""


@dataclass
class ForensicSnapshot:
    record_index: int
    timestamp_utc: str
    event_type: str
    venue: str
    record_hash_sha256: str
    prev_hash_sha256: str
    telemetry: Dict[str, Any]
    safe_envelope: Dict[str, Any]
    ai_proposal: Dict[str, Any]
    executed_decision: Dict[str, Any]


def _sanitize_for_json(obj: Any) -> Any:
    if isinstance(obj, float):
        return None if not math.isfinite(obj) else obj
    if isinstance(obj, dict):
        return {k: _sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_for_json(v) for v in obj]
    return obj


class ForensicAuditLogger:
    GENESIS_HASH = "GENESIS_BLOCK_JUSHEN_V4"

    def __init__(
        self,
        persist_path: Optional[str] = "audit_trail_log.json",
        max_queue_size: int = 16384,
        batch_size: int = 64,
        flush_interval_sec: float = 0.005,
        synchronous_mode: str = "NORMAL",
    ):
        self.persist_path = persist_path
        self.records: List[ForensicSnapshot] = []
        self._last_hash = self.GENESIS_HASH
        self._conn: Optional[sqlite3.Connection] = None

        self._lock = threading.Lock()
        self._chain_compromised = False
        self._compromise_reason = ""
        self._writer_error: Optional[BaseException] = None
        self._closed = False

        self._batch_size = max(1, batch_size)
        self._flush_interval_sec = max(0.001, flush_interval_sec)
        mode = synchronous_mode.upper()
        self._synchronous_mode = mode if mode in ("NORMAL", "FULL") else "NORMAL"

        self._write_queue: queue.Queue[Optional[ForensicSnapshot]] = queue.Queue(maxsize=max_queue_size)
        self._writer_thread: Optional[threading.Thread] = None

        if self._is_sqlite_path(self.persist_path):
            self._init_sqlite(self.persist_path)
            if self._conn is not None:
                self._start_writer_thread()
                atexit.register(self.close)

    @property
    def is_healthy(self) -> bool:
        return not self._chain_compromised and self._writer_error is None and not self._closed

    @staticmethod
    def _is_sqlite_path(path: Optional[str]) -> bool:
        return bool(path and path.lower().endswith((".db", ".sqlite", ".sqlite3")))

    def _init_sqlite(self, db_path: str) -> None:
        for cand in (db_path, os.path.join(tempfile.gettempdir(), os.path.basename(db_path))):
            try:
                parent = os.path.dirname(cand)
                if parent:
                    os.makedirs(parent, exist_ok=True)
                conn = sqlite3.connect(cand, timeout=15.0, check_same_thread=False)
                conn.execute("PRAGMA journal_mode=WAL;")
                self.persist_path = cand
                self._conn = conn
                break
            except sqlite3.OperationalError:
                continue
        if self._conn is None:
            self._chain_compromised = True
            self._compromise_reason = "SQLITE_INIT_FAILED"
            return

        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute(f"PRAGMA synchronous={self._synchronous_mode};")
        self._conn.execute("PRAGMA temp_store=MEMORY;")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS forensic_ledger (
                record_index INTEGER PRIMARY KEY,
                timestamp_utc TEXT NOT NULL,
                event_type TEXT NOT NULL,
                venue TEXT NOT NULL,
                record_hash_sha256 TEXT NOT NULL,
                prev_hash_sha256 TEXT NOT NULL,
                telemetry_json TEXT NOT NULL,
                safe_envelope_json TEXT NOT NULL,
                ai_proposal_json TEXT NOT NULL,
                executed_decision_json TEXT NOT NULL
            )
            """
        )
        self._conn.commit()
        self._load_and_verify_from_sqlite()

    def _load_and_verify_from_sqlite(self) -> None:
        if self._conn is None:
            return
        try:
            cur = self._conn.execute(
                "SELECT record_index, timestamp_utc, event_type, venue, record_hash_sha256, "
                "prev_hash_sha256, telemetry_json, safe_envelope_json, ai_proposal_json, "
                "executed_decision_json FROM forensic_ledger ORDER BY record_index ASC"
            )
            all_rows = cur.fetchall()
            if not all_rows:
                self.records = []
                self._last_hash = self.GENESIS_HASH
                return

            rebuilt: List[ForensicSnapshot] = []
            expected_hash = self.GENESIS_HASH
            for exp_idx, row in enumerate(all_rows):
                if row[0] != exp_idx or row[5] != expected_hash:
                    self._chain_compromised = True
                    self._compromise_reason = f"BOOT_CHAIN_GAP_OR_PREV_MISMATCH_AT_{exp_idx}"
                    return

                tel, env, prop, dec = json.loads(row[6]), json.loads(row[7]), json.loads(row[8]), json.loads(row[9])
                body = _sanitize_for_json({
                    "record_index": row[0], "timestamp_utc": row[1], "event_type": row[2], "venue": row[3],
                    "telemetry": tel, "safe_envelope": env, "ai_proposal": prop, "executed_decision": dec,
                })
                if self._compute_hash(body, expected_hash) != row[4]:
                    self._chain_compromised = True
                    self._compromise_reason = f"BOOT_PAYLOAD_TAMPER_AT_{exp_idx}"
                    return

                snap = ForensicSnapshot(
                    record_index=row[0], timestamp_utc=row[1], event_type=row[2], venue=row[3],
                    record_hash_sha256=row[4], prev_hash_sha256=row[5],
                    telemetry=tel, safe_envelope=env, ai_proposal=prop, executed_decision=dec,
                )
                rebuilt.append(snap)
                expected_hash = snap.record_hash_sha256

            self.records = rebuilt
            self._last_hash = expected_hash
        except Exception as exc:
            self._chain_compromised = True
            self._compromise_reason = f"BOOT_VERIFICATION_ERROR: {exc}"

    def _start_writer_thread(self) -> None:
        self._writer_thread = threading.Thread(target=self._writer_loop, name="jueshen-wal-writer", daemon=True)
        self._writer_thread.start()

    def _writer_loop(self) -> None:
        while True:
            try:
                first = self._write_queue.get(timeout=self._flush_interval_sec)
            except queue.Empty:
                continue
            if first is None:
                self._write_queue.task_done()
                break

            batch: List[ForensicSnapshot] = [first]
            stop_after = False
            while len(batch) < self._batch_size:
                try:
                    nxt = self._write_queue.get_nowait()
                    if nxt is None:
                        stop_after = True
                        self._write_queue.task_done()
                        break
                    batch.append(nxt)
                except queue.Empty:
                    break
            try:
                self._write_batch_sqlite(batch)
            except BaseException as exc:
                self._writer_error = exc
            finally:
                for _ in batch:
                    self._write_queue.task_done()
            if stop_after:
                break

    def _write_batch_sqlite(self, batch: List[ForensicSnapshot]) -> None:
        if self._conn is None or not batch:
            return
        rows = [
            (
                s.record_index, s.timestamp_utc, s.event_type, s.venue,
                s.record_hash_sha256, s.prev_hash_sha256,
                json.dumps(s.telemetry, allow_nan=False), json.dumps(s.safe_envelope, allow_nan=False),
                json.dumps(s.ai_proposal, allow_nan=False), json.dumps(s.executed_decision, allow_nan=False),
            )
            for s in batch
        ]
        self._conn.executemany(
            """
            INSERT OR IGNORE INTO forensic_ledger (
                record_index, timestamp_utc, event_type, venue,
                record_hash_sha256, prev_hash_sha256,
                telemetry_json, safe_envelope_json, ai_proposal_json, executed_decision_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        self._conn.commit()

    def _compute_hash(self, payload: Dict[str, Any], prev_hash: str) -> str:
        raw = json.dumps({"prev": prev_hash, "payload": _sanitize_for_json(payload)}, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def capture(self, venue: str, telemetry_obj: Any, envelope_obj: Any, proposal_obj: Any, decision_obj: Any) -> ForensicSnapshot:
        if self._chain_compromised:
            raise AuditFailClosedError(f"FAIL_CLOSED_AUDIT_COMPROMISED: {self._compromise_reason}")
        if self._writer_error is not None:
            raise AuditFailClosedError(f"FAIL_CLOSED_WRITER_ERROR: {self._writer_error}")
        if self._closed:
            raise AuditFailClosedError("FAIL_CLOSED_LOGGER_CLOSED")

        event_type = (
            "PRE_EMPTIVE_LOCK_OR_CLAMP"
            if getattr(decision_obj, "status", None) != "APPROVED" or getattr(envelope_obj, "max_position_usd", None) == 0.0
            else "VERIFIED_EXECUTION"
        )
        ts = datetime.now(timezone.utc).isoformat()
        tel = asdict(telemetry_obj) if hasattr(telemetry_obj, "__dataclass_fields__") else dict(telemetry_obj)
        env = asdict(envelope_obj) if hasattr(envelope_obj, "__dataclass_fields__") else dict(envelope_obj)
        prop = asdict(proposal_obj) if hasattr(proposal_obj, "__dataclass_fields__") else dict(proposal_obj)
        dec = asdict(decision_obj) if hasattr(decision_obj, "__dataclass_fields__") else dict(decision_obj)

        with self._lock:
            if self._chain_compromised or self._writer_error is not None or self._closed:
                raise AuditFailClosedError("FAIL_CLOSED_STATE_TRANSITION")
            idx = len(self.records)
            prev_hash = self._last_hash
            body = _sanitize_for_json({
                "record_index": idx, "timestamp_utc": ts, "event_type": event_type, "venue": venue,
                "telemetry": tel, "safe_envelope": env, "ai_proposal": prop, "executed_decision": dec,
            })
            digest = self._compute_hash(body, prev_hash)
            snap = ForensicSnapshot(
                record_index=idx, timestamp_utc=ts, event_type=event_type, venue=venue,
                record_hash_sha256=digest, prev_hash_sha256=prev_hash,
                telemetry=body["telemetry"], safe_envelope=body["safe_envelope"],
                ai_proposal=body["ai_proposal"], executed_decision=body["executed_decision"],
            )
            if self._conn is not None:
                try:
                    self._write_queue.put_nowait(snap)
                except queue.Full as exc:
                    raise AuditFailClosedError("FAIL_CLOSED_QUEUE_FULL_BACKPRESSURE") from exc
            self._last_hash = digest
            self.records.append(snap)

        if self._conn is None and self.persist_path:
            parent = os.path.dirname(self.persist_path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(self.persist_path, "w", encoding="utf-8") as f:
                f.write(self.export_json())
        return snap

    def flush(self) -> None:
        if self._conn is not None and self._writer_thread is not None and self._writer_thread.is_alive():
            self._write_queue.join()

    def export_json(self) -> str:
        with self._lock:
            return json.dumps([_sanitize_for_json(asdict(r)) for r in self.records], indent=2, allow_nan=False)

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
        if self._writer_thread is not None and self._writer_thread.is_alive():
            try:
                self._write_queue.put(None, timeout=1.0)
                self._writer_thread.join(timeout=5.0)
            except Exception:
                pass
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None


def install_graceful_shutdown_hooks(loggers: List[ForensicAuditLogger]) -> None:
    def _handler(signum: int, frame: Any) -> None:
        for lg in loggers:
            try:
                lg.close()
            except Exception:
                pass
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, _handler)
    signal.signal(signal.SIGINT, _handler)
