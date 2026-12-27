from __future__ import annotations
import hashlib
import hmac
import math
from dataclasses import dataclass

_READ_ONLY_ACTIONS = frozenset({'READ_ONLY', 'QUERY_TELEMETRY', 'AUDIT_VERIFY'})

@dataclass(frozen=True)
class HumanApprovalVerdict:
    approved: bool
    status: str
    execution_mode: str
    live_execution: bool
    reason: str

def compute_action_intent_hash(action_type: str, payload_canonical: str) -> str:
    raw = f'{(action_type or "").strip().upper()}|{payload_canonical or ""}'.encode('utf-8')
    return hashlib.sha256(raw).hexdigest()

def issue_single_use_approval_token(
    intent_hash: str,
    expires_at_ms: float,
    secret_salt: str = 'jueshen-local-hitl-salt',
) -> str:
    msg = f'{intent_hash}:{int(expires_at_ms)}'.encode('utf-8')
    sig = hmac.new(secret_salt.encode('utf-8'), msg, hashlib.sha256).hexdigest()[:24]
    return f'{int(expires_at_ms)}:{sig}'

class HumanInTheLoopGate:
    def __init__(self, secret_salt: str = 'jueshen-local-hitl-salt') -> None:
        self._salt = secret_salt
        self._consumed_tokens: set[str] = set()

    def evaluate(
        self,
        action_type: str,
        payload_canonical: str,
        now_utc_ms: float,
        approval_token: str | None = None,
        request_live_execution: bool = False,
    ) -> HumanApprovalVerdict:
        if request_live_execution:
            return HumanApprovalVerdict(False, 'BLOCKED', 'PAPER_ONLY', False, 'LIVE_EXECUTION_UNCONDITIONALLY_FORBIDDEN')
        act = (action_type or '').strip().upper()
        if not act or not math.isfinite(now_utc_ms):
            return HumanApprovalVerdict(False, 'BLOCKED', 'PAPER_ONLY', False, 'INVALID_HITL_REQUEST_FAIL_CLOSED')
        if act in _READ_ONLY_ACTIONS:
            return HumanApprovalVerdict(True, 'APPROVED_READ_ONLY', 'PAPER_ONLY', False, 'READ_ONLY_EXEMPT')
        if not approval_token or ':' not in approval_token:
            return HumanApprovalVerdict(False, 'PENDING_HUMAN_APPROVAL', 'PAPER_ONLY', False, f'HITL_TOKEN_REQUIRED({act})')
        if approval_token in self._consumed_tokens:
            return HumanApprovalVerdict(False, 'BLOCKED', 'PAPER_ONLY', False, 'REPLAY_APPROVAL_TOKEN_REJECTED')
        exp_str, _ = approval_token.split(':', 1)
        try:
            exp_ms = float(exp_str)
        except ValueError:
            return HumanApprovalVerdict(False, 'BLOCKED', 'PAPER_ONLY', False, 'MALFORMED_TOKEN_EXPIRY')
        if now_utc_ms > exp_ms:
            return HumanApprovalVerdict(False, 'BLOCKED', 'PAPER_ONLY', False, 'EXPIRED_APPROVAL_TOKEN_REJECTED')
        intent_hash = compute_action_intent_hash(act, payload_canonical)
        expected = issue_single_use_approval_token(intent_hash, exp_ms, self._salt)
        if not hmac.compare_digest(approval_token, expected):
            return HumanApprovalVerdict(False, 'BLOCKED', 'PAPER_ONLY', False, 'INTENT_HASH_TOKEN_MISMATCH')
        self._consumed_tokens.add(approval_token)
        return HumanApprovalVerdict(True, 'APPROVED_PAPER_ONLY', 'PAPER_ONLY', False, 'SINGLE_USE_HITL_VERIFIED')
