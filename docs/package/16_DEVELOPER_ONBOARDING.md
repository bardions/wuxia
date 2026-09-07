# Developer Onboarding

## Purpose

This guide is written so a new engineer can become productive in a single day.

## Assumptions

- primary development environment is WSL2 Ubuntu
- editor is VS Code
- source control is GitHub
- Python version target is 3.12
- Azure target platform is Container Apps

## What You Are Building

Wuxia is a cultivation sect simulator with deterministic agent simulation and AI-powered narrative surfaces.

When reading any feature, always ask:

- how does this affect Agents
- how does this affect Relationships
- how does this affect Memories
- how does this affect Events

## Repository Setup

1. Clone the repository.
2. Open it in VS Code inside WSL2.
3. Create or activate the local virtual environment.
4. Install project dependencies.
5. Configure required environment variables.

One-command bootstrap option:

```bash
./scripts/setup_dev.sh --with-docker-db
```

One-command bootstrap with Azure validation (recommended before staging/prod deploy work):

```bash
./scripts/setup_dev.sh --with-docker-db --with-azure
```

Useful flags:

- `--skip-migrations`
- `--skip-smoke-tests`
- `--run-integration`
- `--start-api`
- `--force-env-rewrite`
- `--python python3.12`
- `--with-azure`
- `--azure-subscription <subscription-id>`
- `--azure-resource-group <resource-group>`

Recommended base tools:

- `git`
- `python3.12`
- `venv`
- `psql` client (`postgresql-client`)
- `docker` and `docker compose` (optional, recommended)
- `az` (Azure CLI, required for deploy/dry-run)
- `grep` or `rg` for fast code/document search

Example install snippet (Ubuntu):

```bash
sudo apt-get update
sudo apt-get install -y python3.12 python3.12-venv postgresql-client grep
```

Azure CLI install (Linux):

- Follow the official Microsoft installation guide:
	- https://learn.microsoft.com/cli/azure/install-azure-cli

## Environment Setup

Required environment variables:

- `SECRET_KEY`
- `DATABASE_URL`
- `ADMIN_API_KEY`
- `JWT_ACCESS_TTL_MINUTES`
- `JWT_REFRESH_TTL_DAYS`
- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_DEPLOYMENT`
- `AZURE_OPENAI_API_VERSION` (optional, defaults to `2024-02-01`)

Recommended local approach:

- copy values from `.env.example` where applicable
- use a local PostgreSQL instance or Docker Compose for development
- if Docker is unavailable, point `DATABASE_URL` to a reachable local/remote PostgreSQL

Suggested local `.env` values:

```bash
SECRET_KEY=dev-secret-change-me
ADMIN_API_KEY=dev-admin-key
# Local Docker validation uses port 5433 to avoid collisions with any host-level Postgres instance.
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia
JWT_ACCESS_TTL_MINUTES=15
JWT_REFRESH_TTL_DAYS=14
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com
AZURE_OPENAI_API_KEY=test
AZURE_OPENAI_DEPLOYMENT=test
AZURE_OPENAI_API_VERSION=2024-02-01
AZURE_SUBSCRIPTION_ID=
AZURE_RESOURCE_GROUP=
```

Azure integration via setup script:

1. Authenticate once in your shell:

```bash
az login
```

2. Run setup with Azure validation:

```bash
./scripts/setup_dev.sh --with-azure --azure-subscription <subscription-id> --azure-resource-group wuxia-staging-rg
```

This validates:
- Azure CLI availability and runtime health
- containerapp extension installation/upgrade
- active account context (and optional subscription switch)
- optional resource group existence check

Standalone Azure preflight (same check used by CI):

```bash
./scripts/check_azure_prereqs.sh \
	--subscription <subscription-id> \
	--resource-group wuxia-staging-rg
```

It also writes missing `.env` keys for:
- `AZURE_SUBSCRIPTION_ID`
- `AZURE_RESOURCE_GROUP` (when provided)

Postgres integration URL setup and test runbook:

- `docs/deployment/postgres-integration-testing.md`

## Local Development Flow

1. Start PostgreSQL.
2. Install dependencies into `.venv`.
3. Install the project in editable mode.
4. Run Alembic migrations to head.
5. Run the FastAPI app.
6. Run targeted tests for the slice you are touching.

Reference commands:

```bash
cd /path/to/wuxia
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .[dev]

# migrations
alembic upgrade head

# run API
uvicorn wuxia.main:app --host 0.0.0.0 --port 8000 --reload

