from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

import wuxia.application.worker_plane as worker_plane_module
import wuxia.worker as worker_entrypoint
from wuxia.application.worker_plane import WorkerPlane, WorkerPlaneConfig, WorkerTickResult
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.worker_metrics import WorkerFailureTickORM


def test_worker_config_defaults_history_layer_on(monkeypatch):
    monkeypatch.setattr(worker_entrypoint.settings, "alpha_history_layer_enabled", True)
    assert worker_entrypoint._build_config().alpha_history_layer_enabled is True

    monkeypatch.setattr(worker_entrypoint.settings, "alpha_history_layer_enabled", False)
    assert worker_entrypoint._build_config().alpha_history_layer_enabled is False


class _ScalarResult:
    def __init__(self, value: bool):
        self._value = value

    def scalar_one(self) -> bool:
        return self._value


class _SessionStub:
    def __init__(self, *, acquired: bool):
        self.acquired = acquired
        self.executed: list[str] = []
        self.rollback_calls = 0
        self.commit_calls = 0
        self.added: list[object] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def execute(self, statement, _params=None):
        sql = str(statement)
        self.executed.append(sql)
        if "pg_try_advisory_lock" in sql:
            return _ScalarResult(self.acquired)
        return SimpleNamespace()

    async def rollback(self):
        self.rollback_calls += 1

    async def commit(self):
        self.commit_calls += 1

    def add(self, item: object) -> None:
        self.added.append(item)


async def _false_async() -> bool:
    return False


async def _zero_async() -> int:
    return 0


@pytest.mark.asyncio
async def test_run_once_aggregates_worker_loop_results(monkeypatch: pytest.MonkeyPatch) -> None:
    plane = WorkerPlane(
        session_factory=lambda: _SessionStub(acquired=True),  # type: ignore[arg-type]
        config=WorkerPlaneConfig(worker_id="worker-test"),
    )

    async def _recover() -> int:
        return 2

    async def _finalize() -> bool:
        return True

    async def _outbox(*, limit: int | None = None) -> int:
        assert limit is None
        return 3

    monkeypatch.setattr(plane, "run_stale_recovery_once", _recover)
    monkeypatch.setattr(plane, "run_finalize_once", _finalize)
    monkeypatch.setattr(plane, "run_outbox_once", _outbox)
    monkeypatch.setattr(plane, "run_action_lifecycle_once", _zero_async)
    monkeypatch.setattr(plane, "run_treaty_lifecycle_once", _zero_async)
    monkeypatch.setattr(plane, "run_archive_snapshot_if_due", lambda: _false_async())
    monkeypatch.setattr(plane, "run_npc_decisions_once", lambda: _zero_async())

    result = await plane.run_once()

    assert result.stale_outbox_requeued == 2
    assert result.claimed_runs == 1
    assert result.finalized_runs == 1
    assert result.completion_items_processed == 3
    assert result.failures == 0
    assert result.did_work is True


@pytest.mark.asyncio
async def test_worker_failure_tick_persists_only_failure_count() -> None:
    session = _SessionStub(acquired=True)
    plane = WorkerPlane(
        session_factory=lambda: session,  # type: ignore[arg-type]
        config=WorkerPlaneConfig(worker_id="worker-metrics-test"),
    )
    timestamp = datetime(2026, 10, 23, 12, tzinfo=UTC)

    await plane._persist_failure_tick(WorkerTickResult(timestamp=timestamp))
    assert session.added == []
    assert session.commit_calls == 0

    await plane._persist_failure_tick(WorkerTickResult(timestamp=timestamp, failures=2))
    (metric,) = session.added
    assert isinstance(metric, WorkerFailureTickORM)
    assert metric.worker_id == "worker-metrics-test"
    assert metric.occurred_at == timestamp
    assert metric.failure_count == 2
    assert session.commit_calls == 1


@pytest.mark.asyncio
async def test_run_archive_snapshot_once_materializes_snapshot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = _SessionStub(acquired=True)
    plane = WorkerPlane(
        session_factory=lambda: session,  # type: ignore[arg-type]
        config=WorkerPlaneConfig(worker_id="worker-test"),
    )

    captured = {}

    async def fake_materialize(self, *, year: int, season: str, **kwargs):
        captured["year"] = year
        captured["season"] = season
        return None

    monkeypatch.setattr(
        "wuxia.application.archive_service.ArchiveService.materialize_seasonal_snapshot",
        fake_materialize,
    )

    success = await plane.run_archive_snapshot_once(year=2)
    assert success is True
    assert captured["year"] == 2


