import uuid
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest

from wuxia.application.chronicle_pipeline import (
    ChronicleBudget,
    ChroniclePipeline,
    MemorySignal,
    RelationshipSignal,
    SectEvolutionSignal,
)
from wuxia.domain.events.models import Event, EventParticipant, EventParticipantRole, EventType
from wuxia.domain.sect.models import SectEvolutionStage, SectMasteryKind, SectSpecialization
from wuxia.infrastructure.ai.storyteller import ChronicleResult, ChronicleStyle


def _event(*, event_type: EventType, severity: float, minutes: int) -> Event:
    event_id = uuid.uuid4()
    agent_id = uuid.uuid4()
    occurred_at = datetime(2026, 9, 2, 9, 0, tzinfo=UTC) + timedelta(minutes=minutes)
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


def _sect_evolution_discovery_event(*, summary: str, stage: str, minutes: int) -> Event:
    event = _event(event_type=EventType.DISCOVERY, severity=0.55, minutes=minutes)
    event.context = {
        "system": "sect_evolution",
        "summary": summary,
        "stage": stage,
        "discovery_type": "composite",
        "composite_identity": "Imperial Advisors",
        "dominant_masteries": ["scholar", "diplomacy"],
    }
    return event


def _sect_evolution_drift_event(
    *, summary: str, stage: str, prior_stage: str, minutes: int
) -> Event:
    event = _event(event_type=EventType.DISCOVERY, severity=0.45, minutes=minutes)
    event.context = {
        "system": "sect_evolution",
        "summary": summary,
        "stage": stage,
        "prior_stage": prior_stage,
        "is_drift": True,
        "discovery_type": "mastery_drift",
        "mastery": "sword",
        "dominant_masteries": ["diplomacy", "scholar"],
    }
    return event


def _memory(
    *, agent_id: uuid.UUID, event_id: uuid.UUID, importance: float, emotion: float
) -> MemorySignal:
    return MemorySignal(
        agent_id=agent_id,
        event_id=event_id,
        summary="Sword intent pierced morning fog.",
        importance=importance,
        emotional_weight=emotion,
        memory_type="triumph",
    )


def _relationship(
    *, target_agent_id: uuid.UUID, event_id: uuid.UUID, score: int
) -> RelationshipSignal:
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

    memories = [
        _memory(
            agent_id=first.participants[0].agent_id, event_id=first.id, importance=0.9, emotion=0.8
        )
    ]
    relationships = [
        _relationship(target_agent_id=first.participants[0].agent_id, event_id=first.id, score=80)
    ]
    names = {first.participants[0].agent_id: "Lin Mei", second.participants[0].agent_id: "Han Zhen"}

    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(
            max_events=2, max_daily_words=70, max_journal_entries=2, max_journal_words=25
        )
    )
    result = await pipeline.generate(
        events=[second, first],
        memories=memories,
        relationships=relationships,
        agent_names=names,
        allow_llm=False,
    )

    assert result.used_fallback is True
    assert result.generation_mode == "deterministic_disabled"
    assert len(result.selected_event_ids) == 2
    assert len(result.daily_chronicle.split()) <= 70
    assert len(result.journal_entries) <= 2
    for entry in result.journal_entries:
        assert len(entry.text.split()) <= 25


@pytest.mark.asyncio
async def test_pipeline_uses_deterministic_renderer_for_low_value_days(monkeypatch) -> None:
    event = _event(event_type=EventType.TRAINING, severity=0.4, minutes=0)
    pipeline = ChroniclePipeline(budget=ChronicleBudget(max_events=1))

    async def unexpected_llm_call(*args, **kwargs):
        raise AssertionError("low-value days must not call the LLM")

    monkeypatch.setattr(
        "wuxia.application.chronicle_pipeline.generate_daily_chronicle",
        unexpected_llm_call,
    )

    result = await pipeline.generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=True,
    )

    assert result.used_fallback is True
    assert result.generation_mode == "deterministic_low_value"
    assert result.prompt_tokens == 0
    assert result.completion_tokens == 0