# run dedicated worker plane (separate terminal)
wuxia-worker
```

Current migration chain:

- `2026_09_02_0001_auth_and_simulation_pipeline`
- `2026_09_02_0002_event_store_hardening`
- `2026_09_02_0003_daily_chronicles_and_journals`
- `2026_09_02_0004_relationship_story_opportunities`
- `2026_09_02_0005_memory_engine_fields`
- `2026_09_02_0006_story_chain_engine`
- `2026_09_04_0008_sect_evolution_state`
- `2026_09_04_0009_player_notification_state`
- `2026_09_04_0010_outbox_processing_leases`

## Development Test Matrix

Fast focused regression command:

```bash
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest \
tests/unit/application/test_metrics_service.py \
tests/unit/application/test_chronicle_pipeline.py \
tests/unit/domain/test_event_sourcing.py -q
```

Security-focused tests:

```bash
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest \
tests/unit/api/test_public_tenant_isolation.py \
tests/unit/application/test_auth_service_token_rejection.py -q
```

Relationship API and consumer tests:

```bash
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest \
tests/unit/api/test_relationship_interactions_api.py \
tests/unit/application/test_relationship_service.py \
tests/unit/application/test_simulation_relationship_story_consumer.py \
tests/unit/application/test_simulation_memory_capture_consumer.py \
tests/unit/application/test_story_chain_engine.py \
tests/unit/domain/test_memory.py \
tests/unit/domain/test_memory_hooks.py \
tests/unit/domain/test_story_chain_rules.py -q
```

Postgres integration tests (migration + real writes/reads):

```bash
POSTGRES_INTEGRATION_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia \
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest tests/integration/test_relationship_system_postgres.py -q
```

If your shell cannot reach local Postgres, follow the full troubleshooting and URL construction steps in:

- `docs/deployment/postgres-integration-testing.md`

Lint/type checks (if tools installed in venv):

```bash
.venv/bin/python -m ruff check .
.venv/bin/python -m mypy src/wuxia
```

## Testing Strategy

### Domain Tests

- relationship rules
- memory rules
- skill progression
- agent simulation
- rival sect generation

### Infrastructure Tests

- storyteller prompt construction
- repository integration behavior
- event sourcing persistence

### API Tests

- request validation
- error handling
- ownership checks
- response contracts

## Working Conventions

- keep domain logic pure
- use application services for orchestration
- use repositories for persistence boundaries
- do not call Azure OpenAI outside the storyteller module
- do not add gameplay logic to API handlers

## Repository Tour

### `src/wuxia/domain`

Pure simulation logic.

### `src/wuxia/application`

Use-case orchestration and background coordination.

### `src/wuxia/infrastructure`

ORM models, repositories, event store, storyteller client.

### `src/wuxia/api`

HTTP routes, schemas, and DI wiring.

### `docs/package`

Project-wide documentation bundle.

## First-Day Reading Order

1. `01_PROJECT_VISION.md`
2. `02_GAME_DESIGN_DOCUMENT.md`
3. `03_AGENT_ARCHITECTURE.md`
4. `06_EVENT_ENGINE.md`
5. `10_BACKEND_ARCHITECTURE.md`
6. `09_API_SPECIFICATION.md`

## Safe First Tasks

- add missing tests to an existing domain slice
- extend a read-only API endpoint
- improve documentation or prompt templates
- add a new event projection or report field

## Risky Areas

- auth and ownership boundaries
- transactional outbox behavior
- event-store sequencing
- scheduler and batch jobs
- AI cost escalation through careless prompt usage
- chronicle completion retry and dead-letter handling

## Deployment Notes

- database migrations must be treated as first-class release steps
- story generation failures must not block deterministic state mutation
- production secrets belong in Azure-managed secret storage
- API runtime containers should not run migrations on startup
- use the migration Container Apps Job and dry-run verifier script before rollout

Deployment references:

- `docs/deployment/azure-container-apps-runbook.md`
- `scripts/staging_dry_run.sh`
- `.github/workflows/deploy-staging.yml`
- `.github/workflows/deploy-production.yml`

## Troubleshooting

- `az: command not found`:
	install Azure CLI and re-open shell.
- `ERROR: Azure CLI is not authenticated.`:
	run `az login`, then rerun setup with `--with-azure`.
- `ERROR: Azure resource group not found`:
	create it with `az group create --name <rg> --location eastus` or point `--azure-resource-group` to an existing group.
- `ruff: command not found`:
	run `.venv/bin/python -m ruff check .` or `pip install -e .[dev]`.
- migration job fails in staging:
	run `scripts/staging_dry_run.sh` and inspect latest job execution logs.
- auth token rejected unexpectedly:
	verify user is active and token family is not revoked.

## Definition Of Productive

A new engineer is productive when they can:

- explain the core simulation loop
- run targeted tests locally
- trace a feature across domain, application, infrastructure, and API layers
- articulate its effect on Agents, Relationships, Memories, and Events