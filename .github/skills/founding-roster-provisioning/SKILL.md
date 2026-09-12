---
name: founding-roster-provisioning
description: "Use for deterministic new-sect founding roster provisioning, onboarding invariants, and idempotent account initialization."
---

# Founding Roster Provisioning Skill

Use this skill when implementing or reviewing the initial cast created for a new sect during registration or onboarding.

## When to use
- create or change the new-sect founding roster
- validate role, cultivation-stage, or latent-affinity initialization
- add onboarding seed data without introducing a new schema field
- verify retry and transaction behavior for account initialization

## Required behavior
1. Start at the registration/application service and inspect the existing agent ORM contract before editing.
2. Preserve the current persistence model unless a schema change is required by a demonstrated invariant.
3. Provision exactly one Sect Master, one Founding Elder, and three Disciples for a new sect.
4. Keep role and latent-affinity provenance explicit and serializable in the existing agent state.
5. Make provisioning idempotent by stable role/name keys; a retry must not create duplicate founding members.
6. Keep all roster creation inside the registration transaction so partial accounts cannot commit an incomplete cast.
7. Add a focused test for count, role metadata, cultivation stages, latent seeds, and repeated invocation.
8. Use the smallest relevant validation command before widening the change.

## Guardrails
- Do not add a class-selection UI or permanently lock sect identity.
- Do not let the LLM choose roles, affinities, names, or gameplay state.
- Do not use random seeds for founding roles when deterministic seed data is sufficient.
- Do not silently overwrite existing agents during repair or retry.
- Do not mix roster provisioning with prestige, recruitment, or hall-unlock logic.

## Validation checklist
- Does registration create exactly five founding agents?
- Are the Master and Elder at Foundation and the three Disciples at Qi Condensation under the current enum contract?
- Are role and latent affinity values visible in canonical persisted state?
- Does a second provisioning call add zero rows?
- Does the focused unit test pass, followed by the relevant Postgres integration test when available?
- Are roadmap and AI context docs updated with implementation status and the next verification gate?
