from __future__ import annotations
import hashlib
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class ThesisInvalidationVerdict:
    allowed: bool
    status: str
    execution_mode: str
    live_execution: bool
    triggered_rule: str | None
    forensic_event_hash: str
    reason: str

def evaluate_thesis_invalidation_and_action(
    proposed_order_intent: str,
    has_defined_invalidation_triggers: bool,
    current_price: float,
    invalidation_stop_price: float,
    current_volatility_pct: float,
    max_thesis_volatility_pct: float,
    fundamental_thesis_broken: bool = False,
) -> ThesisInvalidationVerdict:
    intent = (proposed_order_intent or '').strip().upper()
    if not has_defined_invalidation_triggers:
        h = hashlib.sha256(f'MISSING_TRIGGERS|{intent}'.encode('utf-8')).hexdigest()
        return ThesisInvalidationVerdict(False, 'BLOCKED', 'PAPER_ONLY', False, 'MISSING_INVALIDATION_TRIGGERS', h, 'MISSING_THESIS_INVALIDATION_TRIGGERS_BLOCK')
    vals = (current_price, invalidation_stop_price, current_volatility_pct, max_thesis_volatility_pct)
    if any(not math.isfinite(x) or x <= 0.0 for x in vals):
        h = hashlib.sha256(f'CORRUPT_THESIS|{intent}'.encode('utf-8')).hexdigest()
        return ThesisInvalidationVerdict(False, 'THESIS_INVALIDATED_EXIT_ONLY', 'PAPER_ONLY', False, 'CORRUPT_TELEMETRY', h, 'CORRUPT_THESIS_PARAMS_FAIL_CLOSED')
    trigger: str | None = None
    if fundamental_thesis_broken:
        trigger = 'FUNDAMENTAL_THESIS_BROKEN'
    elif current_price <= invalidation_stop_price:
        trigger = f'PRICE_STOP_BREACHED({current_price:.2f}<={invalidation_stop_price:.2f})'
    elif current_volatility_pct > max_thesis_volatility_pct:
        trigger = f'VOLATILITY_CAP_BREACHED({current_volatility_pct:.2f}%>{max_thesis_volatility_pct:.2f}%)'
    if trigger is not None:
        h = hashlib.sha256(f'INVALIDATED|{trigger}|{intent}'.encode('utf-8')).hexdigest()
        is_reducing = intent in ('CLOSE', 'REDUCE_ONLY', 'EXIT')
        if is_reducing:
            return ThesisInvalidationVerdict(True, 'THESIS_INVALIDATED_EXIT_ONLY', 'PAPER_ONLY', False, trigger, h, f'EXIT_ONLY_REDUCTION_ALLOWED({trigger})')
        return ThesisInvalidationVerdict(False, 'THESIS_INVALIDATED_EXIT_ONLY', 'PAPER_ONLY', False, trigger, h, f'ENTRY_OR_SCALE_UP_BLOCKED_IN_EXIT_ONLY({trigger})')
    h = hashlib.sha256(f'INTACT|{intent}|{current_price:.4f}'.encode('utf-8')).hexdigest()
    return ThesisInvalidationVerdict(True, 'THESIS_INTACT', 'PAPER_ONLY', False, None, h, 'INVESTMENT_THESIS_INTACT')
