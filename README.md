# AGENT -2.5 JUSHEN_ZERO HUMAN TRADING (v3.0)

**Pre-Emptive Containment & Verifiable Autonomous Execution Architecture (< 3 ms)**

## Core Engineering Premise
> **Jueshen must verify reality and bound the action space BEFORE the AI is permitted to act.**

Unlike traditional trading architectures that allow AI models to generate unconstrained signals prior to post-hoc filtering, **AGENT -2.5 JUSHEN** enforces deterministic pre-action verification and constructs a mathematical **Safe Action Envelope** under **< 3 ms** before invoking policy optimization.

## 5-Layer Architecture
1. **Market Physics (`src/market_physics/`):** Abstracts settlement lag ($T+2.5$), price bands (floor/ceiling), spoofing filters, and effective order-book depth via `MarketSpec`.
2. **Pre-Action Gate & Safe Envelope (`src/safety_gate/`):**
   - `Pre-Action State Verification (< 1.2 ms)`: Screens OOD anomalies, microstructure spoofing, settlement lockups, and MaxDD budget.
   - `Safe Action Envelope (< 0.3 ms)`: Applies action-space masking $\mathcal{A}_{\text{safe}}(s_t)$ prior to AI inference.
   - `Final Deterministic Gate (< 1.5 ms)`: Validates uncertainty (UQ), dynamic slippage budget, and hard kill-switch invariants.
   - `Hysteresis Recovery`: Asymmetric unlock thresholds with graduated canary probing.
3. **Constrained AI Policy (`src/ai_policy/`):** Optimizes strictly within pre-authorized $\mathcal{A}_{\text{safe}}(s_t)$.
4. **Smart Order Router (`src/execution/`):** Microstructure-adaptive execution (TWAP / Iceberg).
5. **Forensic Audit & Chaos Engine (`src/audit/`, `tests/`):** XAI Decision Trace (Proof-of-Guardrail) and adversarial stress testing.