@pytest.mark.asyncio
async def test_pipeline_calls_storyteller_once_for_high_value_day(monkeypatch) -> None:
    event = _event(event_type=EventType.BREAKTHROUGH, severity=0.8, minutes=0)
    calls = 0

    async def expected_llm_call(request):
        nonlocal calls
        calls += 1
        return ChronicleResult(
            narrative="The breakthrough changed the day's course.",
            prompt_tokens=100,
            completion_tokens=12,
            model_deployment="test",
            style=ChronicleStyle.CLASSICAL,
            locale="en-US",
            event_ids=[event.id],
        )

    monkeypatch.setattr(
        "wuxia.application.chronicle_pipeline.generate_daily_chronicle",
        expected_llm_call,
    )
    result = await ChroniclePipeline().generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=True,
    )

    assert calls == 1
    assert result.generation_mode == "llm"
    assert result.prompt_tokens == 100


@pytest.mark.asyncio
async def test_first_founding_scene_and_response_qualify_for_one_daily_chronicle_call(
    monkeypatch,
) -> None:
    opening_scene = _event(event_type=EventType.RITUAL, severity=0.2, minutes=0)
    opening_scene.context = {
        "system": "founding_era",
        "chapter": 1,
        "resolution_mode": "founding_scene",
        "scene": "The elder and disciple disagree before the circle.",
    }
    opening_scene.participants = [
        EventParticipant(
            event_id=opening_scene.id,
            agent_id=uuid.uuid4(),
            role=EventParticipantRole.WITNESS,
        )
        for _ in range(5)
    ]
    first_response = _event(event_type=EventType.TRAINING, severity=0.25, minutes=1)
    first_response.context = {
        "system": "founding_era",
        "chapter": 1,
        "resolution_mode": "immediate",
        "response_kind": "invite_them_to_speak",
        "what_changed": "The disciple answered before the circle.",
    }
    routine_training = _event(event_type=EventType.TRAINING, severity=0.2, minutes=2)
    calls = 0
    events = [opening_scene, first_response, routine_training]

    async def expected_llm_call(request):
        nonlocal calls
        calls += 1
        return ChronicleResult(
            narrative="The opening disagreement and the disciple's answer entered the chronicle.",
            prompt_tokens=110,
            completion_tokens=18,
            model_deployment="test",
            style=ChronicleStyle.CLASSICAL,
            locale="en-US",
            event_ids=[opening_scene.id, first_response.id],
        )

    monkeypatch.setattr(
        "wuxia.application.chronicle_pipeline.generate_daily_chronicle",
        expected_llm_call,
    )
    result = await ChroniclePipeline().generate(
        events=events,
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=True,
    )

    scores_by_id = {item.event.id: item.score for item in result.scoring_trace}
    assert scores_by_id[opening_scene.id] >= 55
    assert scores_by_id[first_response.id] >= 55
    assert scores_by_id[routine_training.id] < 55
    assert calls == 1
    assert result.generation_mode == "llm"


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
async def test_event_budget_preserves_type_and_cast_coverage_deterministically() -> None:
    first = _event(event_type=EventType.TRAINING, severity=0.9, minutes=0)
    repeated = _event(event_type=EventType.TRAINING, severity=0.88, minutes=1)
    distinct = _event(event_type=EventType.DISCOVERY, severity=0.85, minutes=2)
    repeated.participants = [
        EventParticipant(first.id, first.participants[0].agent_id, EventParticipantRole.INITIATOR)
    ]
    distinct.participants = [
        EventParticipant(distinct.id, uuid.UUID(int=700), EventParticipantRole.WITNESS)
    ]
    pipeline = ChroniclePipeline(budget=ChronicleBudget(max_events=2, max_fact_chars=9999))

    first_result = await pipeline.generate(
        events=[first, repeated, distinct],
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=False,
    )
    replay_result = await pipeline.generate(
        events=[distinct, repeated, first],
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=False,
    )

    assert first_result.selected_event_ids == replay_result.selected_event_ids
    assert first.id in first_result.selected_event_ids
    assert distinct.id in first_result.selected_event_ids
    assert repeated.id not in first_result.selected_event_ids


