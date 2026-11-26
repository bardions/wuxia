from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import wuxia.application.simulation_service as simulation_module
from wuxia.application.sect_evolution_service import SectEvolutionDiscovery
from wuxia.application.simulation_service import DailySimulationWorker
from wuxia.domain.sect.models import SectEvolutionStage, SectMasteryKind


def test_mastery_drift_summary_requires_a_prior_tier() -> None:
    worker = DailySimulationWorker(SimpleNamespace())
    discovery = SectEvolutionDiscovery(
        discovery_type="mastery_path_drift",
        stage=SectEvolutionStage.DISCOVERED,
        mastery=SectMasteryKind.SWORD,
    )

    with pytest.raises(ValueError, match="requires a prior mastery tier"):
        worker._sect_evolution_discovery_summary(discovery)


class _Result:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _SessionStub:
    def __init__(self, *, outbox_rows, event):
        self._outbox_rows = outbox_rows
        event.severity = 0.5
        if not hasattr(event, "simulation_date"):
            event.simulation_date = date(2026, 11, 5)
        self._event = event
        self._stored_by_id: dict[uuid.UUID, object] = {}
        self.added: list[object] = []
        self._sect = None
        self._goal_rows: list[list[dict[str, object]]] = []
        self._participant_rows: list[tuple[uuid.UUID, object]] = []

    async def execute(self, query):
        query_text = str(query)
        if "agents.goals" in query_text:
            return _Result(self._goal_rows)
        if "event_participants.agent_id" in query_text:
            return _Result(self._participant_rows)
        return _Result(self._outbox_rows)

    async def scalars(self, _query):
        return _Result([self._event] if self._event is not None else [])

    async def get(self, _model, obj_id, **kwargs):
        if obj_id == self._event.id:
            return self._event
        if self._sect is not None and obj_id == self._sect.id:
            return self._sect
        return self._stored_by_id.get(obj_id)

    async def scalar(self, _query):
        return None

    def add(self, obj):
        self.added.append(obj)
        row_id = getattr(obj, "id", None)
        if isinstance(row_id, uuid.UUID):
            self._stored_by_id[row_id] = obj

    async def flush(self):
        return None


class _FakeStory:
    def __init__(self, **kwargs):
        self.id = uuid.uuid4()
        self.__dict__.update(kwargs)


class _FakeMemory:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class _FakeChain:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class _FakeSect:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


@pytest.fixture(autouse=True)
def _isolate_story_issue_projection(monkeypatch):
    monkeypatch.setattr(
        simulation_module,
        "StoryIssueProjectionService",
        lambda _session: SimpleNamespace(open_relationship_tensions=AsyncMock()),
    )


@pytest.mark.asyncio
async def test_relationship_consumer_captures_promotion_memories(monkeypatch) -> None:
    now = datetime.now(tz=UTC)
    event_id = uuid.uuid4()
    sect_id = uuid.uuid4()

    outbox_row = SimpleNamespace(
        id=uuid.uuid4(),
        kind="story.opportunity.relationship",
        status="pending",
        retry_count=0,
        max_retries=10,
        next_retry_at=None,
        last_error=None,
        dead_lettered_at=None,
        published_at=None,
        created_at=now,
        payload={
            "event_id": str(event_id),
            "sect_id": str(sect_id),
            "interaction_kind": "public_praise",
            "opportunities": [
                {
                    "source_agent_id": str(uuid.uuid4()),
                    "target_agent_id": str(uuid.uuid4()),
                    "delta": 9,
                    "story_hook": "status shift through public recognition",
                },
                {
                    "source_agent_id": str(uuid.uuid4()),
                    "target_agent_id": str(uuid.uuid4()),
                    "delta": -10,
                    "story_hook": "face lost before peers",
                },
            ],
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        occurred_at=now,
        story_id=None,
    )

    session = _SessionStub(outbox_rows=[outbox_row], event=event)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "StoryORM", _FakeStory)
    monkeypatch.setattr(simulation_module, "MemoryORM", _FakeMemory)
    monkeypatch.setattr(simulation_module, "StoryEventChainORM", _FakeChain)

    processed = await worker.process_pending_relationship_story_opportunities(limit=10)

    assert processed == 1
    memory_rows = [item for item in session.added if isinstance(item, _FakeMemory)]
    assert len(memory_rows) == 2
    assert any("Promotion memory" in row.summary for row in memory_rows)
    assert all(row.source_event_id == event_id for row in memory_rows)
    # the memories table stores naive UTC
    assert all(row.timestamp == now.astimezone(UTC).replace(tzinfo=None) for row in memory_rows)


