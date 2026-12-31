# Order Overload Guard & Outbox
- evaluate_order_admission: CLOSE/CANCEL/STOP_LOSS priority, OPEN throttled, burst suppression.
- Adaptive rate throttling: read-only telemetry separated from execution; per-venue rules via config/exchange_rate_rules.json & venue_rate_learner.py.
- VenueOutboxScheduler: dual-lane outbox, TTL drop, idempotency, position_desync handling.
- States S0-S3: S0 normal -> S1 micro-filter -> S2 block OPEN -> S3 circuit-break & reconcile.