@pytest.mark.asyncio
async def test_event_linked_memory_and_relationship_change_raise_that_events_priority() -> None:
    remembered = _event(event_type=EventType.TRAINING, severity=0.5, minutes=0)
    routine = _event(event_type=EventType.TRAINING, severity=0.5, minutes=1)
    participant_id = remembered.participants[0].agent_id
    memory = MemorySignal(
        agent_id=participant_id,
        event_id=remembered.id,
        summary="This lesson changed how Lin listens.",
        importance=1.0,
        emotional_weight=0.9,
        memory_type="friendship",
        memory_id=uuid.UUID(int=805),
        created_at=datetime(2026, 10, 1, tzinfo=UTC),
    )
    relationship = RelationshipSignal(
        agent_id=participant_id,
        target_agent_id=uuid.UUID(int=806),
        score=32,
        relationship_type="friend",
        previous_type="neutral",
        last_event_id=remembered.id,
    )
    pipeline = ChroniclePipeline(budget=ChronicleBudget(max_events=1))

    result = await pipeline.generate(
        events=[routine, remembered],
        memories=[memory],
        relationships=[relationship],
        agent_names={},
        allow_llm=False,
    )

    assert result.selected_event_ids == (remembered.id,)
    reasons = result.scoring_trace[0].reasons
    assert "memory_bonus=9.70" in reasons
    assert "relationship_bonus=4.42" in reasons


@pytest.mark.asyncio
async def test_budget_skips_oversized_top_fact_and_keeps_later_compact_event() -> None:
    oversized = _event(event_type=EventType.CONFLICT, severity=1.0, minutes=0)
    oversized.context = {f"long_context_key_{index:02d}": "value" for index in range(40)}
    compact = _event(event_type=EventType.TRAINING, severity=0.4, minutes=1)
    pipeline = ChroniclePipeline(budget=ChronicleBudget(max_events=2, max_fact_chars=140))

    result = await pipeline.generate(
        events=[oversized, compact],
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=False,
    )

    assert compact.id in result.selected_event_ids
    assert oversized.id not in result.selected_event_ids


@pytest.mark.parametrize(
    ("budget_position", "expected_count"),
    [
        ("below", 1),
        ("at", 2),
        ("above", 2),
        ("reported", 2),
        ("default", 2),
    ],
)
@pytest.mark.asyncio
async def test_declared_research_focus_does_not_change_chronicle_budget_selection(
    budget_position: str, expected_count: int, monkeypatch
) -> None:
    first = _event(event_type=EventType.BREAKTHROUGH, severity=0.9, minutes=0)
    first.context["x" * 17] = "value"
    second = _event(event_type=EventType.TRAINING, severity=0.4, minutes=1)
    unfocused_events = [first, second]
    focused_events = deepcopy(unfocused_events)
    focused_events[0].context["research_focus"] = "archive_records"
    sizing_pipeline = ChroniclePipeline()
    combined_fact_chars = sum(
        len(sizing_pipeline._fact_line(event)) for event in unfocused_events
    )
    budget_chars = {
        "below": combined_fact_chars - 1,
        "at": combined_fact_chars,
        "above": combined_fact_chars + 1,
        "reported": 200,
        "default": ChronicleBudget().max_fact_chars,
    }[budget_position]
    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(max_events=2, max_fact_chars=budget_chars)
    )
    storyteller_calls = 0

    async def storyteller_result(_request):
        nonlocal storyteller_calls
        storyteller_calls += 1
        return ChronicleResult(
            narrative="The breakthrough was recorded.",
            prompt_tokens=12,
            completion_tokens=5,
            model_deployment="test",
            style=ChronicleStyle.CLASSICAL,
            locale="en-US",
            event_ids=[first.id],
        )

    monkeypatch.setattr(
        "wuxia.application.chronicle_pipeline.generate_daily_chronicle",
        storyteller_result,
    )

    unfocused = await pipeline.generate(
        events=unfocused_events,
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=True,
    )
    focused = await pipeline.generate(
        events=focused_events,
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=True,
    )

    assert focused.selected_event_ids == unfocused.selected_event_ids
    assert len(focused.selected_event_ids) == expected_count
    assert focused.selected_event_ids[0] == first.id
    assert focused.scoring_trace[0].score == unfocused.scoring_trace[0].score
    assert focused.generation_mode == unfocused.generation_mode == "llm"
    assert focused.daily_chronicle == unfocused.daily_chronicle
    assert storyteller_calls == 2


