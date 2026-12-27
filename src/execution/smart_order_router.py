import math
import threading
from dataclasses import dataclass

@dataclass
class ExecutionPlan:
    strategy: str          # "DIRECT", "TWAP", "ICEBERG", "NONE", or "THROTTLED_OTR"
    slices: int
    slice_size_usd: float
    estimated_slippage_bps: float
    compliance_note: str = "OK"

@dataclass(frozen=True)
class HoseLotPlan:
    even_lot_shares: int
    odd_lot_shares: int
    total_orders: int

class ExchangeInfraComplianceGuard:
    """Enforces exchange Order-to-Trade Ratio (OTR) caps and per-order Cancel/Replace budgets."""

    def __init__(self, max_otr_ratio: float = 10.0, max_modifies_per_order: int = 3):
        self.max_otr_ratio = max(1.0, max_otr_ratio)
        self.max_modifies_per_order = max(1, max_modifies_per_order)
        self._lock = threading.Lock()
        self._new_orders = 0
        self._cancel_replaces = 0
        self._fills = 0
        self._order_mod_counts: dict[str, int] = {}

    @property
    def current_otr(self) -> float:
        with self._lock:
            total_msgs = self._new_orders + self._cancel_replaces
            if total_msgs == 0:
                return 0.0
            return total_msgs / max(1, self._fills)

    def record_new_order(self) -> None:
        with self._lock:
            self._new_orders += 1

    def record_fill(self, count: int = 1) -> None:
        with self._lock:
            self._fills += max(1, count)

    def check_and_record_modify(self, parent_order_id: str, is_emergency_cancel: bool = False) -> tuple[bool, str]:
        with self._lock:
            if is_emergency_cancel:
                self._cancel_replaces += 1
                return True, "EMERGENCY_CANCEL_BYPASS_OK"
            used = self._order_mod_counts.get(parent_order_id, 0)
            if used >= self.max_modifies_per_order:
                return False, f"MODIFY_BUDGET_EXCEEDED({used}/{self.max_modifies_per_order})"
            total_msgs = self._new_orders + self._cancel_replaces + 1
            projected_otr = total_msgs / max(1, self._fills)
            if self._fills > 0 and projected_otr > self.max_otr_ratio:
                return False, f"OTR_CAP_EXCEEDED({projected_otr:.2f}>{self.max_otr_ratio:.2f})"
            self._order_mod_counts[parent_order_id] = used + 1
            self._cancel_replaces += 1
            return True, "OK"

    def can_submit_new_order(self) -> tuple[bool, str]:
        with self._lock:
            total_msgs = self._new_orders + self._cancel_replaces
            if total_msgs < 5:
                return True, "OK"
            otr = total_msgs / max(1, self._fills)
            if otr > self.max_otr_ratio:
                return False, f"OTR_THROTTLED({otr:.2f}>{self.max_otr_ratio:.2f})"
            return True, "OK"

class SmartOrderRouter:
    """Microstructure-adaptive order execution planner with min-slice, HOSE lot split & OTR protection."""

    def __init__(
        self,
        min_slice_usd: float = 10.0,
        max_otr_ratio: float = 10.0,
        max_modifies_per_order: int = 3,
    ):
        self.min_slice_usd = max(1.0, min_slice_usd)
        self.infra_guard = ExchangeInfraComplianceGuard(
            max_otr_ratio=max_otr_ratio,
            max_modifies_per_order=max_modifies_per_order,
        )

    @staticmethod
    def plan_hose_lot_split(total_shares: int) -> HoseLotPlan:
        if total_shares <= 0:
            return HoseLotPlan(0, 0, 0)
        even_lot = (total_shares // 100) * 100
        odd_lot = total_shares % 100
        orders = (1 if even_lot > 0 else 0) + (1 if odd_lot > 0 else 0)
        return HoseLotPlan(even_lot_shares=even_lot, odd_lot_shares=odd_lot, total_orders=orders)

    def plan_execution(
        self, approved_size_usd: float, effective_depth_usd: float, taker_fee_bps: float
    ) -> ExecutionPlan:
        if not math.isfinite(approved_size_usd) or approved_size_usd <= 0.0:
            return ExecutionPlan("NONE", 0, 0.0, 0.0)

        ok_otr, otr_reason = self.infra_guard.can_submit_new_order()
        if not ok_otr:
            return ExecutionPlan("THROTTLED_OTR", 0, 0.0, 0.0, compliance_note=otr_reason)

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
