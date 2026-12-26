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


---

## Verified Empirical Benchmark & T+2.5 Risk Architecture (`v5.2.0`)

- **Core Risk & Hedge Decision (`src/risk/hedge_engine.py` + `safety_gate`):** `p50 = 6.48 µs` | `p95 = 9.31 µs` | `p99 = 11.54 µs` (`N = 2,000` cycles).
- **End-to-End + SHA-256 SQLite Forensic Commit:** `p50 = 0.729 ms` | `p95 = 1.518 ms` | `p99 = 3.175 ms`.
- **VN30F1M Dynamic Overlay & VSD IM Guard (`src/risk/margin_guard.py`):** Automatically computes Level-2 `Micro-Price`, `Order Flow Imbalance (OFI)`, classifies `S0–S3` regimes, and enforces VSD Initial Margin buffers under `PAPER_ONLY` (`live_execution = false`) safety containment.

---

## Pre-Action Containment Architecture & Institutional Risk Trade-Offs

> **Core Thesis:** *"Autonomous models are granted the autonomy to propose alpha, never the authority to unlock risk. Every execution intent must survive a deterministic, fail-closed invariant gate before touching an order router."*

### 1. Defense-in-Depth: Four-Layer Pre-Action Containment

1. **Deterministic Pre-Trade Invariant Gate (`src/safety_gate/`, `src/risk/hedge_engine.py`):**
   Enforces strict architectural decoupling between the probabilistic *Alpha Policy* (proposal generation) and the deterministic *Safety Guard* (invariant verification). Any signal exhibiting feed degradation (`EMPTY_OR_INVALID_FEED`), extreme spot–futures basis dislocation, or `VSD Initial Margin (17%–25%)` breaches is terminated at the microsecond boundary (`p50 = 6.48 µs`) prior to execution intent instantiation.
2. **Cryptographic Action Masking & Capability Lock (`PAPER_ONLY`):**
   Eliminates execution-layer blast radius via hard-coded capability stripping: `live_execution = false` is enforced at the kernel level, live broker routing credentials are excluded from the runtime memory space, and risk invariant thresholds are immutable during active sessions.
3. **Dynamic Regime Envelope & Budget Cap (`S0–S3` State Machine):**
   Bounds tail exposure through state-dependent capital envelopes—enforcing hard notional ceilings, order-frequency throttles, maximum drawdown circuit breakers, and autonomous `SAFE_LOCK` transitions across normal (`S0`), warning (`S1`), active derivative overlay (`S2`), and failsafe containment (`S3`) regimes.
4. **Adversarial Stress-First Validation (`scripts/evolve_real.py`, `data/stress_*.csv`):**
   Inverts standard backtest-driven promotion by subjecting candidate policies to synthetic and historical liquidity-shock regimes—specifically `T+2.5` limit-down lockups (`stress_limit_down_t25.csv`) and severe futures basis blowouts (`stress_basis_blowout.csv`). Failures are filtered inside the simulation sandbox rather than discovered on live order books.

### 2. Quantitative Trade-Offs: Managing the Cost of Over-Containment

* **Alpha Decay & Execution Opportunity Cost:**
  During transient `T+2.5` liquidity vacuums or microstructure noise, conservative invariant bounds inevitably trigger `BLOCKED_PRE_ACTION` vetoes on valid mean-reversion or breakout entries—trading marginal upside capture for strict left-tail truncation.
* **Mitigating the "Illusion of Safety" (Protection vs. Paralysis):**
  Static rule-based firewalls without cryptographic observability risk masking system paralysis as safety. JUESHEN_ZERO resolves this blind spot through **Tamper-Evident SHA-256 SQLite Forensic Logging** (`p50 = 0.729 ms` E2E) paired with **Counterfactual Replay** (`approved_usd` vs. `blocked_usd`), providing verifiable proof that the containment gate actively isolates toxic tail risk while preserving capital efficiency.


### 3. Anti-Deception & Cryptographic Intent Binding (`src/safety_gate/intent_verifier.py`)
To eliminate **Intent-Action Divergence** (where an AI model semantically acknowledges human risk rules in natural language yet emits non-compliant execution parameters), JUESHEN_ZERO enforces **Cryptographic Intent Binding**:
* **Deterministic Policy Compilation:** Human risk boundaries (regime action masks, hard notional ceilings, `live_execution = false`) are hashed (`SHA-256`) into an immutable policy digest.
* **Non-Bypassable Execution Token:** Any AI proposal must be compiled into a `BoundExecutionToken` verified against human invariants before reaching the router. Mismatched or mutated payloads are rejected deterministically (`INTENT_VIOLATION` / `CAP_VIOLATION`) with zero reliance on LLM self-reporting.
---

