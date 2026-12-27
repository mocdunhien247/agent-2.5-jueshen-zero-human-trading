from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

@dataclass(frozen=True)
class IcDriftStatus:
    rolling_ic: float
    ic_ir: float
    concept_drift_detected: bool
    capital_scale: float
    reason: str

class RollingIcDriftMonitor:
    """
    Microsoft-Qlib-inspired Online Information Coefficient (IC) & Concept Drift Monitor:
    Tracks correlation between an external AI agent's predicted returns and realized returns.
    Throttles capital allocation automatically when Rolling IC decays into negative territory.
    """

    def __init__(self, window: int = 20, min_samples: int = 8, min_ic_threshold: float = -0.05):
        self.window = max(5, window)
        self.min_samples = max(4, min_samples)
        self.min_ic_threshold = min_ic_threshold
        self._preds: deque[float] = deque(maxlen=self.window)
        self._reals: deque[float] = deque(maxlen=self.window)
        self._ic_history: deque[float] = deque(maxlen=self.window)

    def update(self, predicted_return: float, realized_return: float) -> IcDriftStatus:
        if not math.isfinite(predicted_return) or not math.isfinite(realized_return):
            return IcDriftStatus(0.0, 0.0, True, 0.0, "CORRUPT_IC_INPUT_FAIL_CLOSED")

        self._preds.append(predicted_return)
        self._reals.append(realized_return)
        n = len(self._preds)
        if n < self.min_samples:
            return IcDriftStatus(0.0, 0.0, False, 1.0, "IC_MONITOR_WARMING_UP")

        mean_p = sum(self._preds) / n
        mean_r = sum(self._reals) / n
        cov = sum((p - mean_p) * (r - mean_r) for p, r in zip(self._preds, self._reals))
        var_p = sum((p - mean_p) ** 2 for p in self._preds)
        var_r = sum((r - mean_r) ** 2 for r in self._reals)
        denom = math.sqrt(var_p * var_r)
        ic = (cov / denom) if denom > 1e-12 else 0.0
        self._ic_history.append(ic)

        ic_mean = sum(self._ic_history) / len(self._ic_history)
        ic_std = math.sqrt(sum((x - ic_mean) ** 2 for x in self._ic_history) / max(1, len(self._ic_history)))
        ic_ir = (ic_mean / ic_std) if ic_std > 1e-6 else 0.0

        if ic < self.min_ic_threshold:
            return IcDriftStatus(
                round(ic, 4), round(ic_ir, 4), True, 0.25,
                f"CONCEPT_DRIFT_NEGATIVE_IC_THROTTLE(ic={ic:.3f})"
            )
        return IcDriftStatus(round(ic, 4), round(ic_ir, 4), False, 1.0, "SIGNAL_IC_NOMINAL")
