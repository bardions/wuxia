import uuid
from datetime import datetime, timedelta, timezone

import pytest

from wuxia.application.chronicle_pipeline import (
    ChronicleBudget,
    ChroniclePipeline,
    MemorySignal,
    RelationshipSignal,
)
from wuxia.domain.events.models import Event, EventParticipant, EventParticipantRole, EventType
from wuxia.domain.sect.models import SectSpecialization


def _event(*, event_type: EventType, severity: float, minutes: int) -> Event:
    event_id = uuid.uuid4()
    agent_id = uuid.uuid4()
    occurred_at = datetime(2026, 9, 2, 9, 0, tzinfo=timezone.utc) + timedelta(minutes=minutes)
    return Event(
        id=event_id,
        sect_id=uuid.uuid4(),
        event_type=event_type,
        severity=severity,
        context={"headline": event_type.value},
        occurred_at=occurred_at,
        participants=[
            EventParticipant(
                event_id=event_id,
                agent_id=agent_id,
                role=EventParticipantRole.INITIATOR,
            )
        ],
    )


def _memory(*, agent_id: uuid.UUID, event_id: uuid.UUID, importance: float, emotion: float) -> MemorySignal:
    return MemorySignal(
        agent_id=agent_id,
        event_id=event_id,
        summary="Sword intent pierced morning fog.",
        importance=importance,
        emotional_weight=emotion,
        memory_type="triumph",
    )


def _relationship(*, target_agent_id: uuid.UUID, event_id: uuid.UUID, score: int) -> RelationshipSignal:
    return RelationshipSignal(
        agent_id=target_agent_id,
        target_agent_id=target_agent_id,
        score=score,
        relationship_type="friend",
        previous_type="neutral",
        last_event_id=event_id,
    )


@pytest.mark.asyncio
async def test_pipeline_fallback_and_budgets() -> None:
    first = _event(event_type=EventType.BREAKTHROUGH, severity=0.9, minutes=0)
    second = _event(event_type=EventType.TRAINING, severity=0.2, minutes=5)

    memories = [_memory(agent_id=first.participants[0].agent_id, event_id=first.id, importance=0.9, emotion=0.8)]
    relationships = [_relationship(target_agent_id=first.participants[0].agent_id, event_id=first.id, score=80)]
    names = {first.participants[0].agent_id: "Lin Mei", second.participants[0].agent_id: "Han Zhen"}

    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(max_events=2, max_daily_words=70, max_journal_entries=2, max_journal_words=25)
    )
    result = await pipeline.generate(
        events=[second, first],
        memories=memories,
        relationships=relationships,
        agent_names=names,
        allow_llm=False,
    )

    assert result.used_fallback is True
    assert len(result.selected_event_ids) == 2
    assert len(result.daily_chronicle.split()) <= 70
    assert len(result.journal_entries) <= 2
    for entry in result.journal_entries:
        assert len(entry.text.split()) <= 25


@pytest.mark.asyncio
async def test_pipeline_deterministic_priority_order() -> None:
    # Same severity; priority should be stable by event-type weight then occurred_at/id.
    e1 = _event(event_type=EventType.TRAINING, severity=0.5, minutes=2)
    e2 = _event(event_type=EventType.CONFLICT, severity=0.5, minutes=1)
    e3 = _event(event_type=EventType.CONFLICT, severity=0.5, minutes=3)

    pipeline = ChroniclePipeline(budget=ChronicleBudget(max_events=3, max_fact_chars=9999))
    result_a = await pipeline.generate(
        events=[e1, e2, e3],
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=False,
    )
    result_b = await pipeline.generate(
        events=[e3, e1, e2],
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=False,
    )

    assert result_a.selected_event_ids == result_b.selected_event_ids
    # Conflict should outrank training due to deterministic type weighting.
    assert result_a.selected_event_ids[0] in (e2.id, e3.id)


@pytest.mark.asyncio
async def test_pipeline_uses_selected_culture_for_fallback_narrative() -> None:
    event = _event(event_type=EventType.TRAINING, severity=0.4, minutes=0)
    pipeline = ChroniclePipeline(budget=ChronicleBudget(max_events=1, max_daily_words=80))

    result = await pipeline.generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={event.participants[0].agent_id: "Lady Elowen"},
        allow_llm=False,
        culture_slug="western_kingdom",
        locale="en-GB",
    )

    assert "bannered tower" in result.daily_chronicle.lower() or "court" in result.daily_chronicle.lower()
    assert "mountain temple" not in result.daily_chronicle.lower()


@pytest.mark.asyncio
async def test_pipeline_prioritizes_martial_events_for_martial_specialization() -> None:
    training = _event(event_type=EventType.TRAINING, severity=0.5, minutes=0)
    conflict = _event(event_type=EventType.CONFLICT, severity=0.5, minutes=1)
    pipeline = ChroniclePipeline(budget=ChronicleBudget(max_events=2, max_fact_chars=9999))

    result = await pipeline.generate(
        events=[training, conflict],
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=False,
        sect_specialization=SectSpecialization.MARTIAL,
    )

    assert result.selected_event_ids[0] == conflict.id
    assert result.scoring_trace[0].event.event_type is EventType.CONFLICT


@pytest.mark.asyncio
async def test_story_chain_generation_accepts_specialization_bias() -> None:
    from wuxia.domain.events.story_chain_rules import build_story_chain_steps

    now = __import__("datetime").datetime.now(tz=__import__("datetime").timezone.utc)
    steps = build_story_chain_steps(
        root_event_id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        interaction_kind="public humiliation",
        opportunities=[
            {
                "source_agent_id": str(uuid.uuid4()),
                "target_agent_id": str(uuid.uuid4()),
                "delta": -12,
            }
        ],
        occurred_at=now,
        specialization=SectSpecialization.SHADOW,
    )

    assert steps
    assert any("shadow" in step.summary.lower() for step in steps)