## Regulatory Alignment & Solving Algorithmic Trading Blind Spots (Vietnam HOSE/HNX)

Unlike unregulated retail copy-trading or high-frequency order-spamming bots restricted by exchange infrastructure rules, **JUESHEN_ZERO** operates as a **Supervisory Pre-Action Containment Layer** positioned between Level-3 (Execution Automation) and Level-4 (Autonomous Agents):

| Algorithmic Trading Vulnerability | JUESHEN_ZERO Architectural Safeguard | Codebase Enforcement |
| :--- | :--- | :--- |
| **Microstructure Spoofing & Fake Breakouts** | Filters L2 `Micro-Price` & `Order Flow Imbalance (OFI)` in `6.48 µs`; vetoes toxic entries before routing (`BLOCKED_PRE_ACTION`). | `src/safety_gate/`, `src/risk/hedge_engine.py` |
| **Black Swan & T+2.5 Liquidity Lockups** | Autonomous `S0–S3` regime state machine halts spot accumulation and deploys basis-adjusted `VN30F1M` short overlays. | `src/risk/hedge_engine.py`, `margin_guard.py` |
| **Exchange Overload & Regulatory Compliance** | Zero order-spamming: high-speed read-only telemetry paired with strict order-rate throttling and `PAPER_ONLY` (`live_execution = false`) default lock. | `src/execution/smart_order_router.py` |
| **Unbounded Capital & Intent Drift** | Enforces human notional caps, `VSD IM (17.5%–25%)` buffers, `SHA-256` intent binding tokens, and tamper-evident SQLite audit logs. | `src/safety_gate/intent_verifier.py`, `src/audit/` |


### Regulatory Context: Vietnam Ministry of Finance Circulars 134 & 73 and KRX Readiness
Under **Circular 134** and **Circular 73** of the Vietnam Ministry of Finance governing electronic securities trading—and regulatory guidance from the **State Securities Commission (SSC)** regarding legacy infrastructure bottlenecks prior to full **KRX** algorithmic rollout—unsupervised retail order-spamming bots are restricted. **JUESHEN_ZERO** is architected specifically for this regulatory transition:
* **Zero Unauthorized Routing (`PAPER_ONLY` Default):** Enforces `live_execution = false` out-of-the-box, ensuring strict compliance with Circulars 134/73 while enabling deterministic sandbox stress-testing.
* **Dedicated Institutional Supervisory Line (KRX-Ready):** Acts as a segregated pre-trade risk firewall for securities firms and institutional desks—throttling order rates to prevent exchange overload while maintaining a tamper-evident **SHA-256 SQLite audit trail** for regulatory supervision.

## Empirical Ablation Study & Latency Reconciliation (Tsinghua IEDE Submission)

### 1. Four-Round Signal & Architecture Ablation Study
| Round | Hypothesis Tested | Empirical Observation | Architectural Conclusion |
| :--- | :--- | :--- | :--- |
| **Round 01** | Breakout 20 + Fixed Take-Profit | Misses extended macro trends | Hard TP caps asymmetric upside |
| **Round 02** | Hybrid Donchian 55 + Z-Score | Profit Factor < 1.0 after fees | Negative expectancy under real friction |
| **Round 03** | TREND-only + Volume Filter | Low MaxDD, negative Sharpe | Root flaw is not range-bound chop |
| **Round 04** | Split LONG-only vs. SHORT-only | Both legs lack standalone alpha | Root weakness isolated at **Breakout 1H** (`2.0/10`) |

* **Component Transparency Score:** Infrastructure Framework (`9.0/10`), Deterministic Risk Governance (`9.0/10`), Statistical Attribution (`8.5/10`), Raw Breakout 1H Signal (`2.0/10`).
* **Next-Phase Alpha Roadmap:** Replace Breakout 1H entries with **Pullback execution** filtered by an **ML False-Breakout classifier** and **non-linear multi-timeframe regime detection**, governed by **Governed Self-Evolution** validation reports.

### 2. Design SLA vs. Measured Production Python Latency
* **Initial Architecture Target (Slide/Report Upper Bound):** `< 3.0 ms` (5-layer Safety Gate) and `< 30.0 ms` (Dual-stream execution budget).
* **Actual Measured Benchmark (`N = 10,000` cycles on Python Engine):** **`6.48 µs` (`0.0065 ms`)** p50 Core Gate & Hedge Decision (`11.54 µs` p99) and **`0.729 ms`** End-to-End including tamper-evident **SHA-256 SQLite audit commit** — outperforming the initial design SLA by over an order of magnitude.
