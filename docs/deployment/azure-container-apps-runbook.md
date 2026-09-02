# Wuxia Steps Azure Container Apps Runbook

This runbook is the single deployment source of truth for Wuxia Steps on Azure Container Apps.

## Fixed Resource Names

Use these exact resource names unless you intentionally migrate naming.

- Subscription: set in CLI and GitHub OIDC context
- Region: eastus
- Shared ACR: wuxiaplatformacr
- Shared Azure OpenAI endpoint: https://wuxia-aoai.openai.azure.com/
- Shared Azure OpenAI deployment: gpt-storyteller

Staging:
- Resource Group: wuxia-staging-rg
- Container Apps Environment: wuxia-staging-aca-env
- API Container App: wuxia-api-staging
- Migration Job: wuxia-migrate-staging
- Key Vault: wuxia-staging-kv
- PostgreSQL Server: wuxia-staging-pg
- PostgreSQL DB: wuxia_steps

Production:
- Resource Group: wuxia-prod-rg
- Container Apps Environment: wuxia-prod-aca-env
- API Container App: wuxia-api-prod
- Migration Job: wuxia-migrate-prod
- Key Vault: wuxia-prod-kv
- PostgreSQL Server: wuxia-prod-pg
- PostgreSQL DB: wuxia_steps

## Required App Settings

The app reads these environment variables:

- APP_ENV
- DEBUG
- SECRET_KEY
- ADMIN_API_KEY
- DATABASE_URL
- AZURE_OPENAI_ENDPOINT
- AZURE_OPENAI_API_KEY
- AZURE_OPENAI_DEPLOYMENT
- AZURE_OPENAI_API_VERSION
- JWT_ACCESS_TTL_MINUTES
- JWT_REFRESH_TTL_DAYS

## Local Integration Verification Pointer

Before troubleshooting migration or connectivity issues in Azure, verify the local integration flow first:

- [docs/deployment/postgres-integration-testing.md](docs/deployment/postgres-integration-testing.md)

Use that runbook to:

- construct a valid `postgresql+asyncpg://...` URL
- validate Postgres reachability from your shell
- run migration and integration-test checks end-to-end

## One-Time Azure Prerequisites

```bash
az login
az account set --subscription "<SUBSCRIPTION_ID>"
az extension add --name containerapp --upgrade
```

## Provision Staging Infrastructure

```bash
export LOCATION=eastus
export RG=wuxia-staging-rg
export ACA_ENV=wuxia-staging-aca-env
export ACR_NAME=wuxiaplatformacr
export APP_NAME=wuxia-api-staging
export MIGRATE_JOB=wuxia-migrate-staging
export KV_NAME=wuxia-staging-kv
export PG_SERVER=wuxia-staging-pg
export PG_DB=wuxia_steps
export PG_ADMIN=wuxiaadmin
export AOAI_ENDPOINT="https://wuxia-aoai.openai.azure.com/"
export AOAI_DEPLOYMENT="gpt-storyteller"

az group create --name "$RG" --location "$LOCATION"

az monitor log-analytics workspace create \
  --resource-group "$RG" \
  --workspace-name "$ACA_ENV-law" \
  --location "$LOCATION"

LAW_ID=$(az monitor log-analytics workspace show \
  --resource-group "$RG" \
  --workspace-name "$ACA_ENV-law" \
  --query customerId -o tsv)

LAW_KEY=$(az monitor log-analytics workspace get-shared-keys \
  --resource-group "$RG" \
  --workspace-name "$ACA_ENV-law" \
  --query primarySharedKey -o tsv)

az containerapp env create \
  --name "$ACA_ENV" \
  --resource-group "$RG" \
  --location "$LOCATION" \
  --logs-workspace-id "$LAW_ID" \
  --logs-workspace-key "$LAW_KEY"

az acr create \
  --name "$ACR_NAME" \
  --resource-group "$RG" \
  --location "$LOCATION" \
  --sku Basic \
  --admin-enabled false

ACR_LOGIN_SERVER=$(az acr show --name "$ACR_NAME" --query loginServer -o tsv)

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
  --value "postgresql+asyncpg://$PG_ADMIN:<STRONG_DB_PASSWORD>@$PG_SERVER.postgres.database.azure.com/$PG_DB"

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

APP_PRINCIPAL_ID=$(az containerapp show \
  --name "$APP_NAME" \
  --resource-group "$RG" \
  --query identity.principalId -o tsv)

ACR_ID=$(az acr show --name "$ACR_NAME" --query id -o tsv)

az role assignment create \
  --assignee-object-id "$APP_PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role AcrPull \
  --scope "$ACR_ID"

az containerapp registry set \
  --name "$APP_NAME" \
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
    JWT_REFRESH_TTL_DAYS=14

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

az containerapp job update \
  --name "$MIGRATE_JOB" \
  --resource-group "$RG" \
  --image "$ACR_LOGIN_SERVER/wuxia-api:bootstrap"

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

## Provision Production Infrastructure

Repeat the same flow with production names:

- Resource Group: wuxia-prod-rg
- Environment: wuxia-prod-aca-env
- App: wuxia-api-prod
- Migration Job: wuxia-migrate-prod
- Key Vault: wuxia-prod-kv
- PostgreSQL Server: wuxia-prod-pg

Use larger PostgreSQL and Container App sizing for production.

## GitHub Actions Pipelines

These files are included in this repository:

- .github/workflows/ci.yml
- .github/workflows/deploy-staging.yml
- .github/workflows/deploy-production.yml

## GitHub Repository Variables for OIDC

Set repository variables:

- AZURE_CLIENT_ID
- AZURE_TENANT_ID
- AZURE_SUBSCRIPTION_ID

No Azure client secret is required.

## Staging Deployment Checklist

1. Infrastructure exists and names match this runbook.
2. OIDC login works in GitHub Actions.
3. Staging Key Vault has valid secrets:
   - SECRET-KEY
   - ADMIN-API-KEY
   - DB-URL
   - AOAI-API-KEY
4. Migration job succeeds before app rollout.
5. Container App revision is deployed with SHA suffix.
6. Smoke tests pass:
   - https://<staging-fqdn>/docs
   - https://<staging-fqdn>/openapi.json
7. Auth paths and owner-guarded write paths pass manual checks.
8. Admin metrics endpoint works with x-admin-key.
9. Logs visible in Log Analytics.
10. `scripts/staging_dry_run.sh` succeeds end-to-end.

## Production Deployment Checklist

1. CI pipeline is fully green.
2. Change approval completed.
3. Production secrets validated in wuxia-prod-kv.
4. Database backups and PITR policy validated.
5. Migration job succeeds in production.
6. API revision deploy succeeds.
7. Smoke tests pass on production FQDN.
8. Post-deploy checks:
   - 5xx rate normal
   - DB connections stable
   - no growing chronicle completion backlog
9. Rollback plan confirmed:
   - API rollback by previous revision
   - schema fixes by forward migration

## Operational Notes

- Keep migration execution separate from web app start-up.
- Keep OpenAI usage in storytelling boundary only.
- Rotate Key Vault secrets regularly and redeploy to refresh secret values.

## Automated Staging Dry-Run

Use the repository script to verify migration execution and secretref wiring:

```bash
./scripts/staging_dry_run.sh
```

Optional overrides:

```bash
RESOURCE_GROUP=wuxia-staging-rg \
MIGRATION_JOB_NAME=wuxia-migrate-staging \
CONTAINER_APP_NAME=wuxia-api-staging \
TIMEOUT_SECONDS=900 \
POLL_SECONDS=10 \
./scripts/staging_dry_run.sh
```
