# Chronicles of the Unknown Azure Container Apps Runbook

This runbook is the deployment source of truth for Chronicles of the Unknown on Azure Container Apps.

## Fixed Resource Names

Use these names unless intentionally migrating:

- Staging region default: eastus
- Production region: northeurope
- Shared ACR: wuxiaplatformacr
- Shared Azure OpenAI endpoint: https://wuxia-aoai.openai.azure.com/
- Shared Azure OpenAI deployment: gpt-storyteller

## Cost-Minimization Profile (Pre-Beta)

Use this profile whenever retention and engagement are not yet proven.

Rules:
- keep staging ephemeral: create -> validate -> destroy
- avoid always-on cloud runtime for daily development
- for the current pre-alpha stage, do not provision a Log Analytics workspace; set the Container Apps environment logs destination to `none`
- staging deployment must fail closed unless `properties.appLogsConfiguration.destination` is `none`; application telemetry flags stay explicitly disabled
- a daily ingestion cap (including the historical 0.023 GB/day setting) is not a no-cost setting: ingestion up to the cap can still be billable
- enable Log Analytics only for an explicitly approved incident/rehearsal window, with a named owner and teardown date
- keep AI generation to chronicle and summary paths only
- never use AI for deterministic simulation outcomes

Budget intent by phase:
- solo development: EUR 0-20/month
- closed alpha (20-50 users): EUR 20-50/month
- closed beta (50-200 users): EUR 50-150/month
- open beta (200-1000 users): EUR 150-500/month

Reference architecture and gating policy:
- `docs/architecture/cost-minimization-roadmap.md`

Staging:
- Resource Group: wuxia-staging-rg
- Container Apps Environment: wuxia-staging-aca-env
- API Container App: wuxia-api-staging
- Worker Container App: wuxia-worker-staging
- Migration Job: wuxia-migrate-staging
- Key Vault: wuxia-staging-kv
- PostgreSQL Server: wuxia-staging-pg
- PostgreSQL DB: wuxia_steps

Production:
- Resource Group: wuxia-prod-northeurope-rg
- Container Apps Environment: wuxia-prod-aca-env
- API Container App: wuxia-api-prod
- Worker Container App: wuxia-worker-prod
- Migration Job: wuxia-migrate-prod
- Key Vault: wuxia-prod-kv
- PostgreSQL Server: wuxia-prod-pg
- PostgreSQL DB: wuxia_steps

## Region override policy

- The canonical names above remain fixed, but the effective region must match the location of the active resource group.
- Before running create or update commands, resolve region from Azure:

```bash
az group show --name wuxia-staging-rg --query location -o tsv
```

- If staging is hosted in North Europe, use `LOCATION=northeurope` consistently for environment and resource provisioning commands.

## Required Environment Variables

API and worker share core settings:

- APP_ENV
- DEBUG
- SECRET_KEY
- ADMIN_API_KEY (API only)
- DATABASE_URL
- AZURE_OPENAI_ENDPOINT
- AZURE_OPENAI_API_KEY
- AZURE_OPENAI_DEPLOYMENT
- AZURE_OPENAI_API_VERSION
- JWT_ACCESS_TTL_MINUTES
- JWT_REFRESH_TTL_DAYS

Database connectivity note:

- Azure Database for PostgreSQL Flexible Server requires the live DSN to include `?ssl=require` when using `asyncpg`.
- If the PostgreSQL admin password is rotated, the Key Vault entry, all Container App secret refs, and the active app/job revisions must be refreshed together.
- A stale password or stale DSN will keep `/readyz` in HTTP 503 even when `/healthz` is green.

Worker-specific settings:

- WORKER_POLL_SECONDS
- WORKER_LEASE_SECONDS
- WORKER_COMPLETION_LIMIT
- WORKER_OUTBOX_STALE_SECONDS
- WORKER_INSTANCE_ID

Sprint 17's proposed research-focus feature is gated separately:

- `RESEARCH_FOCUS_ENABLED` (API; defaults to `false`)
- `NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED` (frontend build; defaults to `false`)

Keep both disabled until Product/Narrative approves the focus vocabulary and a
reviewed API/worker revision can preserve the action-to-event contract. If later
approved, deploy compatible API and worker code before enabling the frontend
build flag. During rollback, disable new submissions first and continue running
compatible workers until already committed focused actions resolve. Do not use
Azure staging as part of Sprint 17 implementation; hosted validation remains at
the final gate.

