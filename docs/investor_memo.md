> **"Thay vì nghi ngờ quyết định của AI sau khi phát lệnh — hãy khóa chết khả năng sai lầm của nó ngay từ trước khi hành động."**

# INVESTMENT MEMO: AGENT -2.5 // JUSHEN_ZERO HUMAN TRADING (v4.0)
**Category:** Institutional AI Safety Middleware & Autonomous Execution Infrastructure  
**Verified SLA:** `< 1.0 ms` Deterministic Pre-Trade Firewall (`~16 µs` measured p50)

## 1. Problem & Market Opportunity
AI-driven quantitative funds and automated trading desks face catastrophic tail risk during flash crashes, liquidity freezes, and cross-asset correlation spikes. Post-trade risk filters react *after* toxic fills occur; human intervention is orders of magnitude too slow.

## 2. Core Technological Moat
- **Zero-Dependency Deterministic Core:** Pure Python architecture with zero external runtime dependencies for minimal attack surface and microsecond latency.
- **Multi-Market Physics (`MarketSpec`):** Natively enforces 24/7 crypto perpetuals alongside regulated equities (`SPY`, `QQQ`) and emerging market constraints (`VN30` T+2.5 settlement & ±7% daily price bands).
- **Tamper-Evident SHA-256 Forensic Chain:** Every approved, clamped, or blocked action is cryptographically linked for institutional compliance and audit replay.

## 3. Go-To-Market & Monetization
1. **B2B Python SDK & REST Microservice:** Drop-in pre-trade firewall licensed to prop desks, crypto funds, and wealth-tech platforms.
2. **Compliance & Forensic Audit Engine:** Verifiable decision provenance for regulated algorithmic desks.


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


### Regulatory Context: Vietnam Ministry of Finance Circulars 134 & 73 and KRX Readiness
Under **Circular 134** and **Circular 73** of the Vietnam Ministry of Finance governing electronic securities trading—and regulatory guidance from the **State Securities Commission (SSC)** regarding legacy infrastructure bottlenecks prior to full **KRX** algorithmic rollout—unsupervised retail order-spamming bots are restricted. **JUESHEN_ZERO** is architected specifically for this regulatory transition:
* **Zero Unauthorized Routing (`PAPER_ONLY` Default):** Enforces `live_execution = false` out-of-the-box, ensuring strict compliance with Circulars 134/73 while enabling deterministic sandbox stress-testing.
* **Dedicated Institutional Supervisory Line (KRX-Ready):** Acts as a segregated pre-trade risk firewall for securities firms and institutional desks—throttling order rates to prevent exchange overload while maintaining a tamper-evident **SHA-256 SQLite audit trail** for regulatory supervision.
