"""Run: python -m bondval.latency"""
import platform
import time

import numpy as np

from .market import generate_market
from .model import ValuationModel


def main() -> None:
    market = generate_market()
    start = time.perf_counter()
    model = ValuationModel(market)
    trained = time.perf_counter() - start
    ids = [b.bond_id for b in market.bonds]
    model.quote(ids[0], 110)  # warm up and fill the per-day cache
    times = []
    for bond_id in ids:
        start = time.perf_counter()
        model.quote(bond_id, 110)
        times.append((time.perf_counter() - start) * 1000)
    start = time.perf_counter()
    model.quote_many(ids, 110)
    batch = time.perf_counter() - start
    p50, p95, p99 = np.percentile(times, [50, 95, 99])
    print(f"Python {platform.python_version()}, {platform.machine()}")
    print(f"train + calibrate: {trained:.2f} s")
    print(f"single quote ms: p50={p50:.2f} p95={p95:.2f} p99={p99:.2f}")
    print(f"batch: {len(ids) / batch:,.0f} quotes/s")


if __name__ == "__main__":
    main()