Readiness-specific outbox thresholds:

- READINESS_OUTBOX_PENDING_BACKLOG_AGE_SECONDS
- READINESS_OUTBOX_LAG_SECONDS
- READINESS_OUTBOX_FAILED_MESSAGES
- READINESS_OUTBOX_DEAD_LETTER_MESSAGES

## Health Endpoints

API must expose:

- /healthz
- /readyz

`/readyz` must fail when Postgres is unavailable, migrations are stale, simulation queue health is degraded, or outbox health is degraded (pending backlog age, dead-letter count, outbox lag, failed message count).

For operational alerting, readiness failures emit a structured warning log message with `readiness_not_ready` and the failing check details.

## Alerting Integration (Closed Alpha)

For 20-50 active players, configure two alert classes:

- Availability alert: trigger when `/readyz` fails (HTTP 503) for 2 of 3 probe intervals.
- Degradation alert: trigger on any `readiness_not_ready` log in API logs over a 5 minute window.

Launch-week threshold defaults:

- `READINESS_OUTBOX_PENDING_BACKLOG_AGE_SECONDS=180`
- `READINESS_OUTBOX_LAG_SECONDS=120`
- `READINESS_OUTBOX_FAILED_MESSAGES=10`
- `READINESS_OUTBOX_DEAD_LETTER_MESSAGES=0`

Staged rollback values (if alert noise is excessive while queue throughput remains healthy):

- `READINESS_OUTBOX_LAG_SECONDS=300`
- `READINESS_OUTBOX_FAILED_MESSAGES=25`

Recommended severities:

- `Sev2`: repeated `/readyz` failures for more than 10 minutes.
- `Sev3`: intermittent outbox readiness failures that auto-recover within 10 minutes.

Minimum routing:

- Pager/on-call destination for `Sev2`.
- Team channel notification for `Sev3`.

## FinOps Emergency Brake

If cost spikes unexpectedly:

1. Disable high-volume diagnostic settings on API/worker apps.
2. Reduce Log Analytics quota to minimum allowed.
3. Temporarily disable workspace ingestion/query access if spend is critical.
4. Keep only readiness-critical checks and short retention.

Cost inspection query (billable GB by data type, last 2 days):

```kusto
Usage
| where TimeGenerated > ago(2d)
| where IsBillable == true
| summarize GB=sum(Quantity)/1024 by DataType
| order by GB desc
```

CLI example:

```bash
az monitor log-analytics query \
  --workspace <WORKSPACE_CUSTOMER_ID_OR_NAME> \
  --analytics-query "Usage | where TimeGenerated > ago(2d) | where IsBillable == true | summarize GB=sum(Quantity)/1024 by DataType | order by GB desc" \
  --timespan P2D
```

Notes:
- `--workspace` expects workspace name or customer ID; ARM resource path usage can fail with `PathNotFoundError`.
- if query access is disabled for emergency spend control, this query will fail until query access is re-enabled.

## Local Verification First

Before Azure rollout, validate locally:

- docs/deployment/postgres-integration-testing.md
- replay/idempotency behavior for outbox and story-chain paths
- retry and dead-letter fields (`last_error`, `retry_count`, `dead_lettered_at`)

## Staging 50-100 User Rehearsal Gate

Use the staging rehearsal gate after admin authorization and scheduler-mode confidence are green.

Required inputs:

- Azure CLI authenticated against the staging subscription
- staging API and worker deployed
- `SIMULATION_SCHEDULER_MODE=job` on both API and worker
- `WORKER_SHADOW_MODE=false` on the worker for active rehearsal
- either `ACCESS_TOKEN` and `REFRESH_TOKEN` for an approved operator principal, or `OPERATOR_EMAIL` plus `OPERATOR_PASSWORD`

Recommended command:

```bash
OPERATOR_EMAIL="<admin-user-email>" \
OPERATOR_PASSWORD="<admin-user-password>" \
TARGET_USER_RANGE=50-100 \
DURATION_MINUTES=15 \
POLL_SECONDS=30 \
bash ./scripts/staging_alpha_rehearsal_report.sh
```

Report artifacts:

