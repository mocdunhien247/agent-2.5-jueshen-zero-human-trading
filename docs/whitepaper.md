# TECHNICAL WHITEPAPER (v4.0)
## AGENT -2.5 // JUSHEN_ZERO HUMAN TRADING
### Deterministic Pre-Action Containment & Verifiable Autonomous Execution Under < 1.0 ms

## 1. Core Engineering Premise
Autonomous trading agents fail primarily from unbounded policy execution during out-of-distribution (OOD) regime shifts, order-book spoofing, and venue-specific settlement friction (e.g., T+2.5 capital lockup). **Jueshen** enforces a strict architectural invariant:
> **Verify market physics and bound the safe action space BEFORE the AI policy is permitted to evaluate or route an order.**

## 2. Sub-Millisecond Execution Pipeline (< 1.0 ms SLA)

| Pipeline Stage | Target Budget | Measured p50 | Deterministic Responsibility |
| :--- | :---: | :---: | :--- |
| **1. Pre-Action Safety Gate** | `<= 0.40 ms` | `~0.008 ms` | Screens OOD score, spoofing ratio, T+2.5 lockup, price-band proximity, and cross-asset contagion (`ContagionGuard`). |
| **2. Safe Action Envelope** | `<= 0.10 ms` | `~0.002 ms` | Generates binary action mask and maximum position cap (`max_position_usd`). |
| **3. Constrained AI Policy** | *Async* | — | Evaluates RL/LLM policy strictly inside `SafeActionEnvelope` penalized by epistemic uncertainty (`UQ`). |
| **4. Smart Order Router & Audit** | `<= 0.50 ms` | `~0.006 ms` | Slices orders via adaptive TWAP/Iceberg and seals decision trace into a SHA-256 hash chain. |

## 3. Hysteresis Recovery & Canary Probing
- **Asymmetric Hysteresis:** Locks at `OOD > 0.70`; unlocks only when `OOD <= 0.45` across consecutive verified ticks.
- **Graduated Canary Scaling:** Restores capital allocation progressively (`15% -> 40% -> 100%`) while monitoring live slippage.
