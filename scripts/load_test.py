"""
Prohori AI - Performance & Load Benchmark Script
Executes:
  1. Burst ingestion of 1,000 events against local API (ASGITransport or live URL).
  2. 100 concurrent dashboard requests (/events, /analyst/incidents, /healthz, /audit).
  3. Alert-storm deduplication burst test (200 identical floods).
Usage:
  python scripts/load_test.py                     # In-process ASGI benchmark (temp SQLite)
  python scripts/load_test.py http://127.0.0.1:8000  # Live HTTP server benchmark
"""

import asyncio
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from httpx import ASGITransport, AsyncClient


def percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    idx = min(len(sorted_values) - 1, int(len(sorted_values) * pct / 100.0))
    return sorted_values[idx]


async def run_benchmark(target_url: str | None = None) -> dict[str, Any]:
    import os

    db_file: Path | None = None
    api_key = os.getenv("PROHORI_API_KEY", "")
    headers = {"X-API-Key": api_key} if api_key else {}
    if target_url:
        client = AsyncClient(base_url=target_url, timeout=30.0, headers=headers)
    else:
        db_file = Path(tempfile.gettempdir()) / f"prohori_load_{int(time.time())}.db"
        os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file.as_posix()}"
        if not api_key:
            os.environ["DEMO_MODE"] = "true"
        root = Path(__file__).resolve().parent.parent
        sys.path.insert(0, str(root))
        sys.path.insert(0, str(root / "api"))
        from api.app import main as api_main
        from api.app.database import Base, engine
        from sensors.ratelimiter.limiter import default_limiter

        api_main._ingest_limiter.reset()
        default_limiter.add_to_allowlist("127.0.0.1")
        default_limiter.add_to_allowlist("testclient")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        client = AsyncClient(transport=ASGITransport(app=api_main.app), base_url="http://test", timeout=30.0, headers=headers)

    summary: dict[str, Any] = {}
    async with client:
        # ------------------------------------------------------------------
        # 1. Burst of 1,000 distinct events (concurrency 25)
        # ------------------------------------------------------------------
        sem = asyncio.Semaphore(25)
        ingest_latencies_ms: list[float] = []
        ingest_ok = 0
        ingest_err = 0

        async def send_one(idx: int) -> None:
            nonlocal ingest_ok, ingest_err
            payload = {
                "source": "honeypot" if idx % 2 == 0 else "scanner",
                "severity": "medium",
                "type": f"load_probe_{idx}",
                "details": {
                    "source_ip": f"198.51.{(idx // 250) % 255}.{idx % 250}",
                    "username_tried": f"load_user_{idx}",
                    "port": 8000 + (idx % 20),
                },
            }
            async with sem:
                t0 = time.perf_counter()
                try:
                    resp = await client.post("/events", json=payload)
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    ingest_latencies_ms.append(elapsed_ms)
                    if resp.status_code == 201:
                        ingest_ok += 1
                    else:
                        ingest_err += 1
                except Exception:
                    ingest_err += 1

        t_start_ingest = time.perf_counter()
        await asyncio.gather(*[send_one(i) for i in range(1000)])
        total_ingest_s = time.perf_counter() - t_start_ingest
        ingest_latencies_ms.sort()

        summary["ingest_1000"] = {
            "total": 1000,
            "ok": ingest_ok,
            "errors": ingest_err,
            "wall_seconds": round(total_ingest_s, 3),
            "throughput_rps": round(1000.0 / max(total_ingest_s, 0.001), 1),
            "p50_ms": round(percentile(ingest_latencies_ms, 50), 2),
            "p95_ms": round(percentile(ingest_latencies_ms, 95), 2),
            "p99_ms": round(percentile(ingest_latencies_ms, 99), 2),
            "mean_ms": round(statistics.mean(ingest_latencies_ms), 2) if ingest_latencies_ms else 0.0,
        }

        # ------------------------------------------------------------------
        # 2. 100 concurrent dashboard requests
        # ------------------------------------------------------------------
        dash_paths = [
            "/healthz",
            "/events?limit=50",
            "/analyst/incidents",
            "/audit?limit=50",
        ]
        dash_latencies_ms: list[float] = []
        dash_ok = 0
        dash_err = 0

        async def fetch_dash(idx: int) -> None:
            nonlocal dash_ok, dash_err
            path = dash_paths[idx % len(dash_paths)]
            t0 = time.perf_counter()
            try:
                resp = await client.get(path)
                dash_latencies_ms.append((time.perf_counter() - t0) * 1000.0)
                if resp.status_code == 200:
                    dash_ok += 1
                else:
                    dash_err += 1
            except Exception:
                dash_err += 1

        t_start_dash = time.perf_counter()
        await asyncio.gather(*[fetch_dash(i) for i in range(100)])
        total_dash_s = time.perf_counter() - t_start_dash
        dash_latencies_ms.sort()

        summary["dashboard_100_concurrent"] = {
            "total": 100,
            "ok": dash_ok,
            "errors": dash_err,
            "wall_seconds": round(total_dash_s, 3),
            "throughput_rps": round(100.0 / max(total_dash_s, 0.001), 1),
            "p50_ms": round(percentile(dash_latencies_ms, 50), 2),
            "p95_ms": round(percentile(dash_latencies_ms, 95), 2),
            "max_ms": round(max(dash_latencies_ms), 2) if dash_latencies_ms else 0.0,
        }

        # ------------------------------------------------------------------
        # 3. Alert-storm deduplication verification (200 identical floods)
        # ------------------------------------------------------------------
        storm_payload = {
            "source": "honeypot",
            "severity": "high",
            "type": "storm_test_event",
            "details": {"source_ip": "198.51.100.222", "target_path": "/login", "username_tried": "admin"},
        }
        storm_responses = await asyncio.gather(*[client.post("/events", json=storm_payload) for _ in range(200)])
        storm_ids = {r.json()["id"] for r in storm_responses if r.status_code == 201}
        summary["dedup_storm_200"] = {
            "requests": 200,
            "distinct_db_events_created": len(storm_ids),
            "ok": sum(1 for r in storm_responses if r.status_code == 201),
        }

    print("=== PROHORI AI LOAD BENCHMARK RESULTS ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")

    if db_file is not None:
        from api.app.database import engine

        await engine.dispose()
        for suffix in ("", "-wal", "-shm"):
            p = Path(f"{db_file}{suffix}")
            if p.exists():
                p.unlink()
    return summary


if __name__ == "__main__":
    arg_url = sys.argv[1] if len(sys.argv) > 1 else None
    asyncio.run(run_benchmark(arg_url))
