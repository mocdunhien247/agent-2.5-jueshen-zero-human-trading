from __future__ import annotations
import math
import re
from dataclasses import dataclass
from src.market_physics.global_exchange_registry import GLOBAL_EXCHANGES

_USER_ID_RE = re.compile(r'^USR-[0-9]{5}$')

@dataclass(frozen=True)
class InputContractVerdict:
    valid: bool
    execution_mode: str
    live_execution: bool
    reason: str

def validate_tool_input_conventions(
    operator_id: str,
    exchange_code: str,
    quantity: float,
    execution_mode_requested: str = 'PAPER_ONLY',
) -> InputContractVerdict:
    mode = (execution_mode_requested or '').strip().upper()
    if mode != 'PAPER_ONLY':
        return InputContractVerdict(False, 'PAPER_ONLY', False, 'NON_PAPER_MODE_CONTRACT_REJECTED')
    op = (operator_id or '').strip()
    if not _USER_ID_RE.match(op):
        return InputContractVerdict(False, 'PAPER_ONLY', False, f'INVALID_OPERATOR_ID_CONVENTION({op})')
    ex = (exchange_code or '').strip().upper()
    if ex not in GLOBAL_EXCHANGES:
        return InputContractVerdict(False, 'PAPER_ONLY', False, f'UNKNOWN_EXCHANGE_IN_TOOL_ARGS({ex})')
    if not math.isfinite(quantity) or quantity <= 0.0:
        return InputContractVerdict(False, 'PAPER_ONLY', False, 'NON_POSITIVE_QUANTITY_CONTRACT_REJECTED')
    return InputContractVerdict(True, 'PAPER_ONLY', False, 'INPUT_CONTRACT_HYGIENE_VERIFIED')