@pytest.mark.asyncio
async def test_memory_shortlist_is_bounded_event_linked_and_independent_of_input_order() -> None:
    event = _event(event_type=EventType.TRAINING, severity=0.6, minutes=0)
    first_agent, second_agent = event.participants[0].agent_id, uuid.UUID(int=701)
    event.participants.append(EventParticipant(event.id, second_agent, EventParticipantRole.TARGET))
    selected_memory = MemorySignal(
        agent_id=first_agent,
        event_id=event.id,
        summary="The shared lesson stayed with Lin.",
        importance=0.3,
        emotional_weight=0.2,
        memory_type="training",
        memory_id=uuid.UUID(int=810),
        created_at=datetime(2026, 10, 1, tzinfo=UTC),
    )
    linked_second = MemorySignal(
        agent_id=second_agent,
        event_id=event.id,
        summary="Mei remembered being heard.",
        importance=0.7,
        emotional_weight=0.8,
        memory_type="friendship",
        memory_id=uuid.UUID(int=811),
        created_at=datetime(2026, 10, 1, tzinfo=UTC),
    )
    unrelated_important = MemorySignal(
        agent_id=first_agent,
        event_id=uuid.UUID(int=999),
        summary="A much older and stronger memory.",
        importance=1.0,
        emotional_weight=1.0,
        memory_type="triumph",
        memory_id=uuid.UUID(int=812),
        created_at=datetime(2026, 10, 2, tzinfo=UTC),
    )
    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(
            max_events=1,
            max_memories=2,
            max_memories_per_agent=1,
            max_journal_entries=2,
        )
    )
    args = dict(
        events=[event],
        relationships=[],
        agent_names={first_agent: "Lin", second_agent: "Mei"},
        allow_llm=False,
    )

    result = await pipeline.generate(
        memories=[selected_memory, linked_second, unrelated_important], **args
    )
    replay = await pipeline.generate(
        memories=[unrelated_important, linked_second, selected_memory], **args
    )

    assert (
        result.selected_memory_ids
        == replay.selected_memory_ids
        == (uuid.UUID(int=811), uuid.UUID(int=810))
    )
    assert all(
        "A much older and stronger memory" not in entry.text for entry in result.journal_entries
    )
    assert {entry.agent_id for entry in result.journal_entries} == {first_agent, second_agent}


@pytest.mark.asyncio
async def test_memory_without_source_event_is_not_selected_as_chronicle_evidence() -> None:
    event = _event(event_type=EventType.TRAINING, severity=0.6, minutes=0)
    participant_id = event.participants[0].agent_id
    orphaned_memory = MemorySignal(
        agent_id=participant_id,
        event_id=None,
        summary="A source-less memory must not be attributed to this event.",
        importance=1.0,
        emotional_weight=1.0,
        memory_type="friendship",
        memory_id=uuid.UUID(int=813),
        created_at=datetime(2026, 10, 2, tzinfo=UTC),
    )
    result = await ChroniclePipeline(budget=ChronicleBudget(max_events=1)).generate(
        events=[event],
        memories=[orphaned_memory],
        relationships=[],
        agent_names={},
        allow_llm=False,
    )

    assert result.selected_memory_ids == ()
    assert all("source-less memory" not in entry.text for entry in result.journal_entries)


@pytest.mark.asyncio
async def test_journal_omits_bond_state_from_an_unselected_historical_event() -> None:
    event = _event(event_type=EventType.TRAINING, severity=0.6, minutes=0)
    agent_id = event.participants[0].agent_id
    unrelated = RelationshipSignal(
        agent_id=agent_id,
        target_agent_id=uuid.UUID(int=702),
        score=88,
        relationship_type="trusted_companion",
        previous_type="friend",
        last_event_id=uuid.UUID(int=998),
    )
    result = await ChroniclePipeline(
        budget=ChronicleBudget(max_events=1, max_journal_entries=1)
    ).generate(
        events=[event],
        memories=[],
        relationships=[unrelated],
        agent_names={agent_id: "Lin Mei", unrelated.target_agent_id: "Han Zhen"},
        allow_llm=False,
    )

    assert result.journal_entries
    assert "Han Zhen" not in result.journal_entries[0].text
    assert "bond" not in result.journal_entries[0].text


@pytest.mark.asyncio
async def test_sparse_day_does_not_receive_invented_turning_point_or_tomorrow_pressure() -> None:
    event = _event(event_type=EventType.TRAINING, severity=0.35, minutes=0)
    event.participants = []
    result = await ChroniclePipeline(budget=ChronicleBudget(max_events=1)).generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={},
        allow_llm=False,
    )

    assert result.what_changed == "A training event was recorded."
    assert result.who_changed == "No participant is recorded"
    assert result.why_it_matters == "No consequence explanation is recorded."
    assert result.what_happens_next == "No next step is recorded."
    assert result.future_pressure == ""
    assert result.unresolved_question == "No unresolved question is recorded."
    assert "tomorrow" not in result.daily_chronicle.lower()


