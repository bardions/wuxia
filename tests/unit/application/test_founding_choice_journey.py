"""A founding choice leaves a linked event, memories, and prose a player can read later."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest

from wuxia.application.backend_services import SectActionService
from wuxia.application.chronicle_pipeline import ChronicleBudget, ChroniclePipeline
from wuxia.core.exceptions import DomainError
from wuxia.domain.agents.memory_hooks import (
    MemoryCategory,
    build_founding_response_memory_hooks,
)
from wuxia.domain.agents.memory_rules import LOW_IMPORTANCE_FLOOR
from wuxia.domain.agents.models import MemoryType
from wuxia.domain.events.models import Event, EventParticipantRole, EventType
from wuxia.domain.momentum.models import MomentumAction
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.ai.storyteller import _compact_context

NOW = datetime(2026, 9, 2, 9, tzinfo=UTC)


# --- facts carried to the chronicle -----------------------------------------------------------

FOUNDING = {
    "system": "founding_era",
    "chapter": 1,
    "action": "train_disciple",
    "target_agent_id": "6f9b3f16-0f2c-4d77-8a3b-2a6a8f7d1c11",
    "target_agent_name": "Lin Mei",
    "response_kind": "stay_with_them",
    "consequence": "You stayed beside Lin Mei after the exchange. They explained the detail.",
    "what_changed": "Lin Mei was heard privately before the circle decided.",
    "who_changed": "Lin Mei",
    "why_it_matters": "The disciple's concern was heard.",
    "actor_reaction": "Lin Mei explains why they hoped to speak.",
    "resolution_mode": "immediate",
}


def test_the_person_the_response_and_the_outcome_survive_the_length_cap() -> None:
    compact = _compact_context(FOUNDING)
    assert len(compact) <= 180
    expected = "target_agent_name=Lin Mei; response_kind=stay_with_them; what_changed="
    assert compact.startswith(expected)
    assert "Lin Mei was heard privately" in compact


def test_noise_and_identifiers_are_dropped_once_priority_facts_exist() -> None:
    compact = _compact_context({**FOUNDING, "consequence": "x"}, max_length=2000)
    for noise in ("target_agent_id", "resolution_mode=", "system=", "chapter="):
        assert noise not in compact


def test_contexts_without_priority_facts_keep_their_old_shape() -> None:
    assert _compact_context({"b": 2, "a": 1, "x_id": "keep"}) == "a=1; b=2; x_id=keep"
    assert _compact_context({}) == "no additional context"
    assert _compact_context({"summary": "s", "z": 1}) == "summary=s; z=1"


# --- fallback prose uses the consequence ------------------------------------------------------


def _founding_event() -> Event:
    event = Event(
        id=uuid.UUID(int=700),
        sect_id=uuid.UUID(int=9),
        event_type=EventType.TRAINING,
        severity=0.25,
        context=dict(FOUNDING),
        occurred_at=NOW,
    )
    event.add_participant(uuid.UUID(int=1), EventParticipantRole.TARGET)
    return event


@pytest.mark.asyncio
async def test_the_deterministic_chronicle_tells_what_the_choice_changed() -> None:
    result = await ChroniclePipeline(budget=ChronicleBudget()).generate(
        events=[_founding_event()],
        memories=[],
        relationships=[],
        agent_names={uuid.UUID(int=1): "Lin Mei"},
        allow_llm=False,
    )
    assert "Lin Mei was heard privately before the circle decided." in result.daily_chronicle
    assert "weight of circumstance" not in result.daily_chronicle


@pytest.mark.asyncio
async def test_other_events_use_their_stored_headline() -> None:
    plain = _founding_event()
    plain.context = {"headline": "conflict"}
    result = await ChroniclePipeline(budget=ChronicleBudget()).generate(
        events=[plain],
        memories=[],
        relationships=[],
        agent_names={uuid.UUID(int=1): "Lin Mei"},
        allow_llm=False,
    )
    assert result.daily_chronicle == "conflict"


# --- memories ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "response_kind, category, memory_type",
    [
        ("stay_with_them", MemoryCategory.FRIENDSHIP, MemoryType.FRIENDSHIP),
        ("ask_what_they_saw", MemoryCategory.FRIENDSHIP, MemoryType.FRIENDSHIP),
        ("invite_them_to_speak", MemoryCategory.PROMOTION, MemoryType.PROMOTION),
        ("something_else", MemoryCategory.FRIENDSHIP, MemoryType.FRIENDSHIP),
    ],
)
def test_each_response_leaves_a_memory_for_the_person_and_the_elder(
    response_kind: str, category: MemoryCategory, memory_type: MemoryType
) -> None:
    person, elder, event_id = uuid.UUID(int=1), uuid.UUID(int=2), uuid.UUID(int=3)
    hooks = build_founding_response_memory_hooks(
        event_id=event_id,
        response_kind=response_kind,
        target_agent_id=person,
        elder_agent_id=elder,
        target_summary="Lin Mei was heard privately.",
        elder_summary="Elder Ren waits while Lin Mei speaks.",
        occurred_at=NOW,
    )
    assert [h.agent_id for h in hooks] == [person, elder]
    assert [h.summary for h in hooks] == [
        "Lin Mei was heard privately.",
        "Elder Ren waits while Lin Mei speaks.",
    ]
    assert all(h.source_event_id == event_id and h.category is category for h in hooks)
    assert all(h.memory_type is memory_type for h in hooks)
    assert all(h.importance > LOW_IMPORTANCE_FLOOR and h.emotional_weight > 0 for h in hooks)


def test_blank_summaries_and_a_missing_or_identical_elder_are_skipped() -> None:
    person = uuid.UUID(int=1)
    args = dict(
        event_id=uuid.UUID(int=3),
        response_kind="stay_with_them",
        target_agent_id=person,
        target_summary="Lin Mei was heard.",
        elder_summary="Elder waits.",
        occurred_at=NOW,
    )
    assert len(build_founding_response_memory_hooks(elder_agent_id=None, **args)) == 1
    assert len(build_founding_response_memory_hooks(elder_agent_id=person, **args)) == 1
    blank = {**args, "elder_summary": "   "}
    assert len(build_founding_response_memory_hooks(elder_agent_id=uuid.UUID(int=2), **blank)) == 1
    empty = {**args, "target_summary": ""}
    hooks = build_founding_response_memory_hooks(elder_agent_id=uuid.UUID(int=2), **empty)
    assert [h.summary for h in hooks] == ["Elder waits."]


# --- the choice itself: event linking and memory writes ---------------------------------------


def _service(
    *,
    with_memory: bool = True,
    elder_is_target: bool = False,
    founding_responses_completed: int = 0,
):
    sect_id, player_id = uuid.uuid4(), uuid.uuid4()
    target_id, elder_id = uuid.uuid4(), uuid.uuid4()
    sect_row = SimpleNamespace(
        id=sect_id,
        player_id=player_id,
        name="Jade Sect",
        tier=SectTier.MORTAL,
        qi_current=200.0,
        qi_lifetime_total=500.0,
        qi_last_updated=None,
        created_at=None,
        momentum_current=80.0,
        momentum_cap=100.0,
        momentum_last_updated=None,
    )
    target = SimpleNamespace(id=target_id, name="Mei")
    elder = target if elder_is_target else SimpleNamespace(id=elder_id, name="Elder Ren")
    founding = SimpleNamespace(id=uuid.uuid4(), context={"system": "founding_era"})
    memory_calls: list = []
    relationship_event_id = uuid.uuid4()

    class _Repo:
        async def get(self, _id, for_update=False):
            return sect_row

        async def flush(self):
            return None

    class _Agents:
        async def research_wisdom_snapshot(self, *, agent_id, sect_id):
            return target if agent_id == target_id else None, None

        async def get_in_sect(self, *, agent_id, sect_id):
            return target if agent_id == target_id else None

        async def get_first_elder_in_sect(self, *, sect_id):
            return elder

    class _Events:
        async def founding_simulation_date(self, *, sect_id):
            return date(2026, 1, 1)

        async def completed_founding_response_count(self, *, player_id, sect_id):
            return founding_responses_completed

        async def list(self, **_):
            return []

        async def create_training_event(self, *, context, **_):
            founding.context = context
            return founding

        async def create_founding_scene(self, **_):
            return SimpleNamespace(id=uuid.uuid4())

    class _Relationships:
        async def apply_interaction(self, **_):
            return SimpleNamespace(event_id=relationship_event_id)

    class _Memory:
        async def upsert_hooks(self, hooks):
            memory_calls.append(hooks)

    service = SectActionService(
        sect_repository=_Repo(),
        agent_repository=_Agents(),
        event_repository=_Events(),
        relationship_service=_Relationships(),
        memory_service=_Memory() if with_memory else None,
    )
    return service, SimpleNamespace(
        sect_id=sect_id,
        player_id=player_id,
        target_id=target_id,
        elder_id=elder_id,
        founding=founding,
        memories=memory_calls,
        relationship_event_id=relationship_event_id,
        sect_row=sect_row,
    )


def _choose(service, ctx, kind: str = "stay_with_them"):
    return asyncio.run(
        service.execute_action(
            player_id=ctx.player_id,
            sect_id=ctx.sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            target_agent_id=ctx.target_id,
            response_kind=kind,
        )
    )


def test_the_founding_event_links_to_its_relationship_event() -> None:
    service, ctx = _service()
    result = _choose(service, ctx)
    context = ctx.founding.context
    assert context["relationship_event_id"] == str(ctx.relationship_event_id)
    assert context["relationship_consequence"] == result["relationship_consequence"]
    assert "Mei" in context["relationship_consequence"]


def test_founding_action_uses_durable_count_when_recent_page_omits_old_responses() -> None:
    service, ctx = _service(founding_responses_completed=5)

    _choose(service, ctx)

    assert ctx.founding.context["chapter"] == 6
    assert "six founding responses" in ctx.founding.context["why_it_matters"]


def test_founding_response_requires_canonical_date_before_spending(monkeypatch) -> None:
    service, ctx = _service()

    async def missing_date(*, sect_id):
        return None

    monkeypatch.setattr(service._event_repository, "founding_simulation_date", missing_date)
    with pytest.raises(DomainError, match="canonical simulation-date provenance"):
        _choose(service, ctx)
    assert ctx.founding.context == {"system": "founding_era"}
    assert ctx.sect_row.momentum_current == 80.0


def test_the_choice_writes_memories_tied_to_the_founding_event() -> None:
    service, ctx = _service()
    result = _choose(service, ctx, "invite_them_to_speak")
    (hooks,) = ctx.memories
    assert {h.agent_id for h in hooks} == {ctx.target_id, ctx.elder_id}
    assert all(h.source_event_id == ctx.founding.id == result["event_id"] for h in hooks)
    target_memory = next(h for h in hooks if h.agent_id == ctx.target_id)
    assert target_memory.summary == result["what_changed"]
    assert target_memory.category is MemoryCategory.PROMOTION
    assert all(h.timestamp.tzinfo is None for h in hooks)


def test_when_the_chosen_person_is_the_elder_only_one_memory_is_written() -> None:
    service, ctx = _service(elder_is_target=True)
    _choose(service, ctx)
    assert [h.agent_id for h in ctx.memories[0]] == [ctx.target_id]


def test_the_choice_still_works_without_a_memory_service() -> None:
    service, ctx = _service(with_memory=False)
    result = _choose(service, ctx)
    assert result["status"] == "resolved" and ctx.memories == []


def test_research_actor_is_validated_and_returned_for_scheduled_action() -> None:
    service, ctx = _service()
    ctx.sect_row.created_at = NOW
    result = asyncio.run(
        service.execute_action(
            player_id=ctx.player_id,
            sect_id=ctx.sect_id,
            action=MomentumAction.RESEARCH,
            acting_agent_id=ctx.target_id,
            occurred_at=NOW,
        )
    )

    assert result["status"] == "committed"
    assert result["acting_agent_id"] == ctx.target_id
    assert result["target_agent_id"] is None


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("wisdom", [None, 0, 60, 100])
def test_research_scheduling_snapshots_preaward_wisdom_and_precision(monkeypatch, enabled, wisdom):
    from datetime import timedelta

    from wuxia.core.config import settings

    service, ctx = _service()
    ctx.sect_row.created_at = NOW - timedelta(days=8)
    submitted_at = NOW.replace(microsecond=123456)

    async def snapshot(**_):
        return SimpleNamespace(id=ctx.target_id), wisdom

    service._agent_repository.research_wisdom_snapshot = snapshot
    monkeypatch.setattr(settings, "wisdom_research_effect_enabled", enabled)
    result = asyncio.run(
        service.execute_action(
            player_id=ctx.player_id,
            sect_id=ctx.sect_id,
            action="research",
            acting_agent_id=ctx.target_id,
            occurred_at=submitted_at,
        )
    )
    audit = result["research_timing_effect"]
    assert audit["wisdom_snapshot"] == wisdom
    assert audit["wisdom_state"] == ("missing" if wisdom is None else "recorded")
    expected = (14400 * (2000 - (wisdom or 0)) + 1999) // 2000 if enabled else 14400
    assert result["expected_return_at"] == submitted_at + timedelta(seconds=expected)
    assert result["expected_return_at"].microsecond == 123456
    assert ctx.sect_row.momentum_current == result["momentum_before"] - result["cost"]


@pytest.mark.parametrize("wisdom", [True, -1, 101, 1.5])
def test_invalid_stored_research_wisdom_rejected_before_spend(monkeypatch, wisdom):
    service, ctx = _service()
    ctx.sect_row.created_at = NOW

    async def snapshot(**_):
        return SimpleNamespace(id=ctx.target_id), wisdom

    service._agent_repository.research_wisdom_snapshot = snapshot
    before = ctx.sect_row.momentum_current
    with pytest.raises(ValueError):
        asyncio.run(
            service.execute_action(
                player_id=ctx.player_id,
                sect_id=ctx.sect_id,
                action="research",
                acting_agent_id=ctx.target_id,
                occurred_at=NOW,
            )
        )
    assert ctx.sect_row.momentum_current == before


def test_research_actor_cannot_be_assigned_to_an_unrelated_action() -> None:
    service, ctx = _service()

    with pytest.raises(DomainError, match="only be assigned to a research action"):
        asyncio.run(
            service.execute_action(
                player_id=ctx.player_id,
                sect_id=ctx.sect_id,
                action=MomentumAction.TRAIN_DISCIPLE,
                acting_agent_id=ctx.target_id,
                occurred_at=NOW,
            )
        )


def test_research_actor_must_belong_to_the_sect() -> None:
    service, ctx = _service()

    with pytest.raises(DomainError, match="does not belong to this sect"):
        asyncio.run(
            service.execute_action(
                player_id=ctx.player_id,
                sect_id=ctx.sect_id,
                action=MomentumAction.RESEARCH,
                acting_agent_id=uuid.uuid4(),
                occurred_at=NOW,
            )
        )


def test_research_actor_assignment_is_part_of_idempotency_hash() -> None:
    common = {
        "sect_id": uuid.uuid4(),
        "action": MomentumAction.RESEARCH.value,
        "sect_size": 1,
        "efficiency_bonus": 0.0,
        "target_agent_id": None,
        "response_kind": None,
    }

    first = SectActionService._request_hash(acting_agent_id=uuid.UUID(int=1), **common)
    second = SectActionService._request_hash(acting_agent_id=uuid.UUID(int=2), **common)

    assert first != second