@pytest.mark.asyncio
async def test_relationship_consumer_maps_secret_betrayal_to_betrayal_memory(monkeypatch) -> None:
    now = datetime.now(tz=UTC)
    event_id = uuid.uuid4()
    sect_id = uuid.uuid4()

    outbox_row = SimpleNamespace(
        id=uuid.uuid4(),
        kind="story.opportunity.relationship",
        status="pending",
        retry_count=0,
        max_retries=10,
        next_retry_at=None,
        last_error=None,
        dead_lettered_at=None,
        published_at=None,
        created_at=now,
        payload={
            "event_id": str(event_id),
            "sect_id": str(sect_id),
            "interaction_kind": "secret_betrayal",
            "opportunities": [
                {
                    "source_agent_id": str(uuid.uuid4()),
                    "target_agent_id": str(uuid.uuid4()),
                    "delta": -28,
                    "story_hook": "hidden knife and delayed fallout",
                }
            ],
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        occurred_at=now,
        story_id=None,
    )

    session = _SessionStub(outbox_rows=[outbox_row], event=event)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "StoryORM", _FakeStory)
    monkeypatch.setattr(simulation_module, "MemoryORM", _FakeMemory)
    monkeypatch.setattr(simulation_module, "StoryEventChainORM", _FakeChain)

    processed = await worker.process_pending_relationship_story_opportunities(limit=10)

    assert processed == 1
    memory_rows = [item for item in session.added if isinstance(item, _FakeMemory)]
    assert len(memory_rows) == 1
    assert memory_rows[0].summary.startswith("Betrayal memory")
    assert memory_rows[0].emotional_weight < 0


@pytest.mark.asyncio
async def test_relationship_consumer_maps_humiliation_to_defeat_memory(monkeypatch) -> None:
    now = datetime.now(tz=UTC)
    event_id = uuid.uuid4()
    sect_id = uuid.uuid4()

    outbox_row = SimpleNamespace(
        id=uuid.uuid4(),
        kind="story.opportunity.relationship",
        status="pending",
        retry_count=0,
        max_retries=10,
        next_retry_at=None,
        last_error=None,
        dead_lettered_at=None,
        published_at=None,
        created_at=now,
        payload={
            "event_id": str(event_id),
            "sect_id": str(sect_id),
            "interaction_kind": "humiliation",
            "opportunities": [
                {
                    "source_agent_id": str(uuid.uuid4()),
                    "target_agent_id": str(uuid.uuid4()),
                    "delta": -10,
                    "story_hook": "face lost before peers",
                }
            ],
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        occurred_at=now,
        story_id=None,
    )

    session = _SessionStub(outbox_rows=[outbox_row], event=event)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "StoryORM", _FakeStory)
    monkeypatch.setattr(simulation_module, "MemoryORM", _FakeMemory)
    monkeypatch.setattr(simulation_module, "StoryEventChainORM", _FakeChain)

    processed = await worker.process_pending_relationship_story_opportunities(limit=10)

    assert processed == 1
    memory_rows = [item for item in session.added if isinstance(item, _FakeMemory)]
    assert len(memory_rows) == 1
    assert memory_rows[0].summary.startswith("Defeat memory")
    assert memory_rows[0].emotional_weight < 0


