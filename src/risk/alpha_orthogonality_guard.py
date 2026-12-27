from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Mapping

@dataclass(frozen=True)
class OrthogonalityVerdict:
    approved: bool
    max_correlation: float
    most_correlated_peer: str | None
    reason: str

def evaluate_alpha_self_correlation(
    peer_correlations: Mapping[str, float],
    max_allowed_corr: float = 0.70,
) -> OrthogonalityVerdict:
    if not peer_correlations:
        return OrthogonalityVerdict(True, 0.0, None, 'FIRST_INDEPENDENT_ALPHA_APPROVED')
    worst_peer = ''
    max_c = -1.0
    for peer, corr in peer_correlations.items():
        if not math.isfinite(corr) or abs(corr) > 1.0:
            return OrthogonalityVerdict(False, 1.0, peer, 'CORRUPT_CORRELATION_VALUE_FAIL_CLOSED')
        if abs(corr) > max_c:
            max_c = abs(corr)
            worst_peer = peer
    if max_c >= max_allowed_corr:
        return OrthogonalityVerdict(
            False, round(max_c, 4), worst_peer,
            f'SELF_CORRELATION_CROWDING_BLOCK(peer={worst_peer},corr={max_c:.2f}>={max_allowed_corr:.2f})'
        )
    return OrthogonalityVerdict(True, round(max_c, 4), worst_peer, 'ALPHA_ORTHOGONALITY_VERIFIED')
