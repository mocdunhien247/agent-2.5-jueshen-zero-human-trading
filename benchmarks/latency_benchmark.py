from __future__ import annotations

import math
import sqlite3
import statistics
import tempfile
import time
from pathlib import Path


def percentile(values: list[float], p: float) -> float:
    s = sorted(values)
    k = (len(s) - 1) * p
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return s[int(k)]
    return s[f] * (c - k) + s[c] * (k - f)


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
        db_path = Path(tmp) / "forensic_bench.db"
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE audit (id INTEGER PRIMARY KEY, sig TEXT, n_f INTEGER)")
        conn.commit()

        for i in range(n):
            t0 = time.perf_counter()
            sig, nf = core_decision_step(i)
            t1 = time.perf_counter()

            conn.execute("INSERT INTO audit (sig, n_f) VALUES (?, ?)", (sig, nf))
            conn.commit()
            t2 = time.perf_counter()

            core_us.append((t1 - t0) * 1e6)
            e2e_ms.append((t2 - t1) * 1e3 + (t1 - t0) * 1e3)

        conn.close()

    print(f"Core logic (N={n}): p50={percentile(core_us, 0.50):.2f} us | p95={percentile(core_us, 0.95):.2f} us | p99={percentile(core_us, 0.99):.2f} us")
    print(f"E2E + SQLite commit (N={n}): p50={percentile(e2e_ms, 0.50):.3f} ms | p95={percentile(e2e_ms, 0.95):.3f} ms | p99={percentile(e2e_ms, 0.99):.3f} ms")
    print(f"Core mean={statistics.mean(core_us):.2f} us | E2E mean={statistics.mean(e2e_ms):.3f} ms")


if __name__ == "__main__":
    run_benchmark()
