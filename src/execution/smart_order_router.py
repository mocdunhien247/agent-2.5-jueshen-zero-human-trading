import math
from dataclasses import dataclass

@dataclass
class ExecutionPlan:
    strategy: str          # "DIRECT", "TWAP", or "ICEBERG"
    slices: int
    slice_size_usd: float
    estimated_slippage_bps: float

class SmartOrderRouter:
    """Microstructure-adaptive order execution planner with exchange min-notional protection."""

    def __init__(self, min_slice_usd: float = 10.0):
        self.min_slice_usd = max(1.0, min_slice_usd)

    def plan_execution(
        self, approved_size_usd: float, effective_depth_usd: float, taker_fee_bps: float
    ) -> ExecutionPlan:
        if not math.isfinite(approved_size_usd) or approved_size_usd <= 0.0:
            return ExecutionPlan("NONE", 0, 0.0, 0.0)

        safe_depth = effective_depth_usd if (math.isfinite(effective_depth_usd) and effective_depth_usd > 0.0) else 1.0
        safe_fee = taker_fee_bps if (math.isfinite(taker_fee_bps) and taker_fee_bps >= 0.0) else 10.0

        participation_rate = approved_size_usd / safe_depth
        max_viable_slices = max(1, int(approved_size_usd // self.min_slice_usd))

        if participation_rate <= 0.02 or max_viable_slices == 1:
            return ExecutionPlan("DIRECT", 1, round(approved_size_usd, 2), round(safe_fee + 1.5, 2))
        elif participation_rate <= 0.06:
            slices = min(4, max_viable_slices)
            return ExecutionPlan("TWAP", slices, round(approved_size_usd / slices, 2), round(safe_fee + 3.0, 2))
        else:
            slices = min(8, max_viable_slices)
            return ExecutionPlan("ICEBERG", slices, round(approved_size_usd / slices, 2), round(safe_fee + 4.5, 2))
