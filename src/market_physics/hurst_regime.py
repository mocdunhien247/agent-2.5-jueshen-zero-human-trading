from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

@dataclass(frozen=True)
class HurstRegimeEstimate:
    hurst_h: float
    regime_label: str  # "MEAN_REVERTING" | "NEUTRAL_NOISE" | "TRENDING_CASCADE"
    window_samples: int

class RollingHurstEstimator:
    """
    Rolling Hurst Exponent Regime Heuristic (Rescaled Range R/S) with Hysteresis Band.
    Hysteresis prevents flip-flopping in noisy [0.45, 0.65] boundary zones:
    - Enters TRENDING_CASCADE at H > 0.65; exits only when H < 0.60.
    - Enters MEAN_REVERTING at H < 0.45; exits only when H > 0.50.
    """

    def __init__(self, window: int = 32):
        self.window = max(16, window)
        self._prices: deque[float] = deque(maxlen=self.window)
        self._current_regime: str = "NEUTRAL_NOISE"

    @property
    def current_regime(self) -> str:
        return self._current_regime

    def _apply_hysteresis(self, h: float) -> str:
        if self._current_regime == "TRENDING_CASCADE":
            if h < 0.60:
                self._current_regime = "MEAN_REVERTING" if h < 0.45 else "NEUTRAL_NOISE"
        elif self._current_regime == "MEAN_REVERTING":
            if h > 0.50:
                self._current_regime = "TRENDING_CASCADE" if h > 0.65 else "NEUTRAL_NOISE"
        else:
            if h > 0.65:
                self._current_regime = "TRENDING_CASCADE"
            elif h < 0.45:
                self._current_regime = "MEAN_REVERTING"
        return self._current_regime

    def evaluate(self, price: float) -> HurstRegimeEstimate:
        h = self.update(price)
        return HurstRegimeEstimate(
            hurst_h=h,
            regime_label=self._current_regime,
            window_samples=len(self._prices),
        )

    def update(self, price: float) -> float:
        if not math.isfinite(price) or price <= 0.0:
            self._apply_hysteresis(0.5)
            return 0.5
        self._prices.append(price)
        n = len(self._prices)
        if n < 16:
            self._apply_hysteresis(0.5)
            return 0.5
        rets = [math.log(self._prices[i] / self._prices[i - 1]) for i in range(1, n)]
        m = len(rets)
        mean_r = sum(rets) / m
        dev = [r - mean_r for r in rets]
        std_s = math.sqrt(sum(d * d for d in dev) / max(1, m))
        if std_s <= 1e-12:
            h = 0.95 if abs(mean_r) > 1e-9 else 0.5
            self._apply_hysteresis(h)
            return h
        cum_dev = []
        acc = 0.0
        for d in dev:
            acc += d
            cum_dev.append(acc)
        r_range = max(cum_dev) - min(cum_dev)
        if r_range <= 1e-12:
            self._apply_hysteresis(0.5)
            return 0.5
        h = round(max(0.0, min(1.0, math.log(r_range / std_s) / math.log(m))), 4)
        self._apply_hysteresis(h)
        return h
