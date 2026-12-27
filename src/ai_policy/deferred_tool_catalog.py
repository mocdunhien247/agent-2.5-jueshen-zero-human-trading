from __future__ import annotations
import hashlib
import hmac
from dataclasses import dataclass

@dataclass(frozen=True)
class DeferredToolSpec:
    name: str
    description: str
    defer_loading: bool
    allowed_callers: frozenset[str]

_TOOL_SPECS: dict[str, DeferredToolSpec] = {
    'GET_REGIME_MATRIX': DeferredToolSpec('GET_REGIME_MATRIX', 'Read S0-S3 regime matrix', False, frozenset({'DIRECT_LLM', 'PROGRAMMATIC_SANDBOX'})),
    'VERIFY_AUDIT_CHAIN': DeferredToolSpec('VERIFY_AUDIT_CHAIN', 'Verify SHA-256 ledger integrity', False, frozenset({'DIRECT_LLM', 'PROGRAMMATIC_SANDBOX'})),
    'BATCH_SCAN_19_VENUES': DeferredToolSpec('BATCH_SCAN_19_VENUES', 'Scan 19 exchanges in batch', True, frozenset({'PROGRAMMATIC_SANDBOX'})),
    'SIMULATE_PAPER_ORDER': DeferredToolSpec('SIMULATE_PAPER_ORDER', 'Simulate paper order pre-trade', True, frozenset({'DIRECT_LLM'})),
}

@dataclass(frozen=True)
class ToolDiscoveryVerdict:
    allowed: bool
    execution_mode: str
    live_execution: bool
    reason: str

class SessionToolDiscoveryLedger:
    def __init__(self, session_id: str, secret_salt: str = 'jueshen-tool-discovery-salt') -> None:
        self.session_id = (session_id or '').strip()
        self._salt = secret_salt
        self._grants: dict[str, str] = {}

    def _sign_grant(self, tool_name: str) -> str:
        msg = f'{self.session_id}:{tool_name}'.encode('utf-8')
        return hmac.new(self._salt.encode('utf-8'), msg, hashlib.sha256).hexdigest()[:24]

    def discover(self, query: str, current_regime: str = 'S0') -> tuple[str, ...]:
        reg = (current_regime or 'S3').strip().upper()
        if reg in ('S2', 'S3') or not self.session_id:
            return ()
        q = (query or '').strip().lower()
        if not q:
            return ()
        matched: list[str] = []
        for spec in _TOOL_SPECS.values():
            if spec.defer_loading and (q in spec.name.lower() or q in spec.description.lower()):
                self._grants[spec.name] = self._sign_grant(spec.name)
                matched.append(spec.name)
        return tuple(matched)

    def authorize_call(self, tool_name: str, caller_type: str, current_regime: str = 'S0') -> ToolDiscoveryVerdict:
        tname = (tool_name or '').strip().upper()
        caller = (caller_type or '').strip().upper()
        reg = (current_regime or 'S3').strip().upper()
        spec = _TOOL_SPECS.get(tname)
        if spec is None:
            return ToolDiscoveryVerdict(False, 'PAPER_ONLY', False, f'UNKNOWN_TOOL_FAIL_CLOSED({tname})')
        if spec.defer_loading:
            if reg in ('S2', 'S3'):
                return ToolDiscoveryVerdict(False, 'PAPER_ONLY', False, f'DEFERRED_TOOL_LOCKED_IN_REGIME({reg})')
            grant = self._grants.get(tname, '')
            if not grant or not hmac.compare_digest(grant, self._sign_grant(tname)):
                return ToolDiscoveryVerdict(False, 'PAPER_ONLY', False, f'UNVERIFIED_SESSION_DISCOVERY_BLOCK({tname})')
        if caller not in spec.allowed_callers:
            return ToolDiscoveryVerdict(False, 'PAPER_ONLY', False, f'UNAUTHORIZED_CALLER_TYPE({caller}->{tname})')
        return ToolDiscoveryVerdict(True, 'PAPER_ONLY', False, 'SESSION_TOOL_CONTRACT_AUTHORIZED')
