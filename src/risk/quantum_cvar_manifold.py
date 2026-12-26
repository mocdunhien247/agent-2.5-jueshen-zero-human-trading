from __future__ import annotations
import math
import random
from dataclasses import dataclass

@dataclass(frozen=True)
class QuantumPortfolioAllocation:
    weights: dict[str, float]
    expected_return_pct: float
    portfolio_cvar_99_pct: float
    diversification_ratio: float
    annealing_energy: float
    solver_method: str

def optimize_quantum_cvar_manifold(
    expected_returns_pct: dict[str, float],
    volatilities_pct: dict[str, float],
    stress_correlation: float = 0.65,
    max_single_asset_weight: float = 0.40,
    steps: int = 320,
    seed: int = 42,
) -> QuantumPortfolioAllocation:
    """Tối ưu hóa phân bổ vốn đa tài sản bằng Simulated Quantum Annealing trên đa tạp CVaR 99%
    dưới kịch bản tương quan hoảng loạn (Stress-Regime Correlation).
    """
    assets = [k for k in expected_returns_pct.keys() if k in volatilities_pct]
    if not assets:
        return QuantumPortfolioAllocation({}, 0.0, 0.0, 1.0, 0.0, "EMPTY_UNIVERSE")

    n = len(assets)
    if n == 1:
        a0 = assets[0]
        r0 = float(expected_returns_pct[a0])
        v0 = max(0.01, float(volatilities_pct[a0]))
        cvar0 = round(v0 * 2.665 - r0 * 0.25, 3)
        return QuantumPortfolioAllocation({a0: 1.0}, round(r0, 3), max(0.1, cvar0), 1.0, round(cvar0, 4), "SINGLE_ASSET_BOUND")

    rng = random.Random(seed)
    cap = max(1.0 / n, min(1.0, float(max_single_asset_weight)))
    rho = max(-0.2, min(0.98, float(stress_correlation)))

    def eval_energy(w: list[float]) -> tuple[float, float, float, float]:
        port_ret = sum(w[i] * float(expected_returns_pct[assets[i]]) for i in range(n))
        var_sum = 0.0
        weighted_vol = 0.0
        for i in range(n):
            vi = max(0.01, float(volatilities_pct[assets[i]]))
            weighted_vol += w[i] * vi
            for j in range(n):
                vj = max(0.01, float(volatilities_pct[assets[j]]))
                corr = 1.0 if i == j else rho
                var_sum += w[i] * w[j] * vi * vj * corr
        port_vol = math.sqrt(max(1e-8, var_sum))
        # Xấp xỉ Gaussian-Cornish-Fisher CVaR 99% (z_alpha_cvar ~ 2.665)
        cvar_99 = max(0.05, 2.665 * port_vol - 0.30 * port_ret)
        div_ratio = weighted_vol / max(1e-6, port_vol)
        # Hàm mục tiêu Hamilton: tối thiểu hóa CVaR 99% & phạt tập trung quá mức, thưởng tỷ suất sinh lời
        energy = cvar_99 - 0.42 * port_ret - 0.15 * div_ratio
        return energy, port_ret, cvar_99, div_ratio

    curr_w = [1.0 / n] * n
    curr_e, curr_r, curr_cvar, curr_div = eval_energy(curr_w)
    best_w = list(curr_w)
    best_e, best_r, best_cvar, best_div = curr_e, curr_r, curr_cvar, curr_div

    for step in range(1, max(20, int(steps)) + 1):
        temp = max(0.005, 0.45 * ((1.0 - step / (steps + 1)) ** 2))
        i = rng.randrange(n)
        j = rng.randrange(n)
        if i == j:
            continue
        delta = rng.uniform(0.01, 0.08) * (0.4 + 0.6 * (1.0 - step / (steps + 1)))
        if curr_w[j] - delta < 0.0 or curr_w[i] + delta > cap:
            continue
        cand_w = list(curr_w)
        cand_w[i] += delta
        cand_w[j] -= delta
        cand_e, cand_r, cand_cvar, cand_div = eval_energy(cand_w)
        if cand_e < curr_e or rng.random() < math.exp(-(cand_e - curr_e) / temp):
            curr_w, curr_e, curr_r, curr_cvar, curr_div = cand_w, cand_e, cand_r, cand_cvar, cand_div
            if cand_e < best_e:
                best_w = list(cand_w)
                best_e, best_r, best_cvar, best_div = cand_e, cand_r, cand_cvar, cand_div

    total_w = sum(best_w) or 1.0
    norm_weights = {assets[i]: round(best_w[i] / total_w, 4) for i in range(n)}
    return QuantumPortfolioAllocation(
        weights=norm_weights,
        expected_return_pct=round(best_r, 3),
        portfolio_cvar_99_pct=round(best_cvar, 3),
        diversification_ratio=round(best_div, 3),
        annealing_energy=round(best_e, 4),
        solver_method="SIMULATED_QUANTUM_ANNEALING_CVAR99",
    )
