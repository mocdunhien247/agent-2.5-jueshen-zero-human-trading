from __future__ import annotations

import math

class KalmanMicroPriceFilter:
    """
    ML4T Ch.04 1D Scalar Kalman Filter for Micro-Price Denoising (O(1), zero external deps).
    Filters bid-ask bounce microstructure noise to prevent false S1/S2 regime whipsaws.
    """

    def __init__(self, process_variance: float = 1e-4, measurement_variance: float = 1e-2):
        self.q = max(1e-9, process_variance)
        self.r = max(1e-9, measurement_variance)
        self._x: float | None = None
        self._p: float = 1.0

    @property
    def estimate(self) -> float | None:
        return self._x

    def update(self, observed_micro_price: float) -> float:
        if not math.isfinite(observed_micro_price) or observed_micro_price <= 0.0:
            return self._x if self._x is not None else 0.0
        if self._x is None:
            self._x = observed_micro_price
            self._p = self.r
            return self._x

        # Predict step
        p_pred = self._p + self.q
        # Update step (Kalman Gain)
        k = p_pred / (p_pred + self.r)
        self._x = self._x + k * (observed_micro_price - self._x)
        self._p = (1.0 - k) * p_pred
        return self._x