@pytest.mark.asyncio
async def test_duplicate_chronicle_paragraphs_are_removed_after_grounding(monkeypatch) -> None:
    event = _event(event_type=EventType.CONFLICT, severity=0.9, minutes=0)
    agent_id = event.participants[0].agent_id
    target_id = uuid.UUID(int=900)
    event.add_participant(target_id, EventParticipantRole.TARGET)
    repeated = "Lin Mei and Han Zhen argued over the recorded training order."
    event.context = {"summary": repeated}

    async def duplicate_story(request):
        return ChronicleResult(
            narrative=f"{repeated}\n\n{repeated}",
            prompt_tokens=1,
            completion_tokens=1,
            model_deployment="test",
            style=ChronicleStyle.CLASSICAL,
            locale="en-US",
            event_ids=[event.id],
        )

    monkeypatch.setattr(
        "wuxia.application.chronicle_pipeline.generate_daily_chronicle", duplicate_story
    )
    result = await ChroniclePipeline(budget=ChronicleBudget(llm_min_priority_score=0)).generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={agent_id: "Lin Mei", target_id: "Han Zhen"},
        allow_llm=True,
    )

    assert result.daily_chronicle.count(repeated) == 1


@pytest.mark.asyncio
async def test_fallback_uses_a_factual_event_record_without_invented_culture_scenery() -> None:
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

    assert result.daily_chronicle == "Lady Elowen: training recorded (severity 0.40)."
    assert "bannered tower" not in result.daily_chronicle.lower()
    assert "court" not in result.daily_chronicle.lower()
    assert "mountain temple" not in result.daily_chronicle.lower()


@pytest.mark.asyncio
async def test_fallback_prefers_event_summary_and_excludes_inferred_future_pressure() -> None:
    event = _event(event_type=EventType.CONFLICT, severity=0.6, minutes=0)
    event.context = {"summary": "Lin Mei and Han Zhen argued over the record."}
    result = await ChroniclePipeline(budget=ChronicleBudget(max_events=1)).generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={event.participants[0].agent_id: "Lin Mei"},
        allow_llm=False,
    )

    assert result.daily_chronicle == "Lin Mei and Han Zhen argued over the record."
    assert "Dawn" not in result.daily_chronicle
    assert "tomorrow" not in result.daily_chronicle.lower()


@pytest.mark.asyncio
async def test_fallback_keeps_future_pressure_only_when_the_event_records_it() -> None:
    event = _event(event_type=EventType.BREAKTHROUGH, severity=0.8, minutes=0)
    event.context = {
        "what_changed": "Lin Mei crossed the threshold.",
        "future_hook": "Elder Ren will ask for a demonstration tomorrow.",
    }
    result = await ChroniclePipeline(budget=ChronicleBudget(max_events=1)).generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={event.participants[0].agent_id: "Lin Mei"},
        allow_llm=False,
    )

    assert "Lin Mei crossed the threshold." in result.daily_chronicle
    assert (
        "Unresolved pressure: Elder Ren will ask for a demonstration tomorrow."
        in result.daily_chronicle
    )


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


@pytest.mark.asyncio
async def test_pipeline_frames_strong_composite_identity_as_emerging() -> None:
    event = _event(event_type=EventType.DIPLOMACY, severity=0.5, minutes=0)
    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(
            max_events=1, max_daily_words=120, max_journal_entries=1, max_journal_words=40
        )
    )

    result = await pipeline.generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={event.participants[0].agent_id: "Lin Mei"},
        allow_llm=False,
        sect_evolution=SectEvolutionSignal(
            dominant_masteries=(SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY),
            composite_identity="Imperial Advisors",
            stage=SectEvolutionStage.STRONG,
        ),
    )

    assert "composite identity forming" in result.daily_chronicle.lower()
    assert result.journal_entries
    assert "reinforcing one another" in result.journal_entries[0].text.lower()


@pytest.mark.asyncio
async def test_pipeline_names_discovered_composite_identity_in_chronicle() -> None:
    event = _event(event_type=EventType.DISCOVERY, severity=0.7, minutes=0)
    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(
            max_events=1, max_daily_words=120, max_journal_entries=1, max_journal_words=50
        )
    )

    result = await pipeline.generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={event.participants[0].agent_id: "Han Zhen"},
        allow_llm=False,
        sect_evolution=SectEvolutionSignal(
            dominant_masteries=(SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY),
            composite_identity="Imperial Advisors",
            stage=SectEvolutionStage.DISCOVERED,
        ),
    )

    assert "imperial advisors" in result.daily_chronicle.lower()
    assert "openly name the sect" in result.daily_chronicle.lower()
    assert result.journal_entries
    assert "whispers now call the sect imperial advisors" in result.journal_entries[0].text.lower()


