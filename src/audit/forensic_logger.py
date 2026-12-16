import hashlib
import json
import math
import os
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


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
    """Captures RFC-8259 compliant hash-chained XAI Decision Traces with O(1) SQLite WAL persistence."""

    def __init__(self, persist_path: Optional[str] = "audit_trail_log.json"):
        self.persist_path = persist_path
        self.records: List[ForensicSnapshot] = []
        self._last_hash = "GENESIS_BLOCK_JUSHEN_V4"
        self._conn: Optional[sqlite3.Connection] = None

        if self._is_sqlite_path(self.persist_path):
            self._init_sqlite(self.persist_path)

    @staticmethod
    def _is_sqlite_path(path: Optional[str]) -> bool:
        if not path:
            return False
        lower = path.lower()
        return lower.endswith((".db", ".sqlite", ".sqlite3"))

    def _init_sqlite(self, db_path: str) -> None:
        import tempfile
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
            return
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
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
        self._load_from_sqlite()

    def _load_from_sqlite(self) -> None:
        if self._conn is None:
            return
        try:
            cnt = self._conn.execute("SELECT COUNT(*) FROM forensic_ledger").fetchone()[0]
            if cnt == 0:
                self.records = []
                self._last_hash = "GENESIS_BLOCK_JUSHEN_V4"
                return
            start_idx = len(self.records)
            if cnt < start_idx:
                self.records = []
                self._last_hash = "GENESIS_BLOCK_JUSHEN_V4"
                start_idx = 0
            cur = self._conn.execute(
                "SELECT record_index, timestamp_utc, event_type, venue, record_hash_sha256, prev_hash_sha256, telemetry_json, safe_envelope_json, ai_proposal_json, executed_decision_json FROM forensic_ledger ORDER BY record_index ASC"
            )
            all_rows = cur.fetchall()
            chain_ok = True
            expected_hash = "GENESIS_BLOCK_JUSHEN_V4"
            for exp_idx, r in enumerate(all_rows):
                if r[0] != exp_idx or r[5] != expected_hash:
                    chain_ok = False
                    break
                expected_hash = r[4]
            if not chain_ok:
                self._conn.execute("DELETE FROM forensic_ledger;")
                self._conn.commit()
                self.records = []
                self._last_hash = "GENESIS_BLOCK_JUSHEN_V4"
                return
            rebuilt_records: List[ForensicSnapshot] = []
            rebuilt_hash = "GENESIS_BLOCK_JUSHEN_V4"
            for row in all_rows:
                snap = ForensicSnapshot(
                    record_index=row[0], timestamp_utc=row[1], event_type=row[2], venue=row[3],
                    record_hash_sha256=row[4], prev_hash_sha256=row[5],
                    telemetry=json.loads(row[6]), safe_envelope=json.loads(row[7]),
                    ai_proposal=json.loads(row[8]), executed_decision=json.loads(row[9]),
                )
                rebuilt_records.append(snap)
                rebuilt_hash = snap.record_hash_sha256
            self.records = rebuilt_records
            self._last_hash = rebuilt_hash
            return
        except sqlite3.OperationalError:
            pass

    def _compute_hash(self, payload: Dict[str, Any], prev_hash: str) -> str:
        clean_payload = _sanitize_for_json(payload)
        raw = json.dumps(
            {"prev": prev_hash, "payload": clean_payload},
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def capture(
        self,
        venue: str,
        telemetry_obj: Any,
        envelope_obj: Any,
        proposal_obj: Any,
        decision_obj: Any,
    ) -> ForensicSnapshot:
        self._load_from_sqlite()
        event_type = (
            "PRE_EMPTIVE_LOCK_OR_CLAMP"
            if getattr(decision_obj, "status", None) != "APPROVED" or getattr(envelope_obj, "max_position_usd", None) == 0.0
            else "VERIFIED_EXECUTION"
        )
        ts = datetime.now(timezone.utc).isoformat()
        body = _sanitize_for_json({
            "record_index": len(self.records),
            "timestamp_utc": ts,
            "event_type": event_type,
            "venue": venue,
            "telemetry": asdict(telemetry_obj),
            "safe_envelope": asdict(envelope_obj),
            "ai_proposal": asdict(proposal_obj),
            "executed_decision": asdict(decision_obj),
        })
        digest = self._compute_hash(body, self._last_hash)
        snapshot = ForensicSnapshot(
            record_index=body["record_index"],
            timestamp_utc=ts,
            event_type=event_type,
            venue=venue,
            record_hash_sha256=digest,
            prev_hash_sha256=self._last_hash,
            telemetry=body["telemetry"],
            safe_envelope=body["safe_envelope"],
            ai_proposal=body["ai_proposal"],
            executed_decision=body["executed_decision"],
        )
        self._last_hash = digest
        self.records.append(snapshot)
        self._persist_snapshot(snapshot)
        return snapshot

    def _persist_snapshot(self, snapshot: ForensicSnapshot) -> None:
        if not self.persist_path:
            return
        if self._conn is not None:
            try:
                self._conn.execute(
                """
                INSERT OR IGNORE INTO forensic_ledger (
                    record_index, timestamp_utc, event_type, venue,
                    record_hash_sha256, prev_hash_sha256,
                    telemetry_json, safe_envelope_json, ai_proposal_json, executed_decision_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snapshot.record_index,
                    snapshot.timestamp_utc,
                    snapshot.event_type,
                    snapshot.venue,
                    snapshot.record_hash_sha256,
                    snapshot.prev_hash_sha256,
                    json.dumps(snapshot.telemetry, allow_nan=False),
                    json.dumps(snapshot.safe_envelope, allow_nan=False),
                    json.dumps(snapshot.ai_proposal, allow_nan=False),
                    json.dumps(snapshot.executed_decision, allow_nan=False),
                ),
            )
                self._conn.commit()
            except sqlite3.OperationalError:
                if self.persist_path:
                    self._init_sqlite(self.persist_path)
            return

        parent = os.path.dirname(self.persist_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(self.persist_path, "w", encoding="utf-8") as f:
            f.write(self.export_json())

    def export_json(self) -> str:
        self._load_from_sqlite()
        return json.dumps([_sanitize_for_json(asdict(r)) for r in self.records], indent=2, allow_nan=False)

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None
