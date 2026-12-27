from __future__ import annotations

import math
from dataclasses import dataclass

@dataclass(frozen=True)
class BasisCointegrationStatus:
    basis_pct: float
    z_score: float
    structural_break: bool
    reason: str

class BasisCointegrationMonitor:
    """
    ML4T Ch.09 Online Cointegration Spread Z-Score Tracker (O(1) EWMA moments).
    Detects statistical breakdown between Spot (VN30) and Futures (VN30F1M).
    """

    def __init__(self, alpha: float = 0.05, z_threshold: float = 3.0, min_samples: int = 10):
        self.alpha = max(0.005, min(0.5, alpha))
        self.z_threshold = max(1.5, z_threshold)
        self.min_samples = max(3, min_samples)
        self._mean: float = 0.0
        self._var: float = 1e-6
        self._count: int = 0

    def update(self, spot: float, future_points: float, index_scale: float = 100.0) -> BasisCointegrationStatus:
        if not all(math.isfinite(x) and x > 0.0 for x in (spot, future_points, index_scale)):
            return BasisCointegrationStatus(0.0, 999.0, True, "INVALID_BASIS_INPUT_FAIL_CLOSED")

        normalized_fut = future_points * index_scale
        basis = (normalized_fut - spot) / spot

        if self._count == 0:
            self._mean = basis
            self._var = 1e-6
            self._count = 1
            return BasisCointegrationStatus(round(basis, 6), 0.0, False, "WARMING_UP")

        diff = basis - self._mean
        std = math.sqrt(max(1e-8, self._var))
        z = diff / std

        self._mean = self._mean + self.alpha * diff
        self._var = (1.0 - self.alpha) * (self._var + self.alpha * diff * diff)
        self._count += 1

        if self._count > self.min_samples and abs(z) >= self.z_threshold:
            return BasisCointegrationStatus(round(basis, 6), round(z, 3), True, f"BASIS_COINTEGRATION_BREAK(z={z:.2f})")
        return BasisCointegrationStatus(round(basis, 6), round(z, 3), False, "COINTEGRATED_NORMAL")
