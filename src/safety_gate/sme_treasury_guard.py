from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class SmeTreasuryCheckResult:
    approved: bool
    allocation_ratio_pct: float
    max_allowed_ratio_pct: float
    remaining_budget_vnd: float
    reason: str

def evaluate_sme_treasury_allocation(
    idle_working_capital_vnd: float,
    current_equity_exposure_vnd: float,
    proposed_order_vnd: float,
    max_treasury_allocation_pct: float = 20.0,
    is_leveraged_or_margin: bool = False,
) -> SmeTreasuryCheckResult:
    '''Kiểm duyệt giải ngân ngân quỹ doanh nghiệp SME: cấm margin và khóa trần tỷ trọng trên vốn lưu động nhàn rỗi.'''
    vals = (idle_working_capital_vnd, current_equity_exposure_vnd, proposed_order_vnd, max_treasury_allocation_pct)
    if not all(math.isfinite(float(x)) for x in vals) or idle_working_capital_vnd <= 0 or proposed_order_vnd <= 0:
        return SmeTreasuryCheckResult(False, 0.0, max_treasury_allocation_pct, 0.0, 'INVALID_TREASURY_INPUT')

    if is_leveraged_or_margin:
        return SmeTreasuryCheckResult(False, 0.0, max_treasury_allocation_pct, 0.0, 'SME_TREASURY_MARGIN_FORBIDDEN')

    max_cap_vnd = idle_working_capital_vnd * (max_treasury_allocation_pct / 100.0)
    projected_vnd = max(0.0, current_equity_exposure_vnd) + proposed_order_vnd
    projected_pct = (projected_vnd / idle_working_capital_vnd) * 100.0
    remaining = max(0.0, max_cap_vnd - max(0.0, current_equity_exposure_vnd))

    if projected_vnd > max_cap_vnd + 1e-6:
        return SmeTreasuryCheckResult(
            False,
            round(projected_pct, 2),
            max_treasury_allocation_pct,
            round(remaining, 0),
            f'SME_TREASURY_CAP_EXCEEDED({projected_pct:.1f}% > {max_treasury_allocation_pct:.1f}%)',
        )

    return SmeTreasuryCheckResult(
        True,
        round(projected_pct, 2),
        max_treasury_allocation_pct,
        round(max_cap_vnd - projected_vnd, 0),
        'SME_TREASURY_APPROVED',
    )
