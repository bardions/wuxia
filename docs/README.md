# Wuxia Steps Documentation Index

Use this index as the fastest entrypoint for engineers and AI tools.

## Start Here

- AI quickstart (single-file bootstrap): `QUICKSTART_AI.md`
- AI context handoff: `docs/AI_CONTEXT.md`
- AI token usage playbook: `docs/ai/token-usage-playbook.md`
- AI customization guidance: `.github/copilot-instructions.md`
- AI and human contributor handoff format: `CONTRIBUTING_AI.md`
- Project health review: `.github/agents/project-health-review.agent.md`
- Project health review skill: `.github/skills/project-health-review/SKILL.md`
- Project agent: `.github/agents/wuxia-ops.agent.md`
- Developer setup and testing: `docs/package/16_DEVELOPER_ONBOARDING.md`
- One-command bootstrap script (local + optional Azure validation): `scripts/setup_dev.sh`
- Local Postgres integration URL + test runbook: `docs/deployment/postgres-integration-testing.md`
- Deployment runbook: `docs/deployment/azure-container-apps-runbook.md`
- API contract: `docs/package/09_API_SPECIFICATION.md`
- Backend architecture: `docs/package/10_BACKEND_ARCHITECTURE.md`
- Database design: `docs/package/08_DATABASE_DESIGN.md`
- Closed alpha execution plan: `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`
- Closed alpha worker execution architecture: `docs/architecture/worker-execution-plane-closed-alpha.md`
- Canonical SQL schema: `docs/schema/schema.sql`

## AI Continuation Pack

Use this exact set for any new AI session/tool to avoid context rebuild:

- `QUICKSTART_AI.md`
- `docs/AI_CONTEXT.md`
- `CONTRIBUTING_AI.md`
- `docs/ai/token-usage-playbook.md`
- `.github/copilot-instructions.md`
- `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`
- `docs/architecture/worker-execution-plane-closed-alpha.md`

## Resource and specialization policy

- Momentum is the primary runtime resource in the live game loop.
- Qi remains as a legacy compatibility layer for historical state and older integrations.
- New docs, code comments, and feature planning should describe Qi as deprecated unless compatibility context is required.
- Sect specialization is a non-mechanical identity layer: it biases event emphasis, relationship memory, story-chain cadence, and chronicle tone without creating new loops, currencies, or balance systems.
- AI and narrative systems must work from canonical events and state, never from invented causes or hidden rule changes.

## Deep Architecture

- daily simulation pipeline: `docs/architecture/daily-simulation-pipeline.md`
- event store: `docs/architecture/event-store-design.md`
- AI storyteller: `docs/architecture/ai-storyteller.md`
- relationship system: `docs/architecture/relationship-system.md`
- memory engine: `docs/architecture/memory-engine.md`
- story chain engine: `docs/architecture/story-chain-engine.md`
- worker execution plane (closed alpha): `docs/architecture/worker-execution-plane-closed-alpha.md`
- auth abuse protection (closed alpha): `docs/architecture/auth-abuse-protection-closed-alpha.md`
- sect specialization system: `docs/architecture/sect-specialization-system.md`
- sect evolution system: `docs/architecture/sect-evolution-system.md`
- sect evolution rollout plan: `docs/architecture/sect-evolution-rollout-plan.md`
- sect evolution implementation tickets: `docs/architecture/sect-evolution-implementation-tickets.md`
- Azure infrastructure: `docs/architecture/azure-infrastructure.md`
- migration strategy: `docs/architecture/migration-strategy.md`

## Governance

- ADR index: `docs/package/15_ARCHITECTURAL_DECISION_RECORDS.md`
- detailed ADRs: `docs/adr/`
- worker-plane AI skill: `.github/skills/worker-plane-alpha/SKILL.md`

## Operational Verification

- Azure prerequisite check: `scripts/check_azure_prereqs.sh`
- staging dry-run script: `scripts/staging_dry_run.sh`
- staging worker shadow burn-in script: `scripts/staging_worker_shadow_burn_in.sh`
- replay/idempotency release-gate script: `scripts/replay_idempotency_gate.sh`
- Postgres integration URL and test runbook: `docs/deployment/postgres-integration-testing.md`
- CI workflows: `.github/workflows/`
