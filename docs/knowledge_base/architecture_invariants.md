# Architecture & Invariants (AGENT-2.5 Jueshen)
- Mode: PAPER_ONLY, fail-closed, live_execution=false, affects_execution=false.
- 4 pillars:
  1. Pre-Action Safety Gate (src/safety_gate/)
  2. Broker-Agnostic Execution Router (src/execution/)
  3. Regime & Margin Guard S0-S3 (src/risk/)
  4. SHA-256 Forensic Audit Ledger (src/audit/, affects_execution=false)
