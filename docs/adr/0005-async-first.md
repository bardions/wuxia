# ADR-0005: Async-First Throughout the Stack

**Status:** Accepted  
**Date:** 2026-09-01  
**Deciders:** Lead Architect

## Context

Chronicles of the Unknown ingests activity data from mobile clients, runs simulation ticks, and calls Azure OpenAI for story generation. All three workloads are I/O-bound. Blocking I/O under FastAPI would limit throughput and increase hosting costs.

## Decision

The entire stack is **async-first**:
- All FastAPI route handlers are `async def`.
- All database access uses `AsyncSession` + `asyncpg`.
- All Azure OpenAI calls use `AsyncAzureOpenAI`.
- Background tasks (event processing, Qi decay) use `asyncio` or an async task queue.

## Rationale

- FastAPI runs on `uvicorn` with `asyncio`; sync handlers block the event loop.
- `asyncpg` is the fastest Python PostgreSQL driver and is natively async.
- Activity ingestion spikes can be absorbed without thread-pool exhaustion.
- A single `uvicorn` worker can handle thousands of concurrent connections for I/O-bound workloads.

## Conventions

- `async def` for all functions that touch I/O.
- `def` for all pure domain logic (Qi calculation, event generation rules).
- Never use `asyncio.run()` inside a running event loop — use `await` or `asyncio.create_task()`.
- `AsyncSession` must not be shared across requests or tasks.
- Tests use `pytest-asyncio` with `asyncio_mode = "auto"`.

## Consequences

- Sync libraries (e.g., `psycopg2`, sync `requests`) are prohibited.
- CPU-bound work (if any emerges) must be offloaded to `asyncio.run_in_executor()`.
- `expire_on_commit=False` on `AsyncSessionLocal` prevents lazy-load AttributeErrors.
