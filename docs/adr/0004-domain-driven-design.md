# ADR-0004: Domain-Driven Design with Layered Architecture

**Status:** Accepted  
**Date:** 2026-09-01  
**Deciders:** Lead Architect

## Context

Chronicles of the Unknown is a long-running commercial game. The codebase must support:
- multiple developers working in parallel
- adding new game mechanics without breaking existing ones
- replacing infrastructure (database, AI provider) without touching business logic

## Decision

Use a **Domain-Driven Design (DDD) layered architecture** with four explicit layers.

```
┌──────────────────────────────────────────┐
│  API Layer         (api/)                │  FastAPI routers, Pydantic schemas
├──────────────────────────────────────────┤
│  Domain Layer      (domain/)             │  Pure business logic, no I/O
├──────────────────────────────────────────┤
│  Infrastructure    (infrastructure/)     │  DB, AI, external services
├──────────────────────────────────────────┤
│  Core              (core/)               │  Config, exceptions, logging
└──────────────────────────────────────────┘
```

**Dependency rule:** inner layers must never import from outer layers.

```
domain  ←  infrastructure  ←  api
  ↑               ↑             ↑
 core           core           core
```

## Bounded Contexts

| Context | Owns |
|---------|------|
| `activity` | Player action ingestion, raw Qi calculation |
| `qi` | Qi pool state, accumulation, decay, spending |
| `sect` | Top-level aggregate, tier progression |
| `agents` | Agent state machine, traits/goals/memories |
| `events` | Event generation, classification |
| `stories` | Narrative output (LLM boundary) |

## Repository Pattern

- Abstract repository interfaces are defined in the domain layer.
- Concrete SQLAlchemy implementations live in `infrastructure/database/repositories/`.
- This allows domain services to be tested with in-memory fakes.

## Consequences

- `domain/` models are plain `dataclass` objects — no SQLAlchemy columns.
- `infrastructure/` ORM models are separate classes mapped from domain objects.
- Cross-context calls go through domain services, never directly between ORM models.
- New bounded contexts get their own sub-package under `domain/`.