- markdown report: `artifacts/rehearsal-reports/alpha-rehearsal-report-<date>-<time>.md`
- raw samples: `artifacts/rehearsal-reports/alpha-rehearsal-samples.*.ndjson`

The gate fails if any sampled interval breaches:

- `/readyz` availability
- outbox lag threshold
- failed outbox message threshold
- dead-letter threshold
- chronicle failure-rate threshold
- average chronicle latency threshold
- p95 chronicle latency threshold
- simulation failure threshold

Chronicle failure-rate interpretation:

- evaluate chronicle failure-rate only when sampled `chronicle_attempts > 0`
- if `chronicle_attempts == 0` for the full window, report the failure rate as `n/a (0 attempts)`; the separate Chronicle activity gate fails, so the report exits nonzero
- attempts are cumulative for the metric date and may precede the sampling window; prove separately that the rehearsal caused work
- `TARGET_USER_RANGE` is a declared label, not a measured cohort. A passing sample report alone does not establish cohort size, queue drain, recovery, deployment revision, or Sprint 13 signoff

Rehearsal sect bootstrap (admin-only):

- if synthetic rehearsal users register without owned sects, create deterministic owned sects before enqueueing runs
- endpoint: `POST /api/v1/admin/events/rehearsal/seed-sects`
- auth requirements: valid bearer token for an approved principal plus `X-Admin-Key`

Request body example:

```json
{
  "player_ids": ["11111111-1111-1111-1111-111111111111"],
  "sect_name_prefix": "Staging Rehearsal"
}
```

Response notes:

- `created_count`: newly seeded sects
- `existing_count`: players that already had a sect and were reused idempotently
- `missing_players`: player IDs not found and therefore not seeded

Common throughput-proof failure signatures:

- `POST /api/v1/simulation/daily/enqueue` returns `500` with `value out of int64 range`:
  deterministic simulation seeds exceeded signed Postgres `BIGINT`; keep `_deterministic_seed` bounded to signed int64 before rollout
- worker logs show `uq_event_outbox_idempotency_key` on `chronicle:<sect_id>:<date>`:
  the finalization path retried a run but attempted to insert a duplicate chronicle outbox row instead of reusing the existing idempotency key
- `/readyz` degrades on outbox lag while queue counts stay small:
  inspect failed chronicle outbox rows first; repeated failed rows can age past the readiness threshold without producing queue backlog growth
- deploy smoke tests for admin metrics must use both a bearer token and `X-Admin-Key`; key-only smoke checks no longer match the API auth contract

## One-Time Prerequisites

Before attempting a real staging rehearsal, verify both Azure access and staging environment existence:

```bash
bash ./scripts/check_staging_rehearsal_access.sh
```

This preflight verifies:

- Azure CLI login is active
- required providers are registered: `Microsoft.App`, `Microsoft.KeyVault`, `Microsoft.ContainerRegistry`, `Microsoft.DBforPostgreSQL`
- the staging resource group exists in the active subscription
- staging API app, worker app, migration job, and Key Vault are present and readable

Passing Azure login alone is not enough. If this script fails on the resource-group or app checks, provision staging first before attempting `scripts/staging_alpha_rehearsal_report.sh`.

Common bootstrap failure and remediation:

- symptom: `Failed to provision revision ... image ... UNAUTHORIZED: authentication required` when creating `wuxia-api-staging` or `wuxia-worker-staging`
- cause: Container App managed identities are not yet bound to ACR pull permissions
- remediation:

```bash
ACR_ID=$(az acr show --name "$ACR_NAME" --query id -o tsv)
ACR_LOGIN_SERVER=$(az acr show --name "$ACR_NAME" --query loginServer -o tsv)

az containerapp registry set --name "$APP_NAME" --resource-group "$RG" --server "$ACR_LOGIN_SERVER" --identity system
az containerapp registry set --name "$WORKER_APP_NAME" --resource-group "$RG" --server "$ACR_LOGIN_SERVER" --identity system

APP_PRINCIPAL_ID=$(az containerapp show --name "$APP_NAME" --resource-group "$RG" --query identity.principalId -o tsv)
WORKER_PRINCIPAL_ID=$(az containerapp show --name "$WORKER_APP_NAME" --resource-group "$RG" --query identity.principalId -o tsv)

az role assignment create --assignee-object-id "$APP_PRINCIPAL_ID" --assignee-principal-type ServicePrincipal --role AcrPull --scope "$ACR_ID"
az role assignment create --assignee-object-id "$WORKER_PRINCIPAL_ID" --assignee-principal-type ServicePrincipal --role AcrPull --scope "$ACR_ID"
```

