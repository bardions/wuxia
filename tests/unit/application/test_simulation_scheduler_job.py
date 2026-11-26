from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest

import wuxia.application.simulation_service as simulation_module
from wuxia.application.simulation_service import (
    DailySimulationWorker,
    JobSimulationScheduler,
    LegacySimulationScheduler,
    SimulationSchedulerMode,
    _deterministic_seed,
    build_simulation_scheduler,
)
from wuxia.core.config import settings


class _Result:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


class _SessionStub:
    def __init__(self, *, candidate=None):
        self.candidate = candidate
        self.executed: list[str] = []

    async def execute(self, statement, params=None):
        sql = str(statement)
        self.executed.append(sql)
        if "pg_advisory_lock" in sql or "pg_advisory_unlock" in sql:
            return SimpleNamespace()
        return _Result(self.candidate)

    async def get(self, model, key):
        return self.candidate

    async def flush(self):
        return None


class _CommitSessionStub:
    def __init__(self, existing_outbox=None):
        self.existing_outbox = existing_outbox
        self.added: list[object] = []

    async def scalar(self, statement):
        sql = str(statement)
        if "FROM event_outbox" in sql:
            return self.existing_outbox
        return None

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        return None


@pytest.mark.asyncio
async def test_claim_next_recovers_stale_running_run() -> None:
    run_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    run = SimpleNamespace(
        id=run_id,
        sect_id=sect_id,
        simulation_date=date(2026, 9, 3),
        run_key=f"{sect_id}:2026-09-03",
        status="running",
        attempts=1,
        max_attempts=8,
        lease_owner="legacy-worker",
        lease_expires_at=datetime.now(tz=UTC) - timedelta(minutes=2),
        next_retry_at=None,
        started_at=datetime.now(tz=UTC) - timedelta(minutes=20),
        updated_at=datetime.now(tz=UTC) - timedelta(minutes=20),
    )
    session = _SessionStub(candidate=run)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    claimed = await worker.claim_next(lease_owner="job-worker", lease_seconds=60)

    assert claimed is run
    assert run.status == "running"
    assert run.lease_owner == "job-worker"
    assert run.lease_expires_at is not None
    assert run.lease_expires_at > datetime.now(tz=UTC)
    assert any("pg_advisory_lock" in sql for sql in session.executed)


@pytest.mark.asyncio
async def test_claim_next_requeues_failed_runs_and_dead_letters_after_budget() -> None:
    run_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    run = SimpleNamespace(
        id=run_id,
        sect_id=sect_id,
        simulation_date=date(2026, 9, 3),
        run_key=f"{sect_id}:2026-09-03",
        status="failed",
        attempts=7,
        max_attempts=8,
        lease_owner="legacy-worker",
        lease_expires_at=None,
        next_retry_at=datetime.now(tz=UTC) - timedelta(minutes=1),
        started_at=None,
        updated_at=datetime.now(tz=UTC) - timedelta(minutes=20),
    )
    session = _SessionStub(candidate=run)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    claimed = await worker.claim_next(lease_owner="job-worker", lease_seconds=60)
    assert claimed is run
    assert run.status == "running"
    assert run.lease_owner == "job-worker"
    assert run.attempts == 8

    await worker.mark_failed(
        run=run, error_code="CHAIN_FAILURE", error_message="retry budget exhausted"
    )
    assert run.status == "dead_letter"
    assert run.error_code == "CHAIN_FAILURE"
    assert run.next_retry_at is None


@pytest.mark.asyncio
async def test_build_simulation_scheduler_selects_job_mode(monkeypatch) -> None:
    monkeypatch.setattr(settings, "simulation_scheduler_mode", "job")
    scheduler = build_simulation_scheduler(SimpleNamespace())
    assert isinstance(scheduler, JobSimulationScheduler)
    assert scheduler.mode == SimulationSchedulerMode.JOB

    monkeypatch.setattr(settings, "simulation_scheduler_mode", "legacy")
    legacy = build_simulation_scheduler(SimpleNamespace())
    assert isinstance(legacy, LegacySimulationScheduler)
    assert legacy.mode == SimulationSchedulerMode.LEGACY


def test_deterministic_seed_fits_signed_bigint() -> None:
    seed = _deterministic_seed(
        sect_id=uuid.UUID("ffffffff-ffff-ffff-ffff-ffffffffffff"),
        simulation_date=date(2099, 12, 31),
        ruleset_version="v1",
    )

    assert 0 <= seed < (1 << 63)


@pytest.mark.asyncio
async def test_commit_deterministic_result_reuses_existing_chronicle_outbox() -> None:
    existing_outbox = SimpleNamespace(id=uuid.uuid4(), idempotency_key="chronicle:key")
    session = _CommitSessionStub(existing_outbox=existing_outbox)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]
    run = SimpleNamespace(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        simulation_date=date(2026, 9, 9),
        status="running",
        committed_at=None,
        updated_at=None,
    )

    await worker.commit_deterministic_result(run=run)

    assert run.status == "chronicle_pending"
    assert run.committed_at is not None
    assert session.added == []


@pytest.mark.asyncio
@pytest.mark.parametrize("enabled", [False, True])
async def test_expedition_resolution_respects_gate_and_precedes_chronicle(
    monkeypatch, enabled: bool
) -> None:
    calls = []
    sect_id = uuid.uuid4()
    run_date = date(2026, 11, 10)

    class _Session:
        @asynccontextmanager
        async def begin_nested(self):
            yield

        async def commit(self):
            calls.append("commit")

    class _Producer:
        def __init__(self, _session):
            pass

        async def produce(self, *, sect_id, simulation_date, deterministic_seed):
            calls.append("produce")

    class _ExpeditionResolver:
        def __init__(self, _session):
            pass

        async def resolve_pending(self, *, limit, sect_id, simulation_date):
            assert limit == 20
            assert sect_id == expected_sect_id
            assert simulation_date == run_date
            calls.append("resolve")
            return 1

    class _StoryIssues:
        def __init__(self, _session):
            pass

        async def mark_dormant(self, *, sect_id, as_of_simulation_date):
            calls.append("mark_dormant")

    expected_sect_id = sect_id
    monkeypatch.setattr(simulation_module, "DailySimulationProducer", _Producer)
    monkeypatch.setattr(
        simulation_module, "ExpeditionResolutionService", _ExpeditionResolver
    )
    monkeypatch.setattr(simulation_module, "StoryIssueProjectionService", _StoryIssues)

    worker = DailySimulationWorker(
        _Session(), resolve_expeditions=enabled  # type: ignore[arg-type]
    )

    async def commit_deterministic_result(*, run):
        calls.append("commit_state")

    async def complete_run_outputs(*, run_id, style, locale):
        calls.append("chronicle")
        return object()

    worker.commit_deterministic_result = commit_deterministic_result
    worker.complete_run_outputs = complete_run_outputs
    run = SimpleNamespace(
        id=uuid.uuid4(),
        sect_id=sect_id,
        simulation_date=run_date,
        deterministic_seed=123,
        status="running",
    )

    await worker.commit_and_finalize(run=run)

    if enabled:
        assert calls.index("resolve") < calls.index("commit_state")
        assert calls.index("resolve") < calls.index("chronicle")
    else:
        assert "resolve" not in calls
