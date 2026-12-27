from __future__ import annotations
from dataclasses import dataclass
from typing import Sequence

_REQUIRED_STAGES = ('ALPHA_INSIGHT', 'PORTFOLIO_TARGET', 'RISK_OVERLAY', 'EXECUTION_PLAN')

@dataclass(frozen=True)
class PipelineIntegrityVerdict:
    valid: bool
    missing_stages: tuple[str, ...]
    reason: str

def verify_lean_framework_pipeline_trace(completed_stages: Sequence[str]) -> PipelineIntegrityVerdict:
    normalized = tuple((s or '').strip().upper() for s in completed_stages)
    missing = tuple(req for req in _REQUIRED_STAGES if req not in normalized)
    if missing:
        return PipelineIntegrityVerdict(False, missing, f'BYPASSED_FRAMEWORK_STAGES({missing})')
    positions = [normalized.index(req) for req in _REQUIRED_STAGES]
    if positions != sorted(positions):
        return PipelineIntegrityVerdict(False, (), 'OUT_OF_ORDER_FRAMEWORK_PIPELINE')
    return PipelineIntegrityVerdict(True, (), 'LEAN_FRAMEWORK_PIPELINE_VERIFIED')
