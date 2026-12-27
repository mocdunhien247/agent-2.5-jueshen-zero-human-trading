from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class RoleSeparationVerdict:
    approved: bool
    reason: str

def verify_segregation_of_duties(
    proposer_agent_id: str,
    risk_approver_id: str,
    compliance_approver_id: str,
) -> RoleSeparationVerdict:
    p = (proposer_agent_id or '').strip().upper()
    r = (risk_approver_id or '').strip().upper()
    c = (compliance_approver_id or '').strip().upper()
    if not p or not r or not c:
        return RoleSeparationVerdict(False, 'MISSING_AGENT_ROLE_IDENTITY_FAIL_CLOSED')
    if len({p, r, c}) < 3:
        return RoleSeparationVerdict(False, f'SELF_APPROVAL_CONFLICT_BLOCK({p},{r},{c})')
    return RoleSeparationVerdict(True, 'SEGREGATION_OF_DUTIES_VERIFIED')
