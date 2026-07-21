#!/usr/bin/env python3
"""Micro-benchmark for Prism's gateway overhead.

Measures the latency Prism *adds* on top of the upstream call by routing against
the deterministic in-process mock provider — isolating gateway overhead from
provider latency. Run against a live server:

    python scripts/benchmark.py --url http://localhost:8000 --key demo-key -n 500

The gateway must be started in development mode with no provider keys so the mock
provider engages (see README "Zero-dependency dev mode").
"""

from __future__ import annotations

import argparse
import statistics
import time
import urllib.request


def _post(url: str, key: str, body: bytes) -> int:
    req = urllib.request.Request(
        f"{url}/v1/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        resp.read()
        return resp.status


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Prism gateway overhead")
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--key", default="demo-key")
    parser.add_argument("-n", "--requests", type=int, default=500)
    args = parser.parse_args()

    # Vary content so the cache doesn't serve every request (measures the miss path).
    latencies: list[float] = []
    for i in range(args.requests):
        body = (
            b'{"model":"gpt-4o","messages":[{"role":"user","content":"benchmark %d"}]}' % i
        )
        start = time.perf_counter()
        status = _post(args.url, args.key, body)
        latencies.append((time.perf_counter() - start) * 1000)
        if status != 200:
            raise SystemExit(f"request {i} failed with status {status}")

    latencies.sort()
    p = lambda q: latencies[min(len(latencies) - 1, int(len(latencies) * q))]  # noqa: E731
    print(f"requests:   {args.requests}")
    print(f"mean:       {statistics.mean(latencies):.2f} ms")
    print(f"p50:        {p(0.50):.2f} ms")
    print(f"p95:        {p(0.95):.2f} ms")
    print(f"p99:        {p(0.99):.2f} ms")
    print("\nNote: includes HTTP loopback + mock provider (~25ms simulated). "
          "Subtract the mock's simulated latency to isolate pure gateway overhead.")


if __name__ == "__main__":
    main()