- after remediation, rerun Container App update or revision deployment, then rerun `scripts/check_staging_rehearsal_access.sh`

Preferred bootstrap (from repo root):

```bash
./scripts/setup_dev.sh --with-azure --azure-subscription "<SUBSCRIPTION_ID>"
```

Standalone preflight (used by CI and reusable locally):

```bash
./scripts/check_azure_prereqs.sh \
  --subscription "<SUBSCRIPTION_ID>" \
  --resource-group "wuxia-staging-rg"
```

Manual equivalent:

```bash
az login
az account set --subscription "<SUBSCRIPTION_ID>"
az extension add --name containerapp --upgrade
```

## Provision Staging

Real staging provisioning, deployment, and hosted rehearsal are deferred until all implementation sprints and the new UI are complete, alongside player-feedback studies. Until then, use only local verification, static deployment checks, and runbook preparation; do not request staging authorization. After that milestone, run this only after the owner confirms the subscription, region, resource names, budget/cost ownership, and provisioning/deployment scope. Read-only preflight and a request to fix readiness do not authorize billable resources or changes to shared services. Deferral is not staging acceptance, and staging technical/operational approval does not authorize public release.

```bash
export LOCATION=eastus
export RG=wuxia-staging-rg
export ACA_ENV=wuxia-staging-aca-env
export ACR_NAME=wuxiaplatformacr
export APP_NAME=wuxia-api-staging
export WORKER_APP_NAME=wuxia-worker-staging
export MIGRATE_JOB=wuxia-migrate-staging
export KV_NAME=wuxia-staging-kv
export PG_SERVER=wuxia-staging-pg
export PG_DB=wuxia_steps
export PG_ADMIN=wuxiaadmin
export AOAI_ENDPOINT="https://wuxia-aoai.openai.azure.com/"
export AOAI_DEPLOYMENT="gpt-storyteller"

az group create --name "$RG" --location "$LOCATION"

az containerapp env create \
  --name "$ACA_ENV" \
  --resource-group "$RG" \
  --location "$LOCATION" \
  --logs-destination none

az acr create \
  --name "$ACR_NAME" \
  --resource-group "$RG" \
  --location "$LOCATION" \
  --sku Basic \
  --admin-enabled false

ACR_LOGIN_SERVER=$(az acr show --name "$ACR_NAME" --query loginServer -o tsv)
ACR_ID=$(az acr show --name "$ACR_NAME" --query id -o tsv)

az postgres flexible-server create \
  --resource-group "$RG" \
  --name "$PG_SERVER" \
  --location "$LOCATION" \
  --admin-user "$PG_ADMIN" \
  --admin-password "<STRONG_DB_PASSWORD>" \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --storage-size 32 \
  --version 16 \
  --public-access 0.0.0.0

az postgres flexible-server db create \
  --resource-group "$RG" \
  --server-name "$PG_SERVER" \
  --database-name "$PG_DB"

az keyvault create \
  --name "$KV_NAME" \
  --resource-group "$RG" \
  --location "$LOCATION"

az keyvault secret set --vault-name "$KV_NAME" --name SECRET-KEY --value "<APP_SECRET_KEY>"
az keyvault secret set --vault-name "$KV_NAME" --name ADMIN-API-KEY --value "<ADMIN_API_KEY>"
az keyvault secret set --vault-name "$KV_NAME" --name AOAI-API-KEY --value "<AZURE_OPENAI_API_KEY>"
az keyvault secret set \
  --vault-name "$KV_NAME" \
  --name DB-URL \
  --value "postgresql+asyncpg://$PG_ADMIN:<STRONG_DB_PASSWORD>@$PG_SERVER.postgres.database.azure.com/$PG_DB?ssl=require"

az acr build \
  --registry "$ACR_NAME" \
  --image wuxia-api:bootstrap \
  --file infra/docker/Dockerfile \
  .

az containerapp create \
  --name "$APP_NAME" \
  --resource-group "$RG" \
  --environment "$ACA_ENV" \
  --image "$ACR_LOGIN_SERVER/wuxia-api:bootstrap" \
  --target-port 8000 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 3 \
  --cpu 0.5 \
  --memory 1.0Gi \
  --system-assigned

az containerapp create \
  --name "$WORKER_APP_NAME" \
  --resource-group "$RG" \
  --environment "$ACA_ENV" \
  --image "$ACR_LOGIN_SERVER/wuxia-api:bootstrap" \
  --ingress internal \
  --min-replicas 1 \
  --max-replicas 2 \
  --cpu 0.5 \
  --memory 1.0Gi \
  --system-assigned

APP_PRINCIPAL_ID=$(az containerapp show \
  --name "$APP_NAME" \
  --resource-group "$RG" \
  --query identity.principalId -o tsv)

WORKER_PRINCIPAL_ID=$(az containerapp show \
  --name "$WORKER_APP_NAME" \
  --resource-group "$RG" \
  --query identity.principalId -o tsv)

az role assignment create \
  --assignee-object-id "$APP_PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role AcrPull \
  --scope "$ACR_ID"

az role assignment create \
  --assignee-object-id "$WORKER_PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role AcrPull \
  --scope "$ACR_ID"

az containerapp registry set \
  --name "$APP_NAME" \
  --resource-group "$RG" \
  --server "$ACR_LOGIN_SERVER" \
  --identity system

az containerapp registry set \
  --name "$WORKER_APP_NAME" \
  --resource-group "$RG" \
  --server "$ACR_LOGIN_SERVER" \
  --identity system

SECRET_KEY=$(az keyvault secret show --vault-name "$KV_NAME" --name SECRET-KEY --query value -o tsv)
ADMIN_API_KEY=$(az keyvault secret show --vault-name "$KV_NAME" --name ADMIN-API-KEY --query value -o tsv)
DATABASE_URL=$(az keyvault secret show --vault-name "$KV_NAME" --name DB-URL --query value -o tsv)
AOAI_API_KEY=$(az keyvault secret show --vault-name "$KV_NAME" --name AOAI-API-KEY --query value -o tsv)

az containerapp secret set \
  --name "$APP_NAME" \
  --resource-group "$RG" \
  --secrets \
    secret-key="$SECRET_KEY" \
    admin-api-key="$ADMIN_API_KEY" \
    database-url="$DATABASE_URL" \
    aoai-api-key="$AOAI_API_KEY"

az containerapp secret set \
  --name "$WORKER_APP_NAME" \
  --resource-group "$RG" \
  --secrets \
    secret-key="$SECRET_KEY" \
    database-url="$DATABASE_URL" \
    aoai-api-key="$AOAI_API_KEY"

az containerapp update \
  --name "$APP_NAME" \
  --resource-group "$RG" \
  --set-env-vars \
    APP_ENV=staging \
    DEBUG=false \
    SECRET_KEY=secretref:secret-key \
    ADMIN_API_KEY=secretref:admin-api-key \
    DATABASE_URL=secretref:database-url \
    AZURE_OPENAI_ENDPOINT="$AOAI_ENDPOINT" \
    AZURE_OPENAI_API_KEY=secretref:aoai-api-key \
    AZURE_OPENAI_DEPLOYMENT="$AOAI_DEPLOYMENT" \
    AZURE_OPENAI_API_VERSION=2024-02-01 \
    JWT_ACCESS_TTL_MINUTES=15 \
    JWT_REFRESH_TTL_DAYS=14 \
    READINESS_OUTBOX_PENDING_BACKLOG_AGE_SECONDS=180 \
    READINESS_OUTBOX_LAG_SECONDS=120 \
    READINESS_OUTBOX_FAILED_MESSAGES=10 \
    READINESS_OUTBOX_DEAD_LETTER_MESSAGES=0

az containerapp update \
  --name "$WORKER_APP_NAME" \
  --resource-group "$RG" \
  --set-env-vars \
    APP_ENV=staging \
    DEBUG=false \
    SECRET_KEY=secretref:secret-key \
    DATABASE_URL=secretref:database-url \
    AZURE_OPENAI_ENDPOINT="$AOAI_ENDPOINT" \
    AZURE_OPENAI_API_KEY=secretref:aoai-api-key \
    AZURE_OPENAI_DEPLOYMENT="$AOAI_DEPLOYMENT" \
    AZURE_OPENAI_API_VERSION=2024-02-01 \
    WORKER_POLL_SECONDS=2 \
    WORKER_LEASE_SECONDS=60 \
    WORKER_COMPLETION_LIMIT=25 \
    WORKER_OUTBOX_STALE_SECONDS=300 \
    WORKER_INSTANCE_ID="$WORKER_APP_NAME"

az containerapp update \
  --name "$WORKER_APP_NAME" \
  --resource-group "$RG" \
  --command "wuxia-worker"

az containerapp job create \
  --name "$MIGRATE_JOB" \
  --resource-group "$RG" \
  --environment "$ACA_ENV" \
  --trigger-type Manual \
  --replica-timeout 1800 \
  --replica-retry-limit 1 \
  --parallelism 1 \
  --replica-completion-count 1 \
  --image "$ACR_LOGIN_SERVER/wuxia-api:bootstrap" \
  --cpu 0.5 \
  --memory 1.0Gi \
  --command sh \
  --args -c "alembic upgrade head"

az containerapp job secret set \
  --name "$MIGRATE_JOB" \
  --resource-group "$RG" \
  --secrets \
    secret-key="$SECRET_KEY" \
    database-url="$DATABASE_URL" \
    aoai-api-key="$AOAI_API_KEY"

az containerapp job update \
  --name "$MIGRATE_JOB" \
  --resource-group "$RG" \
  --set-env-vars \
    DATABASE_URL=secretref:database-url \
    SECRET_KEY=secretref:secret-key \
    AZURE_OPENAI_ENDPOINT="$AOAI_ENDPOINT" \
    AZURE_OPENAI_API_KEY=secretref:aoai-api-key \
    AZURE_OPENAI_DEPLOYMENT="$AOAI_DEPLOYMENT"

az containerapp job start --name "$MIGRATE_JOB" --resource-group "$RG"
```

