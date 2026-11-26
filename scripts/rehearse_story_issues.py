"""Read-only Story Issue latency and query-plan rehearsal; no deployment or fixture writes."""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import statistics
import uuid
from time import perf_counter

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from wuxia.application.story_issue_service import get_story_issue_snapshot


def sanitize_plan(value: dict) -> dict:
    allowed = {
        "Node Type",
        "Relation Name",
        "Index Name",
        "Plan Rows",
        "Actual Rows",
        "Actual Loops",
        "Actual Total Time",
        "Planning Time",
        "Execution Time",
        "Shared Hit Blocks",
        "Shared Read Blocks",
        "Sort Method",
        "Sort Space Used",
    }
    result = {key: item for key, item in value.items() if key in allowed}
    for key in ("Plan", "Plans"):
        if key in value:
            nested = value[key]
            result[key] = (
                [sanitize_plan(item) for item in nested]
                if isinstance(nested, list)
                else sanitize_plan(nested)
            )
    return result


async def rehearse(
    database_url: str,
    sect_id: uuid.UUID,
    *,
    samples: int,
    concurrency: int,
) -> dict:
    if samples < 100 or not 1 <= concurrency <= 20:
        raise ValueError("Use at least 100 samples and concurrency between 1 and 20.")
    engine = create_async_engine(database_url, pool_size=concurrency, max_overflow=0)
    statements: dict[str, tuple] = {}
    capturing = False

    def capture(_connection, _cursor, statement, parameters, _context, _executemany):
        if capturing and statement.lstrip().upper().startswith("SELECT"):
            statements.setdefault(statement, parameters)

    event.listen(engine.sync_engine, "before_cursor_execute", capture)
    try:
        async with AsyncSession(engine) as session:
            await session.execute(text("SET TRANSACTION READ ONLY"))
            capturing = True
            cold_started = perf_counter()
            snapshot = await get_story_issue_snapshot(session, sect_id=sect_id)
            cold_ms = (perf_counter() - cold_started) * 1000
            capturing = False
        plans = []
        async with engine.connect() as connection:
            await connection.execute(text("SET TRANSACTION READ ONLY"))
            for statement, parameters in statements.items():
                rows = await connection.exec_driver_sql(
                    "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + statement, parameters
                )
                plan = rows.scalar_one()
                if isinstance(plan, str):
                    plan = json.loads(plan)
                plans.extend(sanitize_plan(item) for item in plan)
        semaphore = asyncio.Semaphore(concurrency)

        async def sample() -> float:
            async with semaphore, AsyncSession(engine) as session:
                await session.execute(text("SET TRANSACTION READ ONLY"))
                started = perf_counter()
                await get_story_issue_snapshot(session, sect_id=sect_id)
                return (perf_counter() - started) * 1000

        durations = sorted(await asyncio.gather(*(sample() for _sample in range(samples))))

        def percentile(fraction: float) -> float:
            return round(durations[math.ceil(fraction * len(durations)) - 1], 3)

        return {
            "scope": (
                'read-only local-or-staging service rehearsal; not HTTP or production '
                'acceptance'
            ),
            "policy_version": snapshot.selection.policy_version,
            "samples": samples,
            "concurrency": concurrency,
            "cold_first_service_read_ms": round(cold_ms, 3),
            "service_read_ms": {
                "p50": round(statistics.median(durations), 3),
                "p95": percentile(0.95),
                "p99": percentile(0.99),
            },
            "query_budget_met": (
                statistics.median(durations) <= 100
                and percentile(0.95) <= 250
                and percentile(0.99) <= 500
            ),
            "selected_counts": {
                "main": int(snapshot.selection.main_story is not None),
                "secondary": len(snapshot.selection.secondary_stories),
                "updates": len(snapshot.selection.character_updates),
            },
            "sanitized_query_plans": plans,
            "unverified": [
                "authenticated HTTP latency",
                "fixture representativeness",
                "concurrent simulation writes",
                "player comprehension",
                "rollout acceptance",
            ],
        }
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sect-id", required=True, type=uuid.UUID)
    parser.add_argument("--samples", type=int, default=200)
    parser.add_argument("--concurrency", type=int, default=4)
    args = parser.parse_args()
    database_url = os.environ.get("POSTGRES_INTEGRATION_URL")
    if not database_url:
        parser.error("Set POSTGRES_INTEGRATION_URL in the terminal; the URL is never printed.")
    report = asyncio.run(
        rehearse(
            database_url,
            args.sect_id,
            samples=args.samples,
            concurrency=args.concurrency,
        )
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
