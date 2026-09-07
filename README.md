# Chronicles of the Unknown

Chronicles of the Unknown is a deterministic cultivation and sect-simulation backend focused on event-first world modeling, narrative rendering, and AI-safe storytelling.

## Resource model

Momentum is the canonical live resource for the current runtime and API contract.

- Momentum is the active sect budget used for daily generation and action costs.
- Qi is retained only as a legacy compatibility concept for older state, schemas, and historical references.
- New development, docs, and runtime behavior should prefer Momentum naming and semantics.
- Older Qi references remain only where they are required for compatibility or historical traceability.

This is a legacy-first deprecation policy: the API and docs explicitly present Momentum as primary, while Qi is treated as deprecated compatibility data.

## Core architecture

- deterministic simulation loop
- append-only canonical event stream
- culture packs as presentation-only metadata
- AI storyteller as a narrative-only surface
- FastAPI + SQLAlchemy async backend
- Postgres-backed validation and replay workflows

## AI and safety boundaries

AI is allowed only for storytelling and narrative rendering. It must not decide combat outcomes, faction ownership, sect state transitions, or simulation validity.

The repository keeps a strict review boundary:
- storyteller generates from canonical events
- causal audit validates the chain of causality
- simulation reviewer checks for narrative drift and presentation-only rule violations
- operations validation remains separate from narrative generation
- sect specialization review keeps identity and narrative bias grounded in current event, relationship, and memory systems without creating new mechanics

The active resource contract is explicit:
- Momentum is the canonical runtime and player-facing sect resource
- Qi is deprecated compatibility-only language used only where historical state, older schemas, or migration continuity requires it
- culture packs remain presentation-only and must never mutate rules or balance

## Key documentation

- [docs/README.md](docs/README.md)
- [docs/AI_CONTEXT.md](docs/AI_CONTEXT.md)
- [.github/copilot-instructions.md](.github/copilot-instructions.md)
- [docs/architecture/momentum-economy.md](docs/architecture/momentum-economy.md)
- [docs/architecture/culture-pack-system.md](docs/architecture/culture-pack-system.md)
- [docs/package/09_API_SPECIFICATION.md](docs/package/09_API_SPECIFICATION.md)

## Verification

Use the repository-local virtual environment for Python checks:

```bash
cd /home/bardions/zen_project/wuxia
.venv/bin/python -m pytest tests/unit/domain/test_momentum_economy.py tests/unit/domain/test_qi_service.py tests/unit/domain/test_culture_rendering.py -q
```

## Legacy policy

Older Qi references may still appear in historical code paths, migration files, and earlier docs when they are needed to support compatibility. The project’s active contract and operational guidance should treat those references as deprecated unless preserving backward compatibility requires them.
