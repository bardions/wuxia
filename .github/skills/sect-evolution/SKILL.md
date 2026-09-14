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
10. Treat `SECT_DNA_DIMENSIONS` as the canonical 21-dimension vector: 7 weapons, 8 elements, and 6 disciplines. Preserve legacy compatibility tracks without counting them as DNA dimensions.
11. Feed daily latent-affinity evidence through the existing simulation-to-`SectEvolutionScoringService` path; do not create a parallel persistence or scheduler loop.
12. For hall discovery, require both the configured DNA threshold and a canonical milestone event; persist the hall projection and suppress duplicate discoveries by stable hall key.
13. Form schools only from sustained history of an already discovered hall; require the configured repeated-event threshold and preserve hall provenance.
14. Form traditions only from sustained school history; preserve both school and hall provenance and suppress duplicate tradition keys.
15. For composite refinement, keep the identity anchored to active pair support, reinforce the relevant school history while the pair remains sustained, and materialize `composite_drift` on public fade-out rather than silently mutating the active identity.
16. For public recognition reinforcement, treat recognition-heavy events as a long-horizon pressure layer: they increase school/tradition persistence while a routine simulation pass slowly decays the same signal when visibility fades.
17. For feud resolution, model a `public_win` as a prestige-and-mission-progression event: recognition delta rises, elder/disciple progression chances improve, and recruit prestige tier increases without inventing a manual class path or hidden economy.
18. Treat feud losses as retaliation hooks and historical shame, not a destruction mechanic: the rival persists and the future rivalry chain continues.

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
- Does the daily simulation consume deterministic agent affinity evidence and persist it through `evolution_mastery_states`?
- Does each hall unlock have canonical milestone provenance and remain unavailable to manual selection?
- Does each school emerge from repeated hall history rather than a player-selected school option?
- Does each tradition emerge from repeated school history with canonical provenance?