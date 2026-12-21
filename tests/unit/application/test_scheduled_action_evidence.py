from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from wuxia.application.sect_evolution_service import SectEvolutionScoringService
from wuxia.domain.events.models import EventParticipantRole
from wuxia.domain.sect.evidence import EvidenceKind, extract_event_evidence
from wuxia.domain.sect.models import Sect, SectTier
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.repositories import SQLAlchemySectActionIdempotencyRepository


class _Result:
    def __init__(self, rows: list[object]) -> None:
        self._rows = rows

    def scalars(self) -> _Result:
        return self

    def all(self) -> list[object]:
        return self._rows


class _Session:
    def __init__(self, row: object) -> None:
        self.row = row
        self.row.player_id = uuid.uuid4()
        self.added: list[object] = []

    async def scalar(self, _query: object) -> object:
        return SimpleNamespace(player_id=self.row.player_id)

    async def execute(self, _query: object) -> _Result:
        return _Result([self.row])

    def add(self, item: object) -> None:
        self.added.append(item)

    async def flush(self) -> None:
        return None


@pytest.mark.asyncio
async def test_completed_research_persists_actor_and_typed_knowledge_provenance() -> None:
    now = datetime(2026, 10, 12, tzinfo=UTC)
    actor_id = uuid.uuid4()
    event_id = uuid.uuid4()
    row = SimpleNamespace(
        status="committed",
        expected_return_at=now,
        response_payload={
            "action": "research",
            "acting_agent_id": str(actor_id),
            "event_id": str(event_id),
        },
        resolution_event_id=event_id,
        sect_id=uuid.uuid4(),
        completed_at=None,
    )
    session = _Session(row)
    repository = SQLAlchemySectActionIdempotencyRepository(session)  # type: ignore[arg-type]

    completed = await repository.complete_due(now=now, limit=1)

    (event,) = [item for item in session.added if isinstance(item, EventORM)]
    (participant,) = [item for item in session.added if isinstance(item, EventParticipantORM)]
    assert completed == 1
    assert event.context["evidence_types"] == ["knowledge"]
    assert event.context["evidence_qualifier"] == "research"
    assert participant.agent_id == actor_id
    assert participant.role is EventParticipantRole.INITIATOR
    (record,) = extract_event_evidence(
        event_id=event.id,
        event_type=event.event_type.value,
        context=event.context,
        participant_ids=((participant.agent_id, participant.role.value),),
        occurred_at=event.occurred_at,
    )
    assert record.kind is EvidenceKind.KNOWLEDGE
    assert record.actor_id == str(actor_id)

    sect = Sect(
        id=row.sect_id,
        player_id=uuid.uuid4(),
        name="Research Sect",
        tier=SectTier.MORTAL,
        qi_current=0.0,
        qi_lifetime_total=0.0,
        qi_last_updated=now,
        created_at=now,
    )
    service = SectEvolutionScoringService()
    assert service.record_event_evidence(
        sect,
        event_id=event.id,
        event_type=event.event_type.value,
        context=event.context,
        participant_ids=((participant.agent_id, participant.role.value),),
        occurred_at=event.occurred_at,
    )
    assert sect.identity_summary.evidence_records == (record,)
    assert not service.record_event_evidence(
        sect,
        event_id=event.id,
        event_type=event.event_type.value,
        context=event.context,
        participant_ids=((participant.agent_id, participant.role.value),),
        occurred_at=event.occurred_at,
    )


@pytest.mark.asyncio
async def test_completed_focused_research_copies_declared_focus_to_event() -> None:
    now = datetime(2026, 10, 12, tzinfo=UTC)
    event_id = uuid.uuid4()
    row = SimpleNamespace(
        status="committed",
        expected_return_at=now,
        response_payload={
            "action": "research",
            "acting_agent_id": str(uuid.uuid4()),
            "research_focus": "archive_records",
            "event_id": str(event_id),
        },
        resolution_event_id=event_id,
        sect_id=uuid.uuid4(),
        completed_at=None,
    )
    session = _Session(row)

    await SQLAlchemySectActionIdempotencyRepository(session).complete_due(now=now, limit=1)  # type: ignore[arg-type]

    (event,) = [item for item in session.added if isinstance(item, EventORM)]
    assert event.context["research_focus"] == "archive_records"


@pytest.mark.asyncio
async def test_legacy_research_completion_without_actor_has_no_knowledge_tag() -> None:
    now = datetime(2026, 10, 12, tzinfo=UTC)
    event_id = uuid.uuid4()
    row = SimpleNamespace(
        status="committed",
        expected_return_at=now,
        response_payload={"action": "research", "event_id": str(event_id)},
        resolution_event_id=event_id,
        sect_id=uuid.uuid4(),
        completed_at=None,
    )
    session = _Session(row)
    repository = SQLAlchemySectActionIdempotencyRepository(session)  # type: ignore[arg-type]

    await repository.complete_due(now=now, limit=1)

    (event,) = [item for item in session.added if isinstance(item, EventORM)]
    assert "evidence_types" not in event.context
    assert not any(isinstance(item, EventParticipantORM) for item in session.added)


@pytest.mark.asyncio
async def test_research_completion_copies_snapshot_without_rereading_wisdom(monkeypatch) -> None:
    from datetime import timedelta

    from wuxia.core.config import settings
    from wuxia.domain.agents.research_timing import build_research_timing_effect

    now = datetime(2026, 10, 12, tzinfo=UTC)
    actor_id = uuid.uuid4()
    audit = build_research_timing_effect(
        base_seconds=14400, researcher_id=actor_id, wisdom=60, enabled=True
    ).model_dump(mode="json")
    row = SimpleNamespace(
        status="committed",
        expected_return_at=now,
        response_payload={
            "action": "research",
            "acting_agent_id": str(actor_id),
            "occurred_at": (now - timedelta(seconds=13968)).isoformat(),
            "research_timing_effect": audit,
        },
        resolution_event_id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        completed_at=None,
    )
    session = _Session(row)
    monkeypatch.setattr(settings, "wisdom_research_effect_enabled", False)
    await SQLAlchemySectActionIdempotencyRepository(session).complete_due(now=now, limit=1)
    (event,) = [item for item in session.added if isinstance(item, EventORM)]
    assert event.context["research_timing_effect"] == audit
    assert event.occurred_at.replace(tzinfo=UTC) == row.expected_return_at
    assert row.completed_at == now


@pytest.mark.asyncio
async def test_completion_rejects_corrupted_audit_before_creating_event() -> None:
    row = SimpleNamespace(
        status="committed",
        expected_return_at=datetime(2026, 10, 12, tzinfo=UTC),
        response_payload={"action": "research", "research_timing_effect": {}},
        resolution_event_id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        completed_at=None,
    )
    session = _Session(row)
    with pytest.raises(ValueError):
        await SQLAlchemySectActionIdempotencyRepository(session).complete_due(
            now=row.expected_return_at, limit=1
        )
    assert not session.added
