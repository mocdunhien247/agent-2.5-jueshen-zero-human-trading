from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Mapping

@dataclass(frozen=True)
class SourceMetadata:
    source_id: str
    published_at_utc_ms: float
    title: str = ''

@dataclass(frozen=True)
class ResearchCitationVerdict:
    verified: bool
    ungrounded_claims: tuple[str, ...]
    stale_sources: tuple[str, ...]
    reason: str

def verify_research_source_citations(
    claim_to_source_id: Mapping[str, str],
    registered_sources: Mapping[str, SourceMetadata],
    decision_utc_ms: float,
    max_source_age_hours: float = 72.0,
) -> ResearchCitationVerdict:
    if not math.isfinite(decision_utc_ms) or decision_utc_ms <= 0.0:
        return ResearchCitationVerdict(False, (), (), 'INVALID_DECISION_TIMESTAMP_FAIL_CLOSED')
    if not claim_to_source_id:
        return ResearchCitationVerdict(False, (), (), 'EMPTY_RESEARCH_CLAIMS_FAIL_CLOSED')
    if not registered_sources:
        return ResearchCitationVerdict(False, tuple(claim_to_source_id.keys()), (), 'NO_REGISTERED_SOURCES_FAIL_CLOSED')
    max_age_ms = max_source_age_hours * 3_600_000.0
    ungrounded: list[str] = []
    stale: list[str] = []
    for claim, src_id in claim_to_source_id.items():
        sid = (src_id or '').strip()
        meta = registered_sources.get(sid)
        if meta is None or not meta.source_id.strip():
            ungrounded.append(claim)
            continue
        if not math.isfinite(meta.published_at_utc_ms) or meta.published_at_utc_ms > decision_utc_ms:
            ungrounded.append(claim)
            continue
        if (decision_utc_ms - meta.published_at_utc_ms) > max_age_ms:
            stale.append(sid)
    if ungrounded:
        return ResearchCitationVerdict(False, tuple(ungrounded), tuple(stale), f'UNGROUNDED_CLAIM_BLOCK({tuple(ungrounded)})')
    if stale:
        return ResearchCitationVerdict(False, (), tuple(stale), f'STALE_RESEARCH_SOURCE_BLOCK({tuple(stale)})')
    return ResearchCitationVerdict(True, (), (), 'ALL_RESEARCH_FIGURES_GROUNDED_AND_FRESH')
