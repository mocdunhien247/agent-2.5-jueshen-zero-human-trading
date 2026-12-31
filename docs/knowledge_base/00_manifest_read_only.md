# Read-Only Knowledge Base Manifest
- Role: Reference & citation only (no autonomous weight fine-tuning).
- Hard invariants: PAPER_ONLY, fail-closed, live_execution=false, affects_execution=false.
- Cost: 100% local & free.
- Rule: Any change to config/exchange_rate_rules.json or src/ must pass `PYTHONPATH=. pytest -q`.