@pytest.mark.asyncio
async def test_run_once_shadow_mode_skips_finalize_and_outbox(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plane = WorkerPlane(
        session_factory=lambda: _SessionStub(acquired=True),  # type: ignore[arg-type]
        config=WorkerPlaneConfig(worker_id="worker-test", shadow_mode=True),
    )

    calls = {"finalize": 0, "outbox": 0}

    async def _recover() -> int:
        return 1

    async def _finalize() -> bool:
        calls["finalize"] += 1
        return True

    async def _outbox(*, limit: int | None = None) -> int:
        del limit
        calls["outbox"] += 1
        return 1

    monkeypatch.setattr(plane, "run_stale_recovery_once", _recover)
    monkeypatch.setattr(plane, "run_finalize_once", _finalize)
    monkeypatch.setattr(plane, "run_outbox_once", _outbox)

    result = await plane.run_once()

    assert result.stale_outbox_requeued == 1
    assert result.claimed_runs == 0
    assert result.finalized_runs == 0
    assert result.completion_items_processed == 0
    assert calls["finalize"] == 0
    assert calls["outbox"] == 0


@pytest.mark.asyncio
async def test_with_advisory_lock_skips_when_not_acquired() -> None:
    session = _SessionStub(acquired=False)
    plane = WorkerPlane(
        session_factory=lambda: session,  # type: ignore[arg-type]
        config=WorkerPlaneConfig(worker_id="worker-test"),
    )

    called = False

    async def _operation(_session):
        nonlocal called
        called = True
        return 1

    result = await plane._with_advisory_lock("worker:test-lock", _operation)

    assert result is None
    assert called is False
    assert session.rollback_calls == 1
    assert any("pg_try_advisory_lock" in sql for sql in session.executed)


@pytest.mark.asyncio
async def test_outbox_cycle_runs_historical_site_projection_in_same_session(monkeypatch):
    session = _SessionStub(acquired=True)
    plane = WorkerPlane(
        session_factory=lambda: session,  # type: ignore[arg-type]
        config=WorkerPlaneConfig(
            worker_id="worker-sites",
            lease_seconds=45,
            alpha_history_layer_enabled=True,
        ),
    )
    observed = {}

    async def fake_chronicle(self, *, limit):
        observed["chronicle_limit"] = limit
        return 2

    async def fake_traversals(db_session, *, now, limit):
        observed.update(traversal_session=db_session, traversal_now=now, traversal_limit=limit)
        return 2

    async def fake_projection(db_session, *, limit, worker_id, lease_seconds):
        observed.update(
            session=db_session,
            limit=limit,
            worker_id=worker_id,
            lease_seconds=lease_seconds,
        )
        return 1

    async def fake_origin_projection(db_session, *, limit, worker_id, lease_seconds):
        observed["origin_projection_session"] = db_session
        return 0

    monkeypatch.setattr(
        "wuxia.application.simulation_service.DailySimulationWorker.process_pending_chronicle_completions",
        fake_chronicle,
    )
    monkeypatch.setattr(worker_plane_module, "resolve_due_route_traversals", fake_traversals)
    monkeypatch.setattr(
        worker_plane_module, "process_pending_archive_fire_projections", fake_projection
    )
    monkeypatch.setattr(
        worker_plane_module, "process_pending_site_origin_projections", fake_origin_projection
    )

    assert await plane.run_outbox_once(limit=7) == 5
    assert observed.pop("traversal_now").tzinfo == UTC
    assert observed == {
        "chronicle_limit": 7,
        "traversal_session": session,
        "traversal_limit": 7,
        "session": session,
        "limit": 7,
        "worker_id": "worker-sites:historical-sites",
        "lease_seconds": 45,
        "origin_projection_session": session,
    }
    assert session.commit_calls == 1


@pytest.mark.asyncio
async def test_history_projection_loops_are_dormant_but_routes_drain_when_disabled(monkeypatch):
    session = _SessionStub(acquired=True)
    plane = WorkerPlane(
        session_factory=lambda: session,  # type: ignore[arg-type]
        config=WorkerPlaneConfig(
            worker_id="worker-history-off",
            alpha_history_layer_enabled=False,
        ),
    )
    observed = {"chronicles": 0}

    async def fake_chronicle(self, *, limit):
        observed["chronicles"] += 1
        return 2

    async def fake_traversals(db_session, *, now, limit):
        observed.update(
            route_session=db_session,
            route_now=now,
            route_limit=limit,
        )
        return 1

    async def unexpected_projection(*_args, **_kwargs):
        raise AssertionError("historical projections must stay off by default")

    monkeypatch.setattr(
        "wuxia.application.simulation_service.DailySimulationWorker.process_pending_chronicle_completions",
        fake_chronicle,
    )
    monkeypatch.setattr(worker_plane_module, "resolve_due_route_traversals", fake_traversals)
    monkeypatch.setattr(
        worker_plane_module, "process_pending_archive_fire_projections", unexpected_projection
    )
    monkeypatch.setattr(
        worker_plane_module, "process_pending_site_origin_projections", unexpected_projection
    )

    assert await plane.run_outbox_once(limit=7) == 3
    assert observed["chronicles"] == 1
    assert observed["route_session"] is session
    assert observed["route_limit"] == 7
    assert session.commit_calls == 1


@pytest.mark.asyncio
async def test_completed_expedition_action_does_not_create_a_site(monkeypatch):
    due_row = SimpleNamespace(
        response_payload={"action": "expedition"},
        resolution_event_id=uuid.uuid4(),
    )

    class _Rows:
        def scalars(self):
            return self

        def all(self):
            return [due_row]

    class _ActionSession(_SessionStub):
        async def execute(self, statement, params=None):
            if "pg_" in str(statement):
                return await super().execute(statement, params)
            return _Rows()

    session = _ActionSession(acquired=True)
    plane = WorkerPlane(
        session_factory=lambda: session,  # type: ignore[arg-type]
        config=WorkerPlaneConfig(
            worker_id="worker-no-synthetic-site",
            alpha_history_layer_enabled=True,
        ),
    )
    producer_calls = []

    class _UnexpectedSiteOriginProducer:
        def __init__(self, _session):
            producer_calls.append("constructed")

    async def fake_complete_due(self, *, now, limit):
        return 1

    monkeypatch.setattr(
        worker_plane_module,
        "SiteOriginEventProducer",
        _UnexpectedSiteOriginProducer,
        raising=False,
    )
    monkeypatch.setattr(
        worker_plane_module.SQLAlchemySectActionIdempotencyRepository,
        "complete_due",
        fake_complete_due,
    )

    assert await plane.run_action_lifecycle_once(limit=1) == 1
    assert producer_calls == []
    assert session.added == []


@pytest.mark.asyncio
async def test_treaty_lifecycle_runs_under_worker_advisory_transaction(monkeypatch):
    session = _SessionStub(acquired=True)
    plane = WorkerPlane(
        session_factory=lambda: session,  # type: ignore[arg-type]
        config=WorkerPlaneConfig(worker_id="worker-treaties", completion_limit=9),
    )
    observed = {}

    async def fake_fulfill(db_session, *, now, limit):
        observed.update(session=db_session, now=now, limit=limit)
        return 4

    monkeypatch.setattr(worker_plane_module, "fulfill_due_treaties", fake_fulfill)

    assert await plane.run_treaty_lifecycle_once() == 4
    assert observed["session"] is session
    assert observed["limit"] == 9
    assert observed["now"].tzinfo is UTC
    assert session.commit_calls == 1


@pytest.mark.asyncio
async def test_with_advisory_lock_executes_and_unlocks() -> None:
    session = _SessionStub(acquired=True)
    plane = WorkerPlane(
        session_factory=lambda: session,  # type: ignore[arg-type]
        config=WorkerPlaneConfig(worker_id="worker-test"),
    )

    async def _operation(_session) -> int:
        return 7

    result = await plane._with_advisory_lock("worker:test-lock", _operation)

    assert result == 7
    assert any("pg_try_advisory_lock" in sql for sql in session.executed)
    assert any("pg_advisory_unlock" in sql for sql in session.executed)
    assert session.commit_calls >= 1


@pytest.mark.asyncio
async def test_lifecycle_projects_research_evidence_idempotently() -> None:
    now = datetime(2026, 10, 12, tzinfo=UTC)
    sect_id, actor_id, event_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    event = EventORM(
        id=event_id,
        sect_id=sect_id,
        event_type=EventType.DISCOVERY,
        severity=0.35,
        context={
            "system": "sect_action_lifecycle",
            "action": "research",
            "evidence_types": ["knowledge"],
            "evidence_qualifier": "research",
        },
        occurred_at=now,
    )
    sect_row = SimpleNamespace(
        id=sect_id,
        player_id=uuid.uuid4(),
        name="Jade Archive Sect",
        tier=SectTier.MORTAL,
        qi_current=0.0,
        qi_lifetime_total=0.0,
        qi_last_updated=now,
        created_at=now,
        momentum_current=20.0,
        momentum_cap=100.0,
        momentum_last_updated=now,
        specialization="balanced",
        specialization_tier="founder",
        evolution_mastery_states={},
        evolution_identity_summary={},
    )

    class _Rows:
        def all(self):
            return [(actor_id, EventParticipantRole.INITIATOR)]

    class _Session:
        async def get(self, model, object_id, **_kwargs):
            if model is EventORM and object_id == event_id:
                return event
            if model is SectORM and object_id == sect_id:
                return sect_row
            return None

        async def execute(self, _query):
            return _Rows()

    due_row = SimpleNamespace(
        id=uuid.uuid4(),
        response_payload={"action": "research", "acting_agent_id": str(actor_id)},
        status="resolved",
        expected_return_at=now,
        completed_at=now,
        resolution_event_id=event_id,
        sect_id=sect_id,
    )

    await WorkerPlane._record_research_evidence_for_due_rows(
        _Session(),
        [due_row],  # type: ignore[arg-type]
    )
    first_projection = sect_row.evolution_identity_summary
    await WorkerPlane._record_research_evidence_for_due_rows(
        _Session(),
        [due_row],  # type: ignore[arg-type]
    )

    records = sect_row.evolution_identity_summary["evidence_records"]
    assert len(records) == 1
    assert records[0]["actor_id"] == str(actor_id)
    assert first_projection == sect_row.evolution_identity_summary
