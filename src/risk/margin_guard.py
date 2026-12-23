from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MarginCheckResult:
    desired_contracts: int
    affordable_contracts: int
    approved_contracts: int
    required_im_vnd: float
    available_margin_vnd: float
    im_rate: float
    status: str
    reason: str


def cap_contracts_by_margin(
    desired_contracts: int,
    available_margin_vnd: float,
    vn30f_points: float,
    im_rate: float = 0.22,
    multiplier_vnd: float = 100_000.0,
    l2_stale_sec: float = 0.0,
    max_stale_sec: float = 5.0,
) -> MarginCheckResult:
    desired = max(0, int(desired_contracts))
    # Fail-closed khi trễ L2/ATC vượt ngưỡng
    if l2_stale_sec >= max_stale_sec:
        return MarginCheckResult(
            desired_contracts=desired,
            affordable_contracts=0,
            approved_contracts=0,
            required_im_vnd=0.0,
            available_margin_vnd=max(0.0, available_margin_vnd),
            im_rate=im_rate,
            status="FAIL_CLOSED_L2_STALE",
            reason=f"L2 stale {l2_stale_sec:.1f}s >= {max_stale_sec:.1f}s",
        )

    unit_im = max(1.0, vn30f_points * multiplier_vnd * max(0.05, im_rate))
    avail = max(0.0, available_margin_vnd)
    affordable = int(avail // unit_im)
    approved = min(desired, affordable)
    required_im = approved * unit_im

    if desired == 0:
        status, reason = "NO_HEDGE", "Desired contracts = 0"
    elif approved < desired:
        status, reason = "CAPPED_BY_IM", f"IM {im_rate:.0%} caps {desired} -> {approved}"
    else:
        status, reason = "APPROVED", f"IM {im_rate:.0%} satisfied"

    return MarginCheckResult(
        desired_contracts=desired,
        affordable_contracts=affordable,
        approved_contracts=approved,
        required_im_vnd=required_im,
        available_margin_vnd=avail,
        im_rate=im_rate,
        status=status,
        reason=reason,
    )
