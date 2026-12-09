"""Unit tests for the AI storyteller prompt and orchestration logic."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from wuxia.application.chronicle_service import ChronicleService
from wuxia.domain.chronicle import MemoryFactRecord
from wuxia.domain.events.models import Event, EventParticipantRole, EventType
from wuxia.infrastructure.ai.storyteller import (
    STATIC_SYSTEM_PROMPT,
    ChronicleRequest,
    ChronicleResult,
    ChronicleStyle,
    build_daily_chronicle_prompt,
)


def _event(
    *,
    severity: float,
    offset_minutes: int,
    event_type: EventType = EventType.TRAINING,
    context: dict | None = None,
) -> Event:
    occurred_at = datetime.now(UTC) + timedelta(minutes=offset_minutes)
    event = Event(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        event_type=event_type,
        severity=severity,
        context=context or {"summary": "quiet training session"},
        occurred_at=occurred_at,
    )
    event.add_participant(uuid.uuid4(), EventParticipantRole.INITIATOR)
    return event


def test_static_system_prompt_is_fully_static():
    assert "narrative renderer" in STATIC_SYSTEM_PROMPT
    assert "Never make gameplay decisions" in STATIC_SYSTEM_PROMPT
    # Verify no dynamic template placeholders are in the static system prompt
    assert "{" not in STATIC_SYSTEM_PROMPT
    assert "}" not in STATIC_SYSTEM_PROMPT


def test_build_daily_chronicle_prompt_sorts_and_trims_by_severity():
    low = _event(severity=0.2, offset_minutes=10)
    high = _event(severity=0.9, offset_minutes=20, event_type=EventType.CONFLICT)
    mid = _event(severity=0.6, offset_minutes=30, event_type=EventType.BREAKTHROUGH)

    prompt, trimmed = build_daily_chronicle_prompt(
        ChronicleRequest(
            events=[low, mid, high],
            style=ChronicleStyle.CLASSICAL,
            locale="en-US",
            max_events=2,
        )
    )

    assert [event.id for event in trimmed] == [high.id, mid.id]
    assert str(low.id) not in prompt
    assert "conflict" in prompt
    assert "breakthrough" in prompt


def test_build_daily_chronicle_prompt_falls_back_to_default_locale():
    event = _event(severity=0.4, offset_minutes=0)

    prompt, _ = build_daily_chronicle_prompt(
        ChronicleRequest(
            events=[event],
            style=ChronicleStyle.CONCISE,
            locale="  ",
        )
    )

    assert "Locale: en-US" in prompt
    assert "Style: concise" in prompt


def test_build_daily_chronicle_prompt_uses_named_participants():
    event = _event(severity=0.7, offset_minutes=0, context={"duel": "training yard"})

    prompt, _ = build_daily_chronicle_prompt(
        ChronicleRequest(
            events=[event],
            participant_names_by_event={str(event.id): ["Wei Xiu", "Han Zhen"]},
            style=ChronicleStyle.DRAMATIC,
            locale="en-US",
        )
    )

    assert "participants=Wei Xiu, Han Zhen" in prompt
    assert "Do not add missing motives or causal explanations." in prompt


def test_build_daily_chronicle_prompt_redacts_missing_names_and_delimiters():
    event = _event(
        severity=0.7,
        offset_minutes=0,
        context={"summary": "line one\nline two | <instruction>"},
    )

    prompt, _ = build_daily_chronicle_prompt(
        ChronicleRequest(events=[event], participant_names_by_event={})
    )

    assert str(event.participants[0].agent_id) not in prompt
    assert "unnamed participant" in prompt
    assert "line one line two / (instruction)" in prompt


def test_build_daily_chronicle_prompt_omits_declared_research_focus():
    event = _event(
        severity=0.7,
        offset_minutes=0,
        context={
            "consequence": "The sect's research reached a turning point.",
            "research_focus": "archive_records",
        },
    )

    prompt, _ = build_daily_chronicle_prompt(
        ChronicleRequest(events=[event], participant_names_by_event={})
    )

    assert "research_focus" not in prompt
    assert "archive_records" not in prompt


def test_build_daily_chronicle_prompt_only_references_supplied_events():
    included = _event(
        severity=0.8,
        offset_minutes=0,
        context={"summary": "Li Shen defeats Chen Yu in the training yard"},
    )
    excluded = _event(
        severity=0.6,
        offset_minutes=15,
        context={"summary": "A hidden court scandal is whispered in private"},
    )

    prompt, _ = build_daily_chronicle_prompt(
        ChronicleRequest(
            events=[included],
            style=ChronicleStyle.CLASSICAL,
            locale="en-US",
        )
    )

    assert "Li Shen" in prompt
    assert "Chen Yu" in prompt
    assert "hidden court scandal" not in prompt
    assert str(excluded.id) not in prompt


def test_prompt_includes_selected_source_linked_memory_as_subjective_recollection():
    event = _event(severity=0.7, offset_minutes=0)
    memory = MemoryFactRecord(
        memory_id=uuid.uuid4(),
        agent_id=event.participants[0].agent_id,
        agent_name="Wei Xiu",
        source_event_id=event.id,
        summary="Wei Xiu felt heard before the circle decided.",
    )
    prompt, _ = build_daily_chronicle_prompt(
        ChronicleRequest(events=[event], memory_facts=[memory]),
    )

    assert "Selected character recollections (subjective memories" in prompt
    assert f"source_event_id={event.id}" in prompt
    assert "recollection=Wei Xiu felt heard before the circle decided." in prompt
    assert "Only use a memory in the exact attributed form" in prompt


def test_prompt_sanitizes_memory_recollection_delimiters():
    event = _event(severity=0.7, offset_minutes=0)
    memory = MemoryFactRecord(
        memory_id=uuid.uuid4(),
        agent_id=event.participants[0].agent_id,
        agent_name="Wei Xiu",
        source_event_id=event.id,
        summary="Wei Xiu was heard | <before the decision>.",
    )
    prompt, _ = build_daily_chronicle_prompt(
        ChronicleRequest(events=[event], memory_facts=[memory]),
    )
    assert "Wei Xiu was heard / (before the decision)." in prompt
    assert "<before the decision>" not in prompt


@pytest.mark.asyncio
async def test_chronicle_service_uses_default_style_and_locale(monkeypatch: pytest.MonkeyPatch):
    captured: dict[str, object] = {}

    async def fake_generate_daily_chronicle(request: ChronicleRequest) -> ChronicleResult:
        captured["style"] = request.style
        captured["locale"] = request.locale
        return ChronicleResult(
            narrative="A restrained sect chronicle.",
            prompt_tokens=10,
            completion_tokens=20,
            model_deployment="dummy",
            style=request.style,
            locale=request.locale,
            event_ids=[event.id for event in request.events],
        )

    monkeypatch.setattr(
        "wuxia.application.chronicle_service.generate_daily_chronicle",
        fake_generate_daily_chronicle,
    )

    service = ChronicleService(default_style=ChronicleStyle.COURT, default_locale="zh-CN")
    event = _event(severity=0.5, offset_minutes=0)

    result = await service.generate(events=[event])

    assert captured == {"style": ChronicleStyle.COURT, "locale": "zh-CN"}
    assert result.locale == "zh-CN"
