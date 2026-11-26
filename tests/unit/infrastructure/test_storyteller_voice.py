"""Voice cards at the storyteller boundary: wording and validation change, facts never do."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from wuxia.application import chronicle_pipeline
from wuxia.application.chronicle_pipeline import ChronicleBudget, ChroniclePipeline
from wuxia.application.voice_service import build_voice_directive
from wuxia.core.exceptions import StorytellerError
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.events.models import Event, EventParticipantRole, EventType
from wuxia.domain.sect.rival_sects import RivalSectDailyEvent
from wuxia.infrastructure.ai import storyteller
from wuxia.infrastructure.ai.storyteller import (
    ChronicleRequest,
    ChronicleResult,
    ChronicleStyle,
    RivalSectChronicleRequest,
    _validate_narrative,
    build_daily_chronicle_prompt,
    build_rival_sect_chronicle_prompt,
    generate_daily_chronicle,
)

KEYS = ("wuxia", "nordic", "scholar", "great_river")


def _voice(key: str):
    return build_voice_directive(builtin_registry().latest(key))


def _event(severity: float = 0.9) -> Event:
    event = Event(
        id=uuid.UUID(int=7),
        sect_id=uuid.UUID(int=8),
        event_type=EventType.CONFLICT,
        severity=severity,
        context={"summary": "a duel at the gate", "qi_delta": 4},
        occurred_at=datetime(2026, 9, 2, 9, 0, tzinfo=UTC) + timedelta(minutes=1),
    )
    event.add_participant(uuid.UUID(int=9), EventParticipantRole.INITIATOR)
    return event


def _prompt(voice=None) -> str:
    return build_daily_chronicle_prompt(
        ChronicleRequest(events=[_event()], style=ChronicleStyle.CLASSICAL, voice=voice)
    )[0]


def _facts(prompt: str) -> str:
    return re.search(r"<facts>.*?</facts>", prompt, re.S).group(0)  # type: ignore[union-attr]


def test_no_voice_leaves_the_prompt_untouched() -> None:
    prompt = _prompt()
    assert "Voice:" not in prompt
    assert prompt == _prompt(None)
    assert prompt.rstrip().splitlines()[-1].startswith("Style instruction:")


@pytest.mark.parametrize("key", KEYS)
def test_voice_is_appended_after_the_facts_and_requirements(key: str) -> None:
    prompt = _prompt(_voice(key))
    base = _prompt()
    assert prompt.startswith(base)
    assert prompt[len(base) :].lstrip("\n").startswith("Voice: ")
    assert _voice(key).prompt_block() in prompt


def test_facts_and_requirements_are_identical_across_every_voice() -> None:
    base = _prompt()
    for key in KEYS:
        prompt = _prompt(_voice(key))
        assert _facts(prompt) == _facts(base)
        assert prompt.split("Voice: ")[0].rstrip() == base.rstrip()


def test_rival_prompt_accepts_a_voice_without_touching_facts() -> None:
    event = RivalSectDailyEvent(
        id=uuid.UUID(int=1),
        player_sect_id=uuid.UUID(int=2),
        rival_sect_id=uuid.UUID(int=3),
        event_type="espionage",  # type: ignore[arg-type]
        severity=0.7,
        headline="A scout was caught",
        summary="Nothing more.",
        occurred_at=datetime(2026, 9, 2, tzinfo=UTC),
        payload={},
    )
    request = RivalSectChronicleRequest(sect_name="A", rival_sect_name="B", events=[event])
    base, _ = build_rival_sect_chronicle_prompt(request)
    with_voice, _ = build_rival_sect_chronicle_prompt(
        RivalSectChronicleRequest(
            sect_name="A", rival_sect_name="B", events=[event], voice=_voice("nordic")
        )
    )
    assert with_voice.startswith(base)
    assert "Voice: Saga" in with_voice
    assert _facts(with_voice) == _facts(base)


def test_banned_phrase_in_output_is_rejected_only_when_a_voice_applies() -> None:
    text = "The sect master spoke at dawn."
    assert _validate_narrative(text, max_paragraphs=2) == text
    assert _validate_narrative(text, max_paragraphs=2, voice=_voice("wuxia")) == text
    with pytest.raises(StorytellerError, match="sect"):
        _validate_narrative(text, max_paragraphs=2, voice=_voice("nordic"))


class _Completions:
    def __init__(self, content: str) -> None:
        self.content = content
        self.messages: list[dict] = []

    async def create(self, *, messages, **_):
        self.messages = messages
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))],
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
        )


def _client(content: str) -> tuple[SimpleNamespace, _Completions]:
    completions = _Completions(content)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions)), completions


@pytest.mark.asyncio
async def test_generation_sends_the_voice_and_enforces_its_bans(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, completions = _client("The clan met at the gate. Blades were drawn.")
    monkeypatch.setattr(storyteller, "_get_client", lambda: client)
    request = ChronicleRequest(events=[_event()], voice=_voice("nordic"))
    result = await generate_daily_chronicle(request)
    assert result.narrative.startswith("The clan")
    user = completions.messages[1]["content"]
    assert "Voice: Saga" in user and "Never use:" in user
    assert completions.messages[0]["content"] == storyteller.STATIC_SYSTEM_PROMPT

    client, _ = _client("The sect met at the gate.")
    monkeypatch.setattr(storyteller, "_get_client", lambda: client)
    with pytest.raises(StorytellerError, match="banned voice phrase"):
        await generate_daily_chronicle(request)


@pytest.mark.asyncio
async def test_generation_reports_missing_token_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    async def create(**kwargs):
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="The clan met at the gate."))],
            usage=None,
        )

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(storyteller, "_get_client", lambda: client)

    with pytest.raises(StorytellerError, match="did not include token usage"):
        await generate_daily_chronicle(ChronicleRequest(events=[_event()]))

    rival_event = RivalSectDailyEvent(
        id=uuid.UUID(int=1),
        player_sect_id=uuid.UUID(int=2),
        rival_sect_id=uuid.UUID(int=3),
        event_type="espionage",  # type: ignore[arg-type]
        severity=0.7,
        headline="A scout was caught",
        summary="Nothing more.",
        occurred_at=datetime(2026, 9, 2, tzinfo=UTC),
        payload={},
    )
    with pytest.raises(StorytellerError, match="did not include token usage"):
        await storyteller.generate_rival_sect_chronicle(
            RivalSectChronicleRequest(sect_name="A", rival_sect_name="B", events=[rival_event])
        )


@pytest.mark.asyncio
async def test_pipeline_passes_the_voice_and_falls_back_on_a_banned_phrase(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list = []

    async def fake_generate(request: ChronicleRequest) -> ChronicleResult:
        seen.append(request.voice)
        raise StorytellerError("Azure OpenAI used banned voice phrase(s): sect.")

    monkeypatch.setattr(chronicle_pipeline, "generate_daily_chronicle", fake_generate)
    voice = _voice("scholar")
    pipeline = ChroniclePipeline(budget=ChronicleBudget(llm_min_priority_score=0.0))
    result = await pipeline.generate(
        events=[_event()],
        memories=[],
        relationships=[],
        agent_names={uuid.UUID(int=9): "Mara"},
        voice=voice,
    )
    assert seen == [voice]
    assert result.used_fallback is True
    assert result.generation_mode == "deterministic_failure"
    assert result.daily_chronicle.strip()
