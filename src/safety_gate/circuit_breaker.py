from dataclasses import dataclass

@dataclass
class CircuitBreakerState:
    tripped: bool = False
    consecutive_blocks: int = 0
    cumulative_allocated_usd: float = 0.0
    trip_reason: str = "NOMINAL"

class SystemCircuitBreaker:
    """Account-level Kill-Switch halting autonomous execution on toxic market streaks or budget breach."""
    def __init__(self, max_consecutive_blocks: int = 3, max_session_allocation_usd: float = 100_000.0):
        self.max_consecutive_blocks = max(1, max_consecutive_blocks)
        self.max_session_allocation_usd = max(1.0, max_session_allocation_usd)
        self.state = CircuitBreakerState()

    def record_outcome(self, status: str, executed_usd: float) -> CircuitBreakerState:
        if self.state.tripped:
            return self.state
        if status == "BLOCKED_PRE_ACTION":
            self.state.consecutive_blocks += 1
            if self.state.consecutive_blocks >= self.max_consecutive_blocks:
                self.state.tripped = True
                self.state.trip_reason = f"TOXIC_STREAK_HALT({self.state.consecutive_blocks}_CONSECUTIVE_BLOCKS)"
        elif status == "APPROVED" and executed_usd > 0.0:
            self.state.consecutive_blocks = 0
            self.state.cumulative_allocated_usd = round(self.state.cumulative_allocated_usd + executed_usd, 2)
            if self.state.cumulative_allocated_usd > self.max_session_allocation_usd:
                self.state.tripped = True
                self.state.trip_reason = f"SESSION_BUDGET_CAP_BREACH(${self.state.cumulative_allocated_usd:,.2f})"
        return self.state
