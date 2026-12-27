from __future__ import annotations

import math
import statistics
import tempfile
import time
from pathlib import Path
from src.audit.forensic_logger import ForensicAuditLogger


def percentile(values: list[float], p: float) -> float:
    s = sorted(values)
    k = (len(s) - 1) * p
    f, c = math.floor(k), math.ceil(k)
    return s[int(k)] if f == c else s[f] * (c - k) + s[c] * (k - f)


def core_decision_step(i: int) -> tuple[str, int]:
    spot = 148500.0 - (i % 50) * 120.0
    fut = 1486.0 - (i % 50) * 2.5
    bid_sz, ask_sz = 400.0 + (i % 100), 1200.0 + (i % 200)
    micro = (1486.0 * bid_sz + 1484.0 * ask_sz) / (bid_sz + ask_sz)
    ofi = bid_sz - ask_sz
    basis = (fut - spot) / spot
    regime = "S2" if basis < -0.02 else "S0"
    contracts = int(round((1_000_000_000.0 * 0.85) / max(1.0, fut * 100_000.0)))
    return f"{regime}:{micro:.1f}:{ofi:.0f}", contracts


def run_benchmark(n: int = 2000) -> None:
    core_us: list[float] = []
    e2e_ms: list[float] = []

    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "forensic_bench.db")
        logger = ForensicAuditLogger(persist_path=db_path, synchronous_mode="NORMAL")

        for i in range(n):
            t0 = time.perf_counter()
            sig, nf = core_decision_step(i)
            t1 = time.perf_counter()

            logger.capture(
                venue="HOSE_VN30",
                telemetry_obj={"sig": sig, "i": i},
                envelope_obj={"max_position_usd": 100000.0},
                proposal_obj={"contracts": nf},
                decision_obj={"status": "APPROVED"},
            )
            t2 = time.perf_counter()

            core_us.append((t1 - t0) * 1e6)
            e2e_ms.append((t2 - t0) * 1e3)

        t_flush_start = time.perf_counter()
        logger.flush()
        flush_ms = (time.perf_counter() - t_flush_start) * 1e3
        logger.close()

    print(f"Core logic (N={n}): p50={percentile(core_us, 0.50):.2f} us | p95={percentile(core_us, 0.95):.2f} us | p99={percentile(core_us, 0.99):.2f} us")
    print(f"E2E Gate + RAM SHA-256 + WAL Enqueue (N={n}): p50={percentile(e2e_ms, 0.50):.3f} ms | p95={percentile(e2e_ms, 0.95):.3f} ms | p99={percentile(e2e_ms, 0.99):.3f} ms")
    print(f"Core mean={statistics.mean(core_us):.2f} us | E2E mean={statistics.mean(e2e_ms):.3f} ms | Final WAL drain={flush_ms:.2f} ms")


if __name__ == "__main__":
    run_benchmark()
