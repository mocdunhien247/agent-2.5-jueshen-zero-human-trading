from __future__ import annotations
from dataclasses import dataclass
from types import MappingProxyType

@dataclass(frozen=True)
class SkillSpec:
    skill_id: str
    allowed_tools: frozenset[str]
    read_only_only: bool = True

_BUILTIN_SKILLS: dict[str, SkillSpec] = {
    'AUDITOR_SKILL': SkillSpec('AUDITOR_SKILL', frozenset({'VERIFY_AUDIT_CHAIN', 'READ_REGIME_MATRIX'}), True),
    'RISK_GATE_SKILL': SkillSpec('RISK_GATE_SKILL', frozenset({'SIMULATE_PAPER_ORDER', 'GET_VENUE_SESSION'}), True),
    'COUNCIL_BRIEF_SKILL': SkillSpec('COUNCIL_BRIEF_SKILL', frozenset({'RENDER_FORENSIC_BRIEF', 'READ_XAI_WEIGHTS'}), True),
}

@dataclass(frozen=True)
class SkillInvocationVerdict:
    allowed: bool
    skill_id: str
    tool_name: str
    reason: str

class ImmutableSkillRegistry:
    def __init__(self, extra_skills: dict[str, SkillSpec] | None = None) -> None:
        merged = dict(_BUILTIN_SKILLS)
        if extra_skills:
            for k, spec in extra_skills.items():
                key = (k or '').strip().upper()
                if key in merged:
                    raise ValueError(f'RUNTIME_OVERRIDE_OF_BUILTIN_SKILL_FORBIDDEN({key})')
                if not spec.read_only_only or not spec.allowed_tools:
                    raise ValueError(f'PRIVILEGED_OR_EMPTY_SKILL_SCOPE_REJECTED({key})')
                merged[key] = spec
        self._registry = MappingProxyType(merged)

    def authorize_invocation(self, skill_id: str, tool_name: str) -> SkillInvocationVerdict:
        sid = (skill_id or '').strip().upper()
        tool = (tool_name or '').strip().upper()
        spec = self._registry.get(sid)
        if spec is None:
            return SkillInvocationVerdict(False, sid or 'UNKNOWN', tool or 'UNKNOWN', 'UNREGISTERED_SKILL_FAIL_CLOSED')
        if tool not in spec.allowed_tools:
            return SkillInvocationVerdict(False, sid, tool or 'UNKNOWN', f'SKILL_OUT_OF_SCOPE_TOOL_BLOCK({sid}->{tool})')
        return SkillInvocationVerdict(True, sid, tool, 'SKILL_INVOCATION_AUTHORIZED')
