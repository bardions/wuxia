---
name: sect-evolution
description: "Use for emergent mastery design, hidden affinity thresholds, and long-term sect identity progression without manual class selection."
---

# Sect Evolution Skill

Use this skill when the task is to define or review emergent sect masteries.

## When to use
- design mastery families derived from repeated behavior
- tune hidden affinity thresholds or decay
- review discovery moments in chronicles or UI
- ensure mastery remains reversible in practice
- design composite identities that emerge from two or more compatible masteries

## Required behavior
1. Treat sect evolution as a behavior-memory system, not a class picker.
2. Derive masteries from repeated decisions and history.
3. Keep the reveal grounded in canonical events and existing state.
4. Preserve deterministic behavior and exact provenance.
5. Keep the system flexible so players can pivot over time.
6. Allow compatible masteries to combine only when sustained evidence supports the blend.
7. Use low-token investigation rounds: read the architecture note plus one owning implementation file before widening.
8. For emergent identity work, prefer `sect_evolution_service.py` and `domain/sect/models.py` before API or UI surfaces.
9. For frontend evolution work, read `docs/architecture/frontend-sect-evolution-ux.md` and use `frontend/components/sect-evolution/` as the owning surface.

## Guardrails
- No explicit class selection.
- No irreversible mastery locks.
- No new economy or hidden progression loop.
- No unsupported narrative causality.
- No manual combo selection for composite identities.
- No UI inference of schools, lineages, elder contributions, or discovery causes absent from the canonical read model.

## Validation checklist
- Does the mastery emerge from repeated behavior?
- Can the sect pivot through later choices?
- Is the effect expressed through existing events, memories, relationships, or chronicles?
- Does the system stay deterministic and auditable?
- Does the UI link visible identity claims to canonical discovery events or clearly show the projection as unavailable?