## Provision Production

Repeat the same flow with production names:

- Resource Group: wuxia-prod-rg
- Environment: wuxia-prod-aca-env
- App: wuxia-api-prod
- Worker App: wuxia-worker-prod
- Migration Job: wuxia-migrate-prod
- Key Vault: wuxia-prod-kv
- PostgreSQL Server: wuxia-prod-pg

Use larger sizing for production.

## CI/CD Workflows

Repository workflows:

- .github/workflows/ci.yml
- .github/workflows/deploy-staging.yml
- .github/workflows/deploy-production.yml

## Deployment Checklists

Workflow hardening policy gate:

- `scripts/check_deploy_hardening.sh`

Run locally before promoting workflow changes:

```bash
bash ./scripts/check_deploy_hardening.sh
```

Staging:
1. OIDC login works.
2. Migration job succeeds.
3. API and worker apps deploy with expected env vars.
4. API smoke checks pass (`/healthz`, `/readyz`, `/api/v1/admin/events/metrics/operational-dashboard`, `/docs`, `/openapi.json`).
5. Queue lag, retries, and dead-letter metrics are visible.

Shadow-mode burn-in helper:

- scripts/staging_worker_shadow_burn_in.sh

Example:

```bash
RESOURCE_GROUP=wuxia-staging-rg \
WORKER_CONTAINER_APP_NAME=wuxia-worker-staging \
BURN_IN_MINUTES=10 \
POLL_SECONDS=30 \
./scripts/staging_worker_shadow_burn_in.sh
```

Production:
1. CI is green and approvals are complete.
2. Production Key Vault secrets are valid.
3. Migration job succeeds before API and worker rollout.
4. API and worker revisions are healthy.
5. Post-deploy metrics are stable (5xx, queue lag, dead-letters, chronicle latency).

## Operational Notes

- Keep migration execution separate from API and worker startup.
- Keep AI usage in storytelling boundary only.
- Rotate secrets in Key Vault and redeploy revisions to refresh values.
- Azure PostgreSQL Flexible Server requires a valid `?ssl=require` DSN; any password rotation must be reflected in the Key Vault `DB-URL` secret and all dependent Container App secrets before migration or readiness checks are trusted.
- If `/healthz` stays green while `/readyz` remains 503, inspect the DB URL, admin password, and migration job logs before assuming the app is healthy.
- Worker rollback is safe by scaling worker replicas to zero, fixing code/config, then requeueing dead-letter rows.