@pytest.mark.asyncio
async def test_pipeline_narrates_feud_resolution_and_agent_journal() -> None:
    feud_event = _event(event_type=EventType.CONFLICT, severity=0.85, minutes=0)
    feud_event.context = {
        "system": "rival_sect_feud",
        "outcome": "public_win",
        "rival_sect_name": "Iron Lotus Sect",
        "prestige_gain": 24.5,
        "recruit_tier": "renowned",
        "summary": (
            'The feud with Iron Lotus Sect concluded with a public win, c'
            "ementing the sect's martial authority."
        ),
    }

    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(
            max_events=2, max_daily_words=120, max_journal_entries=1, max_journal_words=40
        )
    )
    agent_id = feud_event.participants[0].agent_id

    result = await pipeline.generate(
        events=[feud_event],
        memories=[],
        relationships=[],
        agent_names={agent_id: "Elder Yun"},
        allow_llm=False,
    )

    assert "iron lotus sect" in result.daily_chronicle.lower()
    assert "public win" in result.daily_chronicle.lower()
    assert result.journal_entries
    assert (
        "celebrated the sect's decisive victory over iron lotus sect"
        in result.journal_entries[0].text.lower()
    )


@pytest.mark.asyncio
async def test_pipeline_narrates_regional_influence_dominance() -> None:
    from wuxia.domain.diplomacy.treaties import RegionalInfluenceMap

    sect_id = uuid.uuid4()
    event = _event(event_type=EventType.TRAINING, severity=0.3, minutes=0)
    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(
            max_events=2, max_daily_words=120, max_journal_entries=1, max_journal_words=40
        )
    )

    landmark = RegionalInfluenceMap(
        landmark_id=uuid.uuid4(),
        landmark_name="Jade Dragon Summit",
        sect_influence_shares={sect_id: 68.0},
        dominant_sect_id=sect_id,
        status="dominant",
        calculated_at=datetime.now(UTC),
    )

    result = await pipeline.generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={event.participants[0].agent_id: "Disciple Ming"},
        allow_llm=False,
        sect_id=sect_id,
        regional_influence=[landmark],
    )

    assert "jade dragon summit" in result.daily_chronicle.lower()
    assert "undisputed sway" in result.daily_chronicle.lower()
    assert result.journal_entries
    assert "jade dragon summit" in result.journal_entries[0].text.lower()


@pytest.mark.asyncio
async def test_pipeline_prioritizes_canonical_sect_evolution_discovery_events() -> None:
    generic_conflict = _event(event_type=EventType.CONFLICT, severity=0.6, minutes=1)
    discovery = _sect_evolution_discovery_event(
        summary="Sect identity recognized as Imperial Advisors.",
        stage="discovered",
        minutes=0,
    )

    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(
            max_events=2, max_daily_words=140, max_journal_entries=1, max_journal_words=50
        )
    )
    result = await pipeline.generate(
        events=[generic_conflict, discovery],
        memories=[],
        relationships=[],
        agent_names={
            discovery.participants[0].agent_id: "Lin Mei",
            generic_conflict.participants[0].agent_id: "Han Zhen",
        },
        allow_llm=False,
        sect_evolution=SectEvolutionSignal(
            dominant_masteries=(SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY),
            composite_identity="Imperial Advisors",
            stage=SectEvolutionStage.DISCOVERED,
        ),
    )

    assert result.selected_event_ids[0] == discovery.id
    assert any(
        "sect_evolution_discovery_bonus=18.00" in reason
        for reason in result.scoring_trace[0].reasons
    )
    assert "sect identity recognized as imperial advisors" in result.daily_chronicle.lower()
    assert result.journal_entries
    assert "publicly named imperial advisors" in result.journal_entries[0].text.lower()


