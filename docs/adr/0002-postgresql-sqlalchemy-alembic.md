# ADR-0002: Use PostgreSQL with SQLAlchemy 2.x and Alembic

**Status:** Accepted  
**Date:** 2026-09-01  
**Deciders:** Lead Architect

## Context

Chronicles of the Unknown needs a persistence layer that supports:
- complex relational queries (agent relationships, event history)
- JSONB for flexible sub-documents (traits, memories, skills)
- schema migrations in a live production environment
- async I/O to avoid blocking the FastAPI event loop

## Decision

Use **PostgreSQL 16+**, **SQLAlchemy 2.x** (async mode via `asyncpg`), and **Alembic** for migrations.

## Rationale

**PostgreSQL:**
- JSONB provides indexable, flexible storage for agent sub-documents without a NoSQL dependency.
- LISTEN/NOTIFY enables future event-streaming without additional infrastructure.
- Azure Database for PostgreSQL Flexible Server is production-ready and cost-efficient.

**SQLAlchemy 2.x:**
- `async_sessionmaker` + `AsyncSession` integrates cleanly with FastAPI's dependency injection.
- Mapped column syntax (`mapped_column`, `Mapped[T]`) provides type-safe ORM with full IDE support.
- Explicit `expire_on_commit=False` avoids lazy-load errors in async contexts.

**Alembic:**
- Autogenerate detects schema drift from ORM models.
- Explicit naming conventions (`NAMING_CONVENTION` in `base.py`) make migration files deterministic and reviewable.

## Conventions

- All ORM models inherit from `Base` in `infrastructure/database/base.py`.
- All ORM models must be imported in `infrastructure/database/orm/__init__.py` for autogenerate.
- Domain models (`dataclass`) and ORM models are separate — mappers or explicit conversion in repositories.
- Alembic migrations are **always reviewed** before merge. `autogenerate` is a starting point, not a final answer.
- `downgrade()` must be implemented for every migration.

## Consequences

- `asyncpg` is the required driver; `psycopg2` must not be used.
- ORM models must never be used directly in the domain layer.
- Timestamps are stored as UTC strings (`datetime.utcnow().isoformat()`); timezone handling is enforced at the API boundary.
