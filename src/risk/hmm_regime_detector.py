from __future__ import annotations

import math

class OnlineTwoStateHMM:
    """
    QuantConnect-inspired 2-State Hidden Markov Regime Filter (Calm vs. Stress) in O(1).
    Computes filtered posterior probability P(State=STRESS | return_t) via Bayes rule.
    """

    def __init__(
        self,
        p_stay_calm: float = 0.96,
        p_stay_stress: float = 0.90,
        sigma_calm: float = 0.004,
        sigma_stress: float = 0.020,
    ):
        self.a00 = max(0.5, min(0.999, p_stay_calm))
        self.a11 = max(0.5, min(0.999, p_stay_stress))
        self.s0 = max(1e-5, sigma_calm)
        self.s1 = max(self.s0 * 1.5, sigma_stress)
        self._p_stress: float = 0.05

    @property
    def stress_probability(self) -> float:
        return round(self._p_stress, 4)

    @staticmethod
    def _gaussian_pdf(x: float, sigma: float) -> float:
        z = x / sigma
        return math.exp(-0.5 * z * z) / (sigma * math.sqrt(2.0 * math.pi))

    def update(self, step_return: float) -> float:
        if not math.isfinite(step_return):
            self._p_stress = 1.0
            return 1.0
        # Prior transition
        prior_stress = self._p_stress * self.a11 + (1.0 - self._p_stress) * (1.0 - self.a00)
        prior_calm = 1.0 - prior_stress

        # Emission likelihood
        lik_calm = self._gaussian_pdf(step_return, self.s0)
        lik_stress = self._gaussian_pdf(step_return, self.s1)

        num = prior_stress * lik_stress
        den = num + prior_calm * lik_calm
        self._p_stress = (num / den) if den > 1e-18 else 1.0
        return self.stress_probability
