import json
from datetime import datetime, timezone
from dataclasses import asdict, dataclass
from typing import Any, Dict, List


@dataclass
class ForensicSnapshot:
    timestamp_utc: str
    event_type: str
    venue: str
    telemetry: Dict[str, Any]
    safe_envelope: Dict[str, Any]
    ai_proposal: Dict[str, Any]
    executed_decision: Dict[str, Any]


class ForensicAuditLogger:
    """Captures immutable XAI Decision Traces & Forensic Snapshots on every gate action."""

    def __init__(self):
        self.records: List[ForensicSnapshot] = []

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
        snapshot = ForensicSnapshot(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            event_type=event_type,
            venue=venue,
            telemetry=asdict(telemetry_obj),
            safe_envelope=asdict(envelope_obj),
            ai_proposal=asdict(proposal_obj),
            executed_decision=asdict(decision_obj),
        )
        self.records.append(snapshot)
        return snapshot

    def export_json(self) -> str:
        return json.dumps([asdict(r) for r in self.records], indent=2)
