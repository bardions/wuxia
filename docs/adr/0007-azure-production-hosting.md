# ADR-0007: Use Azure Container Apps, PostgreSQL Flexible Server, Azure Functions, and Azure OpenAI

**Status:** Accepted  
**Date:** 2026-09-02  
**Deciders:** Lead Architect

## Context

Chronicles of the Unknown needs a production Azure deployment that supports:

- async FastAPI request handling
- PostgreSQL as the system of record
- scheduled and retryable background execution
- Azure OpenAI for storytelling only

The system should minimize operational overhead while remaining scalable and commercially sensible.

## Decision

Use the following Azure hosting model:

- FastAPI on Azure Container Apps
- PostgreSQL on Azure Database for PostgreSQL Flexible Server
- background jobs on Azure Functions
- storytelling on Azure OpenAI
- secrets in Azure Key Vault
- observability through Azure Monitor, Application Insights, and Log Analytics

## Rationale

- Container Apps gives managed container deployment without AKS complexity
- Functions is a strong fit for daily simulation kickoff, retries, and scheduled maintenance
- PostgreSQL Flexible Server matches the SQLAlchemy async stack and operational maturity needed here
- Azure OpenAI satisfies the existing storytelling boundary with managed auth and regional governance
- Key Vault and managed identity reduce secret sprawl

## Consequences

- deployment pipelines must build both the API container and Functions artifact
- the platform will have separate scaling behavior for API and background workloads
- database migrations need to be a first-class deployment step
- OpenAI calls remain isolated from simulation decision paths

## Rejected Alternatives

### Azure Kubernetes Service

Rejected because the current scale and team shape do not justify the operational overhead.

### App Service plus WebJobs only

Rejected because Container Apps plus Functions provides a cleaner separation between API traffic and batch workloads.