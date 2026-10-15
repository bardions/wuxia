# Sect Evolution UX

## Purpose

The Sect Evolution screen explains how identity emerged from repeated lives and practices. It is a historical evidence trail, not a class selector, build planner, or new progression economy.

Route: `/sect/evolution`

## Canonical source

The screen consumes `GET /api/v1/sects/{sect_id}/evolution`, whose read model exposes:

- mastery states and scores
- evolution stages and tiers
- active identity summary
- identity trend and direction
- recent discovery events
- prior stages and drift markers
- deterministic summaries and source event IDs

The screen also uses `GET /api/player` for sect selection and `GET /api/agents?sect_id={id}` for contributor links.

## Experience structure

1. Current identity: name, stage, direction, trend headline, tradition score.
2. Propagation ladder: Person -> Mastery -> Lineage -> School -> Tradition -> Sect Identity.
3. Active traditions: score bars, stage, reinforcement date, dominant marker.
4. Discovery moments: canonical event-backed reveal or drift cards.
5. Provenance: school and lineage projections when available; otherwise an explicit unavailable state.
6. Elder contributions: links to agents with recorded goals and events; do not infer contribution counts without a server projection.
7. Memory interpretations: show supported readings from `identity_summary.memory_interpretation`, including evaluation time, evidence types, scores, supporting/contradicting event links, and contributing-person links. Keep contested readings unresolved; distinguish absent legacy data from an explicit `none` result.

## Mobile behavior

- single-column flow
- horizontally scrollable propagation ladder
- full-width tradition bars
- discovery cards with source Chronicle links
- evidence details should open in a bottom sheet when expanded
- preserve scroll position when returning from a Chronicle or Agent Profile

## Design guardrails

- identity is discovered, never selected
- no irreversible mastery language
- use `surfaced`, `emerging`, `established`, `receding`, and `drift` rather than `unlocked`
- gold is reserved for discovery moments and dominant identity
- every identity claim must be traceable to event IDs, summary fields, or clearly marked unavailable projections
- culture packs may localize names and prose but cannot alter canonical mastery IDs, stages, thresholds, or scores

## Implementation owner

- screen: `frontend/components/sect-evolution/sect-evolution-screen.tsx`
- route: `frontend/app/sect/evolution/page.tsx`
- adapter and types: `frontend/lib/api.ts`, `frontend/lib/types.ts`

## Future read projections
Dedicated schools, lineages, and elder-contribution projections can replace the current provenance states without changing the screen hierarchy. They must remain derived from canonical mastery states, events, memories, relationships, and chronicle anchors.

The authenticated evolution API provides an optional Memory interpretation projection with owner-scoped candidate source IDs, support/contradiction provenance, and explicit `contested` / absent states. The screen renders a distinct history/evidence section from these fields and links only through authorized canonical event and agent surfaces. Never infer missing evidence from mastery totals, chronicles, or character prose, and never resolve contested interpretations or imply uncommitted gameplay effects.