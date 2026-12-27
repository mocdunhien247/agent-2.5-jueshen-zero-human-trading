from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

@dataclass(frozen=True)
class ProvenanceEnvelopeVerdict:
    valid: bool
    source_id: str
    data_age_ms: float
    error_code: str
    reason: str

def verify_market_data_provenance(
    expected_source_id: str,
    actual_source_id: Optional[str],
    fetched_at_utc_ms: Optional[float],
    now_utc_ms: float,
    payload: Optional[Mapping[str, float]],
    required_fields: Sequence[str] = ("bid", "ask", "last", "volume"),
    max_age_ms: float = 2000.0,
) -> ProvenanceEnvelopeVerdict:
    """
    Vnstock-v6-inspired Explicit Source & Provenance Guard (O(1), Fail-Closed):
    - Enforces explicit source pinning (blocks silent/unauthorized source fallback).
    - Rejects empty/malformed payloads with deterministic coded errors instead of silent defaults.
    - Enforces strict freshness SLA against now_utc_ms.
    """
    exp_src = (expected_source_id or "").strip().upper()
    act_src = (actual_source_id or "").strip().upper()

    if not exp_src or not act_src:
        return ProvenanceEnvelopeVerdict(False, act_src or "UNKNOWN", 0.0, "ERR_MISSING_SOURCE_ID", "Missing explicit data source identifier.")

    if exp_src != act_src:
        return ProvenanceEnvelopeVerdict(
            False, act_src, 0.0, "ERR_SILENT_SOURCE_SWITCH_BLOCKED",
            f"Source mismatch: expected {exp_src}, got {act_src} (silent fallback forbidden)."
        )

    if fetched_at_utc_ms is None or not math.isfinite(fetched_at_utc_ms) or not math.isfinite(now_utc_ms):
        return ProvenanceEnvelopeVerdict(False, act_src, 0.0, "ERR_INVALID_PROVENANCE_TIMESTAMP", "Non-finite provenance timestamp.")

    age_ms = now_utc_ms - fetched_at_utc_ms
    if age_ms < -50.0:
        return ProvenanceEnvelopeVerdict(False, act_src, round(age_ms, 2), "ERR_FUTURE_DATA_TIMESTAMP", "Data timestamp ahead of local clock.")

    if age_ms > max_age_ms:
        return ProvenanceEnvelopeVerdict(False, act_src, round(age_ms, 2), "ERR_STALE_DATA_PROVENANCE", f"Data age {age_ms:.0f}ms exceeds {max_age_ms:.0f}ms.")

    if not payload:
        return ProvenanceEnvelopeVerdict(False, act_src, round(age_ms, 2), "ERR_EMPTY_MARKET_PAYLOAD", "Empty market payload rejected (fail-closed).")

    for field in required_fields:
        val = payload.get(field)
        if val is None or not math.isfinite(float(val)) or float(val) < 0.0:
            return ProvenanceEnvelopeVerdict(
                False, act_src, round(age_ms, 2), f"ERR_MISSING_OR_INVALID_FIELD({field})",
                f"Required field '{field}' missing or non-finite."
            )

    return ProvenanceEnvelopeVerdict(True, act_src, round(max(0.0, age_ms), 2), "OK_PROVENANCE_VERIFIED", "Explicit source & schema verified.")
