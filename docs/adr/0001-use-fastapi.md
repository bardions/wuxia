# ADR-0001: Use FastAPI as the Web Framework

**Status:** Accepted  
**Date:** 2026-09-01  
**Deciders:** Lead Architect

## Context

Chronicles of the Unknown requires an HTTP API that:
- handles high-frequency activity ingestion from mobile clients
- serves real-time sect state to game clients
- integrates with async I/O (PostgreSQL, Azure OpenAI)

## Decision

Use **FastAPI** as the web framework.

## Rationale

| Criterion | FastAPI | Django REST | Flask |
|-----------|---------|-------------|-------|
| Native async | ✅ First-class | ⚠️ Partial | ❌ WSGI |
| Automatic OpenAPI docs | ✅ | ⚠️ drf-spectacular | ❌ Manual |
| Pydantic v2 integration | ✅ Native | ❌ | ❌ |
| Startup overhead | Low | High | Low |
| Commercial ecosystem | Strong | Strongest | Adequate |

FastAPI's native `async`/`await` support aligns with the async SQLAlchemy and Azure OpenAI SDK requirements.

## Consequences

- All route handlers must be `async def`.
- Input validation is handled by Pydantic schemas, not ORM models.
- API versioning is done via `/api/v1/` router prefixes.
- Breaking changes require a new version prefix, never mutation of existing routes.
