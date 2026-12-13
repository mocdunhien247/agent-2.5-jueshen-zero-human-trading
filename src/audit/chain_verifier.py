import hashlib
import json
from typing import Any, Dict, List, Tuple


def verify_forensic_chain(records: List[Dict[str, Any]]) -> Tuple[bool, str]:
    """Cryptographically verifies SHA-256 hash chain integrity of audit records."""
    expected_prev = "GENESIS_BLOCK_JUSHEN_V3"
    for idx, rec in enumerate(records):
        if rec.get("prev_hash_sha256") != expected_prev:
            return False, f"CHAIN_BROKEN_AT_INDEX_{idx}: prev_hash mismatch"
        body = {
            "record_index": rec["record_index"],
            "timestamp_utc": rec["timestamp_utc"],
            "event_type": rec["event_type"],
            "venue": rec["venue"],
            "telemetry": rec["telemetry"],
            "safe_envelope": rec["safe_envelope"],
            "ai_proposal": rec["ai_proposal"],
            "executed_decision": rec["executed_decision"],
        }
        raw = json.dumps({"prev": expected_prev, "payload": body}, sort_keys=True).encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        if digest != rec.get("record_hash_sha256"):
            return False, f"TAMPER_DETECTED_AT_INDEX_{idx}: payload hash mismatch"
        expected_prev = digest
    return True, f"VERIFIED_INTACT ({len(records)} blocks)"
