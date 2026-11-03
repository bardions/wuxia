"""The pipeline keeps an LLM chronicle only when it is grounded; else it renders from facts."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest

from wuxia.application import chronicle_pipeline
from wuxia.application.chronicle_pipeline import (
    ChronicleBudget,
    ChroniclePipeline,
    MemorySignal,
    RelationshipSignal,
)
from wuxia.application.voice_service import build_voice_directive
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.events.models import Event, EventParticipantRole, EventType
from wuxia.infrastructure.ai.storyteller import ChronicleResult, ChronicleStyle

LIN, HAN, ARI = uuid.UUID(int=1), uuid.UUID(int=2), uuid.UUID(int=3)
NAMES = {LIN: "Lin Mei", HAN: "Han Zhen", ARI: "Ari Vale"}


def _duel() -> Event:
    event = Event(
        id=uuid.UUID(int=500),
        sect_id=uuid.UUID(int=9),
        event_type=EventType.CONFLICT,
        severity=0.9,
        context={"headline": "conflict"},
        occurred_at=datetime(2026, 9, 2, 9, tzinfo=UTC),
    )
    event.add_participant(LIN, EventParticipantRole.INITIATOR)
    event.add_participant(HAN, EventParticipantRole.TARGET)
    return event


RELATIONSHIPS = [RelationshipSignal(LIN, HAN, -30, "rival", "neutral", None)]


def _llm_says(monkeypatch: pytest.MonkeyPatch, narrative: str, calls: list | None = None) -> None:
    async def fake(request):
        if calls is not None:
            calls.append(request)
        return ChronicleResult(
            narrative=narrative,
            prompt_tokens=321,
            completion_tokens=123,
            model_deployment="test-deployment",
            style=ChronicleStyle.CLASSICAL,
            locale=request.locale,
            event_ids=[e.id for e in request.events],
        )

    monkeypatch.setattr(chronicle_pipeline, "generate_daily_chronicle", fake)


async def _generate(**overrides):
    pipeline = ChroniclePipeline(budget=ChronicleBudget(llm_min_priority_score=0.0))
    args = {
        "events": [_duel()],
        "memories": [],
        "relationships": RELATIONSHIPS,
        "agent_names": NAMES,
        **overrides,
    }
    return await pipeline.generate(**args)


async def _deterministic(**overrides):
    return await _generate(allow_llm=False, **overrides)


@pytest.mark.asyncio
async def test_a_grounded_chronicle_is_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    _llm_says(monkeypatch, "Lin Mei and Han Zhen fought at the gate. They were rivals.")
    result = await _generate()
    assert result.generation_mode == "llm" and result.used_fallback is False
    assert result.daily_chronicle.startswith("Lin Mei and Han Zhen fought")
    assert (result.prompt_tokens, result.completion_tokens) == (321, 123)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "narrative",
    [
        "Lin Mei and Zhao Wen fought at the gate.",
        "Lin Mei betrayed Han Zhen at the gate.",
        "Lin Mei and Han Zhen were close friends.",
        "Lin Mei and Han Zhen fought. Ari Vale died in the fight.",
        "Lin Mei fought 40 men.",
        "Lin Han fought.",
    ],
)
async def test_an_ungrounded_chronicle_falls_back_to_the_deterministic_renderer(
    monkeypatch: pytest.MonkeyPatch, narrative: str
) -> None:
    _llm_says(monkeypatch, narrative)
    result = await _generate()
    expected = await _deterministic()
    assert result.used_fallback is True
    assert (
        result.generation_mode == "deterministic_ungrounded" and len(result.generation_mode) <= 32
    )
    assert result.daily_chronicle == expected.daily_chronicle
    assert narrative not in result.daily_chronicle


@pytest.mark.asyncio
async def test_tokens_spent_on_a_rejected_chronicle_are_still_recorded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _llm_says(monkeypatch, "Zhao Wen fought.")
    result = await _generate()
    assert result.generation_mode == "deterministic_ungrounded"
    assert (result.prompt_tokens, result.completion_tokens) == (321, 123)
    assert result.model_deployment == "test-deployment"


@pytest.mark.asyncio
async def test_other_sect_agents_are_real_names_but_must_still_fit_the_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _llm_says(monkeypatch, "Ari Vale kept the gate. Lin Mei fought Han Zhen.")
    assert (await _generate()).generation_mode == "llm"
    _llm_says(monkeypatch, "Ari Vale fought Han Zhen.")
    assert (await _generate()).generation_mode == "deterministic_ungrounded"


@pytest.mark.asyncio
async def test_voice_words_are_allowed_and_voice_flavor_is_not_a_claim(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    voice = build_voice_directive(builtin_registry().latest("wuxia"))
    _llm_says(monkeypatch, "The Annal records that Lin Mei fought Han Zhen beside the lantern.")
    assert (await _generate(voice=voice)).generation_mode == "llm"
    assert (await _generate()).generation_mode == "deterministic_ungrounded"  # Annal unknown


@pytest.mark.asyncio
async def test_a_language_that_cannot_be_verified_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _llm_says(monkeypatch, "Lin Mei und Han Zhen kämpften.")
    result = await _generate(locale="de-DE")
    assert result.generation_mode == "deterministic_ungrounded" and result.used_fallback


@pytest.mark.asyncio
async def test_deterministic_paths_are_not_validated(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list = []
    _llm_says(monkeypatch, "Zhao Wen fought.", calls)
    disabled = await _deterministic()
    assert disabled.generation_mode == "deterministic_disabled" and calls == []


@pytest.mark.asyncio
async def test_the_rejection_is_logged_by_kind_without_the_text(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _llm_says(monkeypatch, "Zhao Wen betrayed Lin Mei.")
    with caplog.at_level("WARNING"):
        await _generate()
    message = next(r.getMessage() for r in caplog.records if "ungrounded" in r.getMessage())
    assert "unknown_entity" in message and "unknown_event" in message
    assert "Zhao" not in message


@pytest.mark.asyncio
async def test_selected_memory_is_prompted_as_an_attributed_recollection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    event = _duel()
    memory = MemorySignal(
        agent_id=LIN,
        event_id=event.id,
        summary="Lin Mei felt heard before the circle decided.",
        importance=0.9,
        emotional_weight=0.7,
        memory_type="friendship",
        memory_id=uuid.UUID(int=980),
        created_at=datetime(2026, 9, 2, tzinfo=UTC),
    )
    calls: list = []
    exact = "Lin Mei remembers: Lin Mei felt heard before the circle decided."
    _llm_says(monkeypatch, exact, calls)
    pipeline = ChroniclePipeline(budget=ChronicleBudget(llm_min_priority_score=0))

    result = await pipeline.generate(
        events=[event],
        memories=[memory],
        relationships=[],
        agent_names=NAMES,
    )

    assert result.generation_mode == "llm"
    assert result.daily_chronicle == exact
    assert result.selected_memory_ids == (memory.memory_id,)
    assert len(calls) == 1
    prompt_request = calls[0]
    assert prompt_request.memory_facts[0].memory_id == memory.memory_id
    assert prompt_request.memory_facts[0].source_event_id == event.id


@pytest.mark.asyncio
async def test_source_less_memory_is_not_sent_as_a_chronicle_recollection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    event = _duel()
    memory = MemorySignal(
        agent_id=LIN,
        event_id=None,
        summary="A private thought with no source event.",
        importance=1.0,
        emotional_weight=1.0,
        memory_type="friendship",
        memory_id=uuid.UUID(int=982),
        created_at=datetime(2026, 9, 2, tzinfo=UTC),
    )
    calls: list = []
    _llm_says(monkeypatch, "Lin Mei and Han Zhen fought at the gate.", calls)
    result = await ChroniclePipeline(budget=ChronicleBudget(llm_min_priority_score=0)).generate(
        events=[event],
        memories=[memory],
        relationships=[],
        agent_names=NAMES,
    )

    assert result.generation_mode == "llm"
    assert calls[0].memory_facts == []
    assert result.selected_memory_ids == ()


@pytest.mark.asyncio
async def test_memory_paraphrase_or_unattributed_claim_falls_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    event = _duel()
    memory = MemorySignal(
        agent_id=LIN,
        event_id=event.id,
        summary="Lin Mei felt heard before the circle decided.",
        importance=0.9,
        emotional_weight=0.7,
        memory_type="friendship",
        memory_id=uuid.UUID(int=981),
        created_at=datetime(2026, 9, 2, tzinfo=UTC),
    )
    _llm_says(monkeypatch, "Lin Mei remembers winning the duel.")
    result = await ChroniclePipeline(budget=ChronicleBudget(llm_min_priority_score=0)).generate(
        events=[event],
        memories=[memory],
        relationships=[],
        agent_names=NAMES,
    )

    assert result.generation_mode == "deterministic_ungrounded"
    assert "remembers winning" not in result.daily_chronicle