@pytest.mark.asyncio
async def test_relationship_consumer_materializes_sect_evolution_discovery_events(
    monkeypatch,
) -> None:
    now = datetime.now(tz=UTC)
    event_id = uuid.uuid4()
    sect_id = uuid.uuid4()

    outbox_row = SimpleNamespace(
        id=uuid.uuid4(),
        kind="story.opportunity.relationship",
        status="pending",
        retry_count=0,
        max_retries=10,
        next_retry_at=None,
        last_error=None,
        dead_lettered_at=None,
        published_at=None,
        created_at=now,
        payload={
            "event_id": str(event_id),
            "sect_id": str(sect_id),
            "interaction_kind": "public_praise",
            "opportunities": [
                {
                    "source_agent_id": str(uuid.uuid4()),
                    "target_agent_id": str(uuid.uuid4()),
                    "delta": 9,
                    "story_hook": "status shift through public recognition",
                }
            ],
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        occurred_at=now,
        simulation_date=now.date(),
        story_id=None,
    )

    session = _SessionStub(outbox_rows=[outbox_row], event=event)
    session._sect = _FakeSect(
        id=sect_id,
        player_id=uuid.uuid4(),
        name="Azure Court",
        tier="mortal",
        qi_current=50.0,
        qi_lifetime_total=50.0,
        qi_last_updated=now,
        created_at=now,
        momentum_current=20.0,
        momentum_cap=100.0,
        momentum_last_updated=now,
        specialization="diplomatic",
        specialization_tier="founder",
        evolution_mastery_states={},
        evolution_identity_summary={},
    )
    session._goal_rows = [
        [
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "lead_sect", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
        ]
    ]
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "StoryORM", _FakeStory)
    monkeypatch.setattr(simulation_module, "MemoryORM", _FakeMemory)
    monkeypatch.setattr(simulation_module, "StoryEventChainORM", _FakeChain)

    processed = await worker.process_pending_relationship_story_opportunities(limit=10)

    assert processed == 1
    discovery_events = [
        item
        for item in session.added
        if getattr(item, "event_type", None) == simulation_module.EventType.DISCOVERY
        and getattr(item, "context", {}).get("system") == "sect_evolution"
    ]
    assert discovery_events
    assert any(item.context.get("discovery_type") == "mastery" for item in discovery_events)
    assert any(
        item.context.get("stage") == SectEvolutionStage.DISCOVERED.value
        for item in discovery_events
    )
    assert any(
        SectMasteryKind.SCHOLAR.value in item.context.get("dominant_masteries", [])
        for item in discovery_events
    )


@pytest.mark.asyncio
async def test_relationship_consumer_materializes_sect_evolution_drift_events(monkeypatch) -> None:
    now = datetime.now(tz=UTC)
    event_id = uuid.uuid4()
    sect_id = uuid.uuid4()

    outbox_row = SimpleNamespace(
        id=uuid.uuid4(),
        kind="story.opportunity.relationship",
        status="pending",
        retry_count=0,
        max_retries=10,
        next_retry_at=None,
        last_error=None,
        dead_lettered_at=None,
        published_at=None,
        created_at=now,
        payload={
            "event_id": str(event_id),
            "sect_id": str(sect_id),
            "interaction_kind": "public_praise",
            "opportunities": [
                {
                    "source_agent_id": str(uuid.uuid4()),
                    "target_agent_id": str(uuid.uuid4()),
                    "delta": 8,
                    "story_hook": "courtly praise and quiet repositioning",
                }
            ],
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        occurred_at=now,
        simulation_date=now.date(),
        story_id=None,
    )

    session = _SessionStub(outbox_rows=[outbox_row], event=event)
    session._sect = _FakeSect(
        id=sect_id,
        player_id=uuid.uuid4(),
        name="Iron Gale Sect",
        tier="mortal",
        qi_current=50.0,
        qi_lifetime_total=50.0,
        qi_last_updated=now,
        created_at=now,
        momentum_current=20.0,
        momentum_cap=100.0,
        momentum_last_updated=now,
        specialization="martial",
        specialization_tier="founder",
        evolution_mastery_states={
            "sword": {
                "kind": "sword",
                "score": 68.0,
                "stage": "discovered",
                "last_reinforced_at": now.isoformat(),
            }
        },
        evolution_identity_summary={
            "dominant_masteries": ["sword"],
            "composite_identity": None,
            "stage": "discovered",
        },
    )
    session._goal_rows = [
        [
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "lead_sect", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
        ]
    ]
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "StoryORM", _FakeStory)
    monkeypatch.setattr(simulation_module, "MemoryORM", _FakeMemory)
    monkeypatch.setattr(simulation_module, "StoryEventChainORM", _FakeChain)

    processed = await worker.process_pending_relationship_story_opportunities(limit=10)

    assert processed == 1
    drift_events = [
        item
        for item in session.added
        if getattr(item, "event_type", None) == simulation_module.EventType.DISCOVERY
        and getattr(item, "context", {}).get("discovery_type") == "mastery_drift"
    ]
    assert drift_events
    assert drift_events[0].context.get("mastery") == "sword"
    assert (
        drift_events[0].context.get("summary")
        == "Sect mastery in sword recedes from public recognition."
    )
