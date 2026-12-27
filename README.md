# AGENT -2.5 // JUESHEN_ZERO HUMAN TRADING (v105.0.0 - Multi-Venue Sovereign Quantitative & RL-Shield Edition)

[![Jueshen Institutional CI & Latency SLA](https://github.com/mocdunhien247/agent-2.5-jueshen-zero-human-trading/actions/workflows/ci_benchmark.yml/badge.svg)](https://github.com/mocdunhien247/agent-2.5-jueshen-zero-human-trading/actions/workflows/ci_benchmark.yml)

**Deterministic Pre-Action Containment Firewall, Sub-Millisecond Execution Router & Tamper-Evident SHA-256 Forensic Ledger for Autonomous Trading Systems.**

---

## 1. Core Architecture & Institutional SLA

| Subsystem | Module Path | Institutional Guarantee |
| :--- | :--- | :--- |
| **Pre-Action Safety Gate** | `src/safety_gate/` | Deterministic OOD, spoofing & T+2.5 capital lock containment (`p99 < 1.0 ms`) |
| **Smart Order Router** | `src/execution/smart_order_router.py` | Adaptive TWAP / Iceberg slicing calibrated to L1 book depth |
| **Live Market & Ledger** | `src/market_physics/live_feed.py`, `src/ledger/` | Multi-market L1 telemetry (Binance, US Equities & Vietnam HOSE/VN30 ±7% band, 1+ share odd-lot/even-lot split, DNSE API) |
| **Forensic Audit Chain** | `src/audit/forensic_logger.py`, `chain_verifier.py` | Cryptographic SHA-256 hash-chained decision trace |
| **T+2.5 Hedge & Margin Engine** | `src/risk/hedge_engine.py`, `margin_guard.py`, `replay_loader.py` | L2 Micro-Price, OFI, S0–S3 state machine, VN30F1M basis-adjusted overlay & VSD IM guard |
| **B2B Commercial API** | `src/api/jueshen_sdk.py`, `src/api/rest_server.py` | Zero-dependency Python SDK & HTTP REST microservice |

---


### Empirical Latency Benchmark (`benchmarks/latency_benchmark.py`, N = 2,000 cycles · 197/197 unit tests passing)

| Execution Pipeline Stage | p50 (Median) | p95 | p99 | Mean |
| :--- | :---: | :---: | :---: | :---: |
| **Core Gate & Hedge Decision** (`hedge_engine` + `safety_gate`) | **6.48 µs** | 9.31 µs | 11.54 µs | 7.19 µs |
| **End-to-End + SHA-256 SQLite Audit Commit** | **0.028 ms** | 0.043 ms | **0.066 ms** | 0.031 ms |

## 2. Quickstart & Commercial Integration

### A. Python SDK Integration (< 1 ms Pre-Trade Firewall)
```python
from src.market_physics.market_spec import CRYPTO_PERP_SPEC
from src.market_physics.live_feed import fetch_binance_live_telemetry
from src.ai_policy.constrained_agent import AIProposal
from src.api.jueshen_sdk import JueshenSafetySDK

sdk = JueshenSafetySDK(max_allowed_uq=0.35)
live = fetch_binance_live_telemetry("BTCUSDT")

result = sdk.verify_and_route_order(
    spec=CRYPTO_PERP_SPEC,
    telemetry=live.telemetry,
    portfolio=live.portfolio,
    proposal=AIProposal(action="BUY", size_usd=75_000.0, uncertainty_uq=0.18),
)
print(result.decision.status, result.gate_latency_ms, result.audit_snapshot.record_hash_sha256)
```

### B. Zero-Dependency B2B REST API Server
```bash
python3 -m src.api.rest_server
# POST http://localhost:8080/v1/verify-order
# POST http://localhost:8080/v1/webhook/tradingview
# POST http://localhost:8080/v1/webhook/mt5
# GET  http://localhost:8080/v1/audit/verify
# GET  http://localhost:8080/health
```

### C. 10,000-Cycle Microsecond Latency Benchmark
```bash
PYTHONPATH=. python3 tests/benchmark_latency.py
```

---

## 3. Live Institutional Console & Documentation
* **Interactive Web Terminal:** Open via [Streamlit Cloud Dashboard](https://streamlit.app) (`streamlit run app.py`)
* **Investment Memo:** `docs/investor_memo.md`
---

## Regulatory Alignment & Solving Algorithmic Trading Blind Spots (Vietnam HOSE/HNX)

Unlike unregulated retail copy-trading or high-frequency order-spamming bots restricted by exchange infrastructure rules, **JUESHEN_ZERO** operates as a **Supervisory Pre-Action Containment Layer** positioned between Level-3 (Execution Automation) and Level-4 (Autonomous Agents):

| Algorithmic Trading Vulnerability | JUESHEN_ZERO Architectural Safeguard | Codebase Enforcement |
| :--- | :--- | :--- |
| **Microstructure Spoofing & Fake Breakouts** | Filters L2 `Micro-Price` & `Order Flow Imbalance (OFI)` in `6.48 µs`; vetoes toxic entries before routing (`BLOCKED_PRE_ACTION`). | `src/safety_gate/`, `src/risk/hedge_engine.py` |
| **Black Swan & T+2.5 Liquidity Lockups** | Autonomous `S0–S3` regime state machine halts spot accumulation and deploys basis-adjusted `VN30F1M` short overlays. | `src/risk/hedge_engine.py`, `margin_guard.py` |
| **Exchange Overload & Regulatory Compliance** | Zero order-spamming: high-speed read-only telemetry paired with strict order-rate throttling and `PAPER_ONLY` (`live_execution = false`) default lock. | `src/execution/smart_order_router.py` |
| **Unbounded Capital & Intent Drift** | Enforces human notional caps, `VSD IM (17.5%–25%)` buffers, `SHA-256` intent binding tokens, and tamper-evident SQLite audit logs. | `src/safety_gate/intent_verifier.py`, `src/audit/` |
---

## 3-Step Institutional Integration & Broker Ecosystem

| Step | Integration Phase | Technical Action | SLA / Guarantee |
| :--- | :--- | :--- | :--- |
| **Step 1** | **Define Invariant Policy** | Set hard notional caps, `VSD IM (17.5%–25%)` bounds, and regime action masks (`S0–S3`). | Cryptographic `SHA-256` Policy Hash |
| **Step 2** | **Adversarial Stress Replay** | Validate candidate policies against `stress_limit_down_t25.csv` & `stress_basis_blowout.csv`. | Zero live capital exposure (`PAPER_ONLY`) |
| **Step 3** | **Attach Pre-Action Gate** | Route bot proposals through `JueshenSafetySDK` or `POST /v1/verify-order` before broker dispatch. | **`6.48 µs`** Core Gate · **`0.028 ms`** E2E Audit |

* **Supported Execution Adapters (`scripts/bot_firewall_demo.py`):** DNSE Lightspeed (Entrade X), SSI FastConnect, Binance USD-M Futures, and any custom Python/REST trading engine.

---
> **Legal & Architectural Notice:** *JUESHEN_ZERO is a deterministic pre-trade risk governance software infrastructure and does not provide brokerage, custody, or investment advisory services.*