@pytest.mark.asyncio
async def test_pipeline_distinguishes_drift_events_in_journal_text() -> None:
    drift = _sect_evolution_drift_event(
        summary="Sect mastery in sword recedes from public recognition.",
        stage="strong",
        prior_stage="discovered",
        minutes=0,
    )
    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(
            max_events=1, max_daily_words=120, max_journal_entries=1, max_journal_words=60
        )
    )

    result = await pipeline.generate(
        events=[drift],
        memories=[],
        relationships=[],
        agent_names={drift.participants[0].agent_id: "Lin Mei"},
        allow_llm=False,
        sect_evolution=SectEvolutionSignal(
            dominant_masteries=(SectMasteryKind.DIPLOMACY, SectMasteryKind.SCHOLAR),
            composite_identity=None,
            stage=SectEvolutionStage.STRONG,
        ),
    )

    assert "recedes from public recognition" in result.daily_chronicle.lower()
    assert result.journal_entries
    assert "tradition receding from public notice" in result.journal_entries[0].text.lower()


@pytest.mark.asyncio
async def test_pipeline_surfaces_mastery_path_discovery_moments() -> None:
    path_event = _sect_evolution_discovery_event(
        summary="Sect sword mastery deepens into tradition.",
        stage="strong",
        minutes=0,
    )
    path_event.context["discovery_type"] = "mastery_path"
    path_event.context["mastery"] = "sword"
    path_event.context["mastery_tier"] = "tradition"
    path_event.context["prior_mastery_tier"] = "school"
    path_event.context["composite_identity"] = None
    path_event.context["dominant_masteries"] = ["sword"]

    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(
            max_events=1, max_daily_words=120, max_journal_entries=1, max_journal_words=50
        )
    )
    result = await pipeline.generate(
        events=[path_event],
        memories=[],
        relationships=[],
        agent_names={path_event.participants[0].agent_id: "Han Zhen"},
        allow_llm=False,
        sect_evolution=SectEvolutionSignal(
            dominant_masteries=(SectMasteryKind.SWORD,),
            composite_identity=None,
            stage=SectEvolutionStage.STRONG,
        ),
    )

    assert "deepens into tradition" in result.daily_chronicle.lower()
    assert result.journal_entries
    assert "deepens into tradition" in result.journal_entries[0].text.lower()


@pytest.mark.asyncio
async def test_pipeline_falls_back_when_llm_response_is_malformed(monkeypatch) -> None:
    event = _event(event_type=EventType.BREAKTHROUGH, severity=0.8, minutes=0)
    pipeline = ChroniclePipeline(
        budget=ChronicleBudget(
            max_events=1, max_daily_words=120, max_journal_entries=1, max_journal_words=40
        )
    )

    async def boom(*args, **kwargs):
        raise IndexError("Azure response had no completion choices")

    monkeypatch.setattr("wuxia.application.chronicle_pipeline.generate_daily_chronicle", boom)

    result = await pipeline.generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={event.participants[0].agent_id: "Lin Mei"},
        allow_llm=True,
    )

    assert result.used_fallback is True
    assert result.daily_chronicle
    assert result.daily_chronicle == "Lin Mei: breakthrough recorded (severity 0.80)."


@pytest.mark.asyncio
async def test_pipeline_derives_daily_anticipation_hooks_and_future_pressure() -> None:
    event = _event(event_type=EventType.BREAKTHROUGH, severity=0.85, minutes=0)
    event.context = {
        "what_changed": "Lin Mei shattered the third meridian block.",
        "why_it_matters": "Her spear art now resonates with true spiritual force.",
        "future_hook": (
            'The Crimson Valley disciples will demand a formal demonstrat'
            'ion at sunrise.'
        ),
        "next_question": "Will Lin Mei reveal her breakthrough to Elder Ren before dawn?",
    }
    pipeline = ChroniclePipeline(budget=ChronicleBudget(max_events=1, max_daily_words=150))

    result = await pipeline.generate(
        events=[event],
        memories=[],
        relationships=[],
        agent_names={event.participants[0].agent_id: "Lin Mei"},
        allow_llm=False,
    )

    assert result.what_changed == "Lin Mei shattered the third meridian block."
    assert "Lin Mei" in (result.who_changed or "")
    assert result.why_it_matters == "Her spear art now resonates with true spiritual force."
    assert (
        result.future_pressure
        == "The Crimson Valley disciples will demand a formal demonstration at sunrise."
    )
    assert (
        result.unresolved_question
        == "Will Lin Mei reveal her breakthrough to Elder Ren before dawn?"
    )
    assert "Crimson Valley" in result.daily_chronicle
