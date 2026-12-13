import hashlib
import json
import os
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


class ForensicAuditLogger:
    """Captures hash-chained XAI Decision Traces & Forensic Snapshots."""

    def __init__(self, persist_path: Optional[str] = "audit_trail_log.json"):
        self.persist_path = persist_path
        self.records: List[ForensicSnapshot] = []
        self._last_hash = "GENESIS_BLOCK_JUSHEN_V3"

    def _compute_hash(self, payload: Dict[str, Any], prev_hash: str) -> str:
        raw = json.dumps({"prev": prev_hash, "payload": payload}, sort_keys=True).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def capture(
        self,
        venue: str,
        telemetry_obj: Any,
        envelope_obj: Any,
        proposal_obj: Any,
        decision_obj: Any,
    ) -> ForensicSnapshot:
        event_type = (
            "PRE_EMPTIVE_LOCK_OR_CLAMP"
            if decision_obj.status != "APPROVED" or envelope_obj.max_position_usd == 0.0
            else "VERIFIED_EXECUTION"
        )
        ts = datetime.now(timezone.utc).isoformat()
        body = {
            "record_index": len(self.records),
            "timestamp_utc": ts,
            "event_type": event_type,
            "venue": venue,
            "telemetry": asdict(telemetry_obj),
            "safe_envelope": asdict(envelope_obj),
            "ai_proposal": asdict(proposal_obj),
            "executed_decision": asdict(decision_obj),
        }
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
        self._persist_to_disk()
        return snapshot

    def _persist_to_disk(self) -> None:
        if not self.persist_path:
            return
        parent = os.path.dirname(self.persist_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(self.persist_path, "w", encoding="utf-8") as f:
            f.write(self.export_json())

    def export_json(self) -> str:
        return json.dumps([asdict(r) for r in self.records], indent=2)
