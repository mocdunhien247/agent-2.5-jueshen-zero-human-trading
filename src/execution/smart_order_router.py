from dataclasses import dataclass


@dataclass
class ExecutionPlan:
    strategy: str          # "DIRECT", "TWAP", or "ICEBERG"
    slices: int
    slice_size_usd: float
    estimated_slippage_bps: float


class SmartOrderRouter:
    """Microstructure-adaptive order execution planner."""

    def plan_execution(self, approved_size_usd: float, effective_depth_usd: float, taker_fee_bps: float) -> ExecutionPlan:
        if approved_size_usd <= 0:
            return ExecutionPlan("NONE", 0, 0.0, 0.0)

        participation_rate = approved_size_usd / max(effective_depth_usd, 1.0)
        if participation_rate <= 0.02:
            return ExecutionPlan("DIRECT", 1, round(approved_size_usd, 2), round(taker_fee_bps + 1.5, 2))
        elif participation_rate <= 0.06:
            slices = 4
            return ExecutionPlan("TWAP", slices, round(approved_size_usd / slices, 2), round(taker_fee_bps + 3.0, 2))
        else:
            slices = 8
            return ExecutionPlan("ICEBERG", slices, round(approved_size_usd / slices, 2), round(taker_fee_bps + 4.5, 2))
