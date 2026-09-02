# Architectural Decision Records

## Purpose

This document consolidates the major architectural decisions relevant to Wuxia and summarizes their rationale for onboarding and design continuity.

## ADR-01: FastAPI Choice

### Decision

Use FastAPI for the backend API.

### Why

- async-first request handling
- strong Pydantic integration
- clear dependency injection primitives
- easy OpenAPI generation

### Tradeoffs

- the team must stay disciplined about async correctness
- background scheduling should not be embedded casually in the web tier

## ADR-02: PostgreSQL Choice

### Decision

Use PostgreSQL as the authoritative data store.

### Why

- relational integrity for sect, agent, and story systems
- JSONB flexibility for evolving payloads
- good fit for event sourcing and projections
- mature operational tooling on Azure

### Tradeoffs

- migration discipline is mandatory
- event-heavy workloads must be indexed carefully

## ADR-03: Event Sourcing

### Decision

Use append-only world events as the canonical historical record.

### Why

- replayability
- auditability
- narrative generation from factual history
- easier projection rebuilding

### Tradeoffs

- requires outbox discipline
- projection lag must be monitored
- payload versioning becomes an ongoing concern

## ADR-04: Azure Deployment

### Decision

Use Azure Container Apps, Azure PostgreSQL Flexible Server, Azure OpenAI, Container Apps Jobs, and Application Insights.

### Why

- aligns with the production hosting ADR for this repository
- supports container-native API rollout and rollback
- keeps migration and scheduler execution separate from API request serving
- keeps operational overhead moderate for early stages

### Tradeoffs

- scheduler and long-running job design must be explicit
- environment configuration and secrets must be carefully managed

## ADR-05: AI Storytelling Architecture

### Decision

Use Azure OpenAI only for chronicle, journal, dialogue, and storytelling surfaces.

### Why

- preserves deterministic gameplay
- controls cost
- reduces cheating and prompt-injection impact on game rules
- keeps simulation fully testable

### Tradeoffs

- narrative quality depends on event quality
- prompt design must be maintained like product code

## ADR Cross-Check

### Agents

- all ADRs preserve deterministic agent authority

### Relationships

- social state remains in domain logic, not AI generation

### Memories

- memory influence remains part of simulation, not storytelling

### Events

- events remain the factual bridge between simulation and narrative