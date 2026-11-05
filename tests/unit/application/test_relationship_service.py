from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest

from wuxia.application.relationship_service import RelationshipService
from wuxia.domain.agents.models import RelationshipType
from wuxia.domain.agents.relationship_interactions import RelationshipInteractionKind


class _SessionStub:
    def __init__(self) -> None:
        self.added: list[object] = []

    def add(self, obj: object) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        return None


class _FakeEvent:
    def __init__(self, **kwargs) -> None:
        self.id = uuid.uuid4()
        self.__dict__.update(kwargs)


class _FakeParticipant:
    def __init__(self, **kwargs) -> None:
        self.__dict__.update(kwargs)


class _FakeRelationshipChange:
    def __init__(self, **kwargs) -> None:
        self.__dict__.update(kwargs)


class _FakeOutbox:
    def __init__(self, **kwargs) -> None:
        self.__dict__.update(kwargs)


def _patch_orm_fakes(monkeypatch) -> None:
    monkeypatch.setattr(
        "wuxia.application.relationship_service.EventORM",
        _FakeEvent,
    )
    monkeypatch.setattr(
        "wuxia.application.relationship_service.EventParticipantORM",
        _FakeParticipant,
    )
    monkeypatch.setattr(
        "wuxia.application.relationship_service.RelationshipChangeORM",
        _FakeRelationshipChange,
    )
    monkeypatch.setattr(
        "wuxia.application.relationship_service.EventOutboxORM",
        _FakeOutbox,
    )


@pytest.mark.asyncio
async def test_apply_interaction_persists_event_and_story_opportunities(monkeypatch) -> None:
    sect_id = uuid.uuid4()
    source_id = uuid.uuid4()
    target_id = uuid.uuid4()
    occurred_at = datetime.now(tz=UTC)

    session = _SessionStub()
    service = RelationshipService(session)  # type: ignore[arg-type]

    _patch_orm_fakes(monkeypatch)

    source_rel = _relationship_row(
        sect_id=sect_id,
        source_agent_id=source_id,
        target_agent_id=target_id,
        score=0,
    )
    target_rel = _relationship_row(
        sect_id=sect_id,
        source_agent_id=target_id,
        target_agent_id=source_id,
        score=0,
    )

    rel_map = {(source_id, target_id): source_rel, (target_id, source_id): target_rel}

    async def _require_agent_in_sect(**_kwargs) -> None:
        return None

    async def _get_or_create_relationship(**kwargs):
        return rel_map[(kwargs["source_agent_id"], kwargs["target_agent_id"])]

    monkeypatch.setattr(service, "_require_agent_in_sect", _require_agent_in_sect)
    monkeypatch.setattr(service, "_get_or_create_relationship", _get_or_create_relationship)

    result = await service.apply_interaction(
        sect_id=sect_id,
        source_agent_id=source_id,
        target_agent_id=target_id,
        interaction_kind=RelationshipInteractionKind.SHARED_TRAINING,
        occurred_at=occurred_at,
        simulation_date=date(2026, 11, 5),
    )

    assert result.event_id is not None
    assert len(result.opportunities) == 2

    events = [row for row in session.added if isinstance(row, _FakeEvent)]
    participants = [row for row in session.added if isinstance(row, _FakeParticipant)]
    changes = [row for row in session.added if isinstance(row, _FakeRelationshipChange)]
    outbox_rows = [row for row in session.added if isinstance(row, _FakeOutbox)]

    assert len(events) == 1
    assert len(participants) == 2
    assert len(changes) == 2
    assert len(outbox_rows) == 1
    assert outbox_rows[0].kind == "story.opportunity.relationship"

    assert source_rel.score == 8
    assert target_rel.score == 8
    assert source_rel.last_event_id == result.event_id
    assert target_rel.last_event_id == result.event_id


@pytest.mark.asyncio
async def test_apply_interaction_clamps_score_to_negative_bound(monkeypatch) -> None:
    sect_id = uuid.uuid4()
    source_id = uuid.uuid4()
    target_id = uuid.uuid4()
    occurred_at = datetime.now(tz=UTC)

    session = _SessionStub()
    service = RelationshipService(session)  # type: ignore[arg-type]

    _patch_orm_fakes(monkeypatch)

    source_rel = _relationship_row(
        sect_id=sect_id,
        source_agent_id=source_id,
        target_agent_id=target_id,
        score=-95,
    )
    target_rel = _relationship_row(
        sect_id=sect_id,
        source_agent_id=target_id,
        target_agent_id=source_id,
        score=-95,
    )

    rel_map = {(source_id, target_id): source_rel, (target_id, source_id): target_rel}

    async def _require_agent_in_sect(**_kwargs) -> None:
        return None

    async def _get_or_create_relationship(**kwargs):
        return rel_map[(kwargs["source_agent_id"], kwargs["target_agent_id"])]

    monkeypatch.setattr(service, "_require_agent_in_sect", _require_agent_in_sect)
    monkeypatch.setattr(service, "_get_or_create_relationship", _get_or_create_relationship)

    await service.apply_interaction(
        sect_id=sect_id,
        source_agent_id=source_id,
        target_agent_id=target_id,
        interaction_kind=RelationshipInteractionKind.SECRET_BETRAYAL,
        occurred_at=occurred_at,
        simulation_date=date(2026, 11, 5),
    )

    assert source_rel.score == -100
    assert target_rel.score == -100
    assert source_rel.relationship_type == RelationshipType.ENEMY
    assert target_rel.relationship_type == RelationshipType.ENEMY


def _relationship_row(
    *,
    sect_id: uuid.UUID,
    source_agent_id: uuid.UUID,
    target_agent_id: uuid.UUID,
    score: int,
):
    return SimpleNamespace(
        id=uuid.uuid4(),
        sect_id=sect_id,
        source_agent_id=source_agent_id,
        target_agent_id=target_agent_id,
        relationship_type=RelationshipType.NEUTRAL,
        score=score,
        previous_type=None,
        last_event_id=None,
        updated_at=datetime.now(tz=UTC),
    )
