"""
Azure OpenAI storytelling client.

RULE: This module is the ONLY place in the codebase that calls an LLM.
      It is used exclusively for generating narrative text from structured event data.
      It must never make gameplay decisions.
"""

import logging
import time
import uuid
from dataclasses import dataclass, field
from enum import StrEnum

from openai import AsyncAzureOpenAI

from wuxia.core.config import settings
from wuxia.core.exceptions import StorytellerError
from wuxia.domain.chronicle.grounding import MemoryFactRecord
from wuxia.domain.culture.voice import VoiceDirective
from wuxia.domain.events.models import Event
from wuxia.domain.sect.rival_sects import RivalSectDailyEvent

_client: AsyncAzureOpenAI | None = None
_logger = logging.getLogger(__name__)


class ChronicleStyle(StrEnum):
    CLASSICAL = "classical"
    DRAMATIC = "dramatic"
    CONCISE = "concise"
    COURT = "court"


@dataclass(frozen=True)
class ChronicleRequest:
    events: list[Event]
    participant_names_by_event: dict[str, list[str]] = field(default_factory=dict)
    style: ChronicleStyle = ChronicleStyle.CLASSICAL
    locale: str = "en-US"
    max_events: int = 10
    max_paragraphs: int = 4
    voice: VoiceDirective | None = None
    memory_facts: list[MemoryFactRecord] = field(default_factory=list)


@dataclass(frozen=True)
class ChronicleResult:
    narrative: str
    prompt_tokens: int
    completion_tokens: int
    model_deployment: str
    style: ChronicleStyle
    locale: str
    event_ids: list[uuid.UUID]


@dataclass(frozen=True)
class RivalSectChronicleRequest:
    sect_name: str
    rival_sect_name: str
    events: list[RivalSectDailyEvent]
    style: ChronicleStyle = ChronicleStyle.CLASSICAL
    locale: str = "en-US"
    max_events: int = 8
    max_paragraphs: int = 3
    voice: VoiceDirective | None = None


@dataclass(frozen=True)
class RivalSectChronicleResult:
    narrative: str
    prompt_tokens: int
    completion_tokens: int
    model_deployment: str
    style: ChronicleStyle
    locale: str
    event_ids: list[uuid.UUID]


def _get_client() -> AsyncAzureOpenAI:
    global _client
    if _client is None:
        _client = AsyncAzureOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            timeout=settings.azure_openai_timeout_seconds,
        )
    return _client


# Static system prompt for prefix caching across all chronicle generations.
STATIC_SYSTEM_PROMPT = (
    "You are a narrative renderer for a deterministic simulation.\n\n"
    "Write only a concise chronicle from the supplied facts.\n"
    "Do not invent causes, motives, mechanics, numbers, outcomes, participants, or events.\n"
    "If the facts are sparse, write less.\n"
    "Never make gameplay decisions.\n"
    "Return only the narrative text."
)
SYSTEM_PROMPT = STATIC_SYSTEM_PROMPT  # backwards-compatible alias

STYLE_INSTRUCTIONS: dict[ChronicleStyle, str] = {
    ChronicleStyle.CLASSICAL: (
        "Write like a refined sect chronicle: elevated, lyrical, and restrained."
    ),
    ChronicleStyle.DRAMATIC: (
        "Write with high dramatic tension, but remain faithful to the facts provided."
    ),
    ChronicleStyle.CONCISE: "Write economically, with compact sentences and minimal ornament.",
    ChronicleStyle.COURT: (
        "Write like an official court annal: formal, composed, and records-oriented."
    ),
}

LOCALE_FALLBACK = "en-US"


def _normalize_locale(locale: str | None) -> str:
    if locale is None or not locale.strip():
        return LOCALE_FALLBACK
    return locale.strip()


def _sorted_events(events: list[Event]) -> list[Event]:
    return sorted(
        events,
        key=lambda event: (
            -event.severity,
            event.simulation_date.toordinal() if event.simulation_date else 99_999_999,
            event.stream_version if event.stream_version is not None else 2**31,
            str(event.id),
        ),
    )


def _participant_names(event: Event, names_by_event: dict[str, list[str]]) -> str:
    names = [
        _safe_fact_value(name, max_length=80) for name in names_by_event.get(str(event.id), [])
    ]
    if names:
        return ", ".join(names)
    if not event.participants:
        return "none recorded"
    return ", ".join("unnamed participant" for _ in event.participants)


# Who and what happened come first so the length cap never cuts them off.
_CONTEXT_PRIORITY = (
    "headline",
    "summary",
    "target_agent_name",
    "response_kind",
    "what_changed",
    "consequence",
    "who_changed",
    "why_it_matters",
)
_CONTEXT_NOISE = frozenset({"system", "resolution_mode", "chapter", "action"})
_CONTEXT_NOT_FOR_NARRATION = frozenset({"research_focus"})


def _compact_context(context: dict[str, object], max_length: int = 180) -> str:
    if not context:
        return "no additional context"
    first = [
        (k, context[k])
        for k in _CONTEXT_PRIORITY
        if k in context and k not in _CONTEXT_NOT_FOR_NARRATION
    ]
    rest = sorted(
        (
            (k, v)
            for k, v in context.items()
            if k not in _CONTEXT_PRIORITY
            and k not in _CONTEXT_NOT_FOR_NARRATION
            and not (first and (k in _CONTEXT_NOISE or str(k).endswith("_id")))
        ),
        key=lambda item: str(item[0]),
    )
    compact = "; ".join(
        f"{_safe_fact_value(key, max_length=40)}={_safe_fact_value(value, max_length=120)}"
        for key, value in [*first, *rest]
    )
    return compact[:max_length]


def _safe_fact_value(value: object, *, max_length: int) -> str:
    """Keep canonical fact text bounded and separate from prompt instructions."""
    text = str(value).replace("\r", " ").replace("\n", " ")
    text = text.replace("|", "/").replace("<", "(").replace(">", ")")
    return " ".join(text.split())[:max_length]


def _voice_lines(voice: VoiceDirective | None) -> list[str]:
    return ["", voice.prompt_block()] if voice is not None else []


def _validate_narrative(
    narrative: str, *, max_paragraphs: int, voice: VoiceDirective | None = None
) -> str:
    normalized = narrative.strip()
    if not normalized:
        raise StorytellerError("Azure OpenAI returned empty chronicle content.")
    if "```" in normalized:
        raise StorytellerError("Azure OpenAI returned formatted code content instead of prose.")
    max_words = max(max_paragraphs, 1) * 140
    if len(normalized.split()) > max_words:
        raise StorytellerError("Azure OpenAI returned chronicle content above the word budget.")
    if voice is not None and (hits := voice.violations(normalized)):
        raise StorytellerError(f"Azure OpenAI used banned voice phrase(s): {', '.join(hits)}.")
    return normalized


def build_daily_chronicle_prompt(request: ChronicleRequest) -> tuple[str, list[Event]]:
    locale = _normalize_locale(request.locale)
    trimmed_events = _sorted_events(request.events)[: max(request.max_events, 1)]
    facts: list[str] = []
    for idx, event in enumerate(trimmed_events, start=1):
        facts.append(
            " | ".join(
                [
                    f"{idx}.",
                    "simulation_date="
                    f"{event.simulation_date.isoformat() if event.simulation_date else 'unknown'}",
                    "stream_version="
                    f"{event.stream_version if event.stream_version is not None else 'unknown'}",
                    event.event_type,
                    f"severity={event.severity:.2f}",
                    f"participants={_participant_names(event, request.participant_names_by_event)}",
                    f"context={_compact_context(event.context)}",
                ]
            )
        )

    memory_lines = [
        " | ".join(
            (
                f"owner={_safe_fact_value(memory.agent_name, max_length=80)}",
                f"source_event_id={memory.source_event_id}",
                f"recollection={_safe_fact_value(memory.summary, max_length=200)}",
            )
        )
        for memory in request.memory_facts
        if memory.source_event_id and memory.summary
    ]

    style_instruction = STYLE_INSTRUCTIONS.get(
        request.style, STYLE_INSTRUCTIONS[ChronicleStyle.CLASSICAL]
    )
    style = request.style.value if isinstance(request.style, ChronicleStyle) else request.style

    user_prompt = "\n".join(
        [
            "Task: Render a sect chronicle.",
            f"Locale: {locale}",
            f"Style: {style}",
            f"Maximum paragraphs: {max(request.max_paragraphs, 1)}",
            "",
            "The following facts are authoritative and complete:",
            "<facts>",
            *facts,
            "</facts>",
            "",
            "Selected character recollections (subjective memories, not new objective events):",
            "<memories>",
            *memory_lines,
            "</memories>",
            "",
            "Requirements:",
            "- Mention the most severe event early in the chronicle.",
            "- Preserve supplied names and event meanings.",
            (
                "- Mention diplomacy, trade, espionage, rivalry, or outcomes "
                "only when explicitly present."
            ),
            "- Do not add missing motives or causal explanations.",
            "- Only use a memory in the exact attributed form: [owner] remembers: [recollection].",
            (
                "- A memory is what its owner recalls; do not present it as i"
                "ndependently verified fact."
            ),
            "",
            f"Style instruction: {style_instruction}",
            *_voice_lines(request.voice),
        ]
    )
    return user_prompt, trimmed_events


def build_rival_sect_chronicle_prompt(
    request: RivalSectChronicleRequest,
) -> tuple[str, list[RivalSectDailyEvent]]:
    locale = _normalize_locale(request.locale)
    trimmed_events = sorted(
        request.events,
        key=lambda event: (-event.severity, event.occurred_at, str(event.id)),
    )[: max(request.max_events, 1)]
    facts = [
        " | ".join(
            [
                f"{idx}.",
                "simulation_date="
                f"{event.simulation_date.isoformat() if event.simulation_date else 'unknown'}",
                f"stream_version={getattr(event, 'stream_version', None) or 'unknown'}",
                event.event_type,
                f"severity={event.severity:.2f}",
                f"headline={event.headline}",
                f"summary={event.summary}",
                f"payload={_compact_context(event.payload)}",
            ]
        )
        for idx, event in enumerate(trimmed_events, start=1)
    ]
    style_instruction = STYLE_INSTRUCTIONS.get(
        request.style, STYLE_INSTRUCTIONS[ChronicleStyle.CLASSICAL]
    )
    style = request.style.value if isinstance(request.style, ChronicleStyle) else request.style
    prompt = "\n".join(
        [
            "Task: Render an inter-sect chronicle.",
            f"Locale: {locale}",
            f"Style: {style}",
            f"Maximum paragraphs: {max(request.max_paragraphs, 1)}",
            f"Primary sect: {request.sect_name}",
            f"Rival sect: {request.rival_sect_name}",
            "",
            "The following facts are authoritative and complete:",
            "<facts>",
            *facts,
            "</facts>",
            "",
            "Requirements:",
            "- Preserve supplied names and event meanings.",
            (
                "- Mention diplomacy, trade, espionage, rivalry, or outcomes "
                "only when explicitly present."
            ),
            "- Do not add missing motives or causal explanations.",
            "",
            f"Style instruction: {style_instruction}",
            *_voice_lines(request.voice),
        ]
    )
    return prompt, trimmed_events


async def generate_daily_chronicle(request: ChronicleRequest) -> ChronicleResult:
    """
    Generate one localized chronicle for a sect-day from structured events.

    Optimized for prompt prefix caching and low token overhead (~400 prompt tokens,
    capped completion tokens).
    """
    if not request.events:
        raise StorytellerError("Cannot generate chronicle from an empty event list.")

    locale = _normalize_locale(request.locale)
    user_prompt, trimmed_events = build_daily_chronicle_prompt(
        ChronicleRequest(
            events=request.events,
            participant_names_by_event=request.participant_names_by_event,
            style=request.style,
            locale=locale,
            max_events=request.max_events,
            max_paragraphs=request.max_paragraphs,
            voice=request.voice,
        )
    )

    started_at = time.monotonic()
    try:
        client = _get_client()
        response = await client.chat.completions.create(
            model=settings.azure_openai_deployment,
            messages=[
                {"role": "system", "content": STATIC_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=360,
            temperature=0.35,
        )
    except Exception as exc:
        _logger.warning(
            "storyteller_call_failed kind=daily duration_ms=%d error_type=%s",
            round((time.monotonic() - started_at) * 1000),
            type(exc).__name__,
        )
        raise StorytellerError(f"Azure OpenAI chronicle call failed: {exc}") from exc

    usage = response.usage
    if usage is None:
        _logger.warning("storyteller_call_failed kind=daily error_type=MissingUsage")
        raise StorytellerError("Azure OpenAI chronicle response did not include token usage.")
    choice = response.choices[0]
    narrative = _validate_narrative(
        choice.message.content or "",
        max_paragraphs=request.max_paragraphs,
        voice=request.voice,
    )
    _logger.info(
        (
            "storyteller_call_succeeded kind=daily duration_ms=%d prompt_"
            "tokens=%d completion_tokens=%d"
        ),
        round((time.monotonic() - started_at) * 1000),
        usage.prompt_tokens,
        usage.completion_tokens,
    )
    return ChronicleResult(
        narrative=narrative,
        prompt_tokens=usage.prompt_tokens,
        completion_tokens=usage.completion_tokens,
        model_deployment=settings.azure_openai_deployment,
        style=request.style,
        locale=locale,
        event_ids=[event.id for event in trimmed_events],
    )


async def generate_rival_sect_chronicle(
    request: RivalSectChronicleRequest,
) -> RivalSectChronicleResult:
    """Generate a localized chronicle focused on one rival-sect relationship."""
    if not request.events:
        raise StorytellerError("Cannot generate rival sect chronicle from an empty event list.")

    locale = _normalize_locale(request.locale)
    user_prompt, trimmed_events = build_rival_sect_chronicle_prompt(
        RivalSectChronicleRequest(
            sect_name=request.sect_name,
            rival_sect_name=request.rival_sect_name,
            events=request.events,
            style=request.style,
            locale=locale,
            max_events=request.max_events,
            max_paragraphs=request.max_paragraphs,
            voice=request.voice,
        )
    )

    started_at = time.monotonic()
    try:
        client = _get_client()
        response = await client.chat.completions.create(
            model=settings.azure_openai_deployment,
            messages=[
                {"role": "system", "content": STATIC_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=360,
            temperature=0.35,
        )
    except Exception as exc:
        _logger.warning(
            "storyteller_call_failed kind=rival_sect duration_ms=%d error_type=%s",
            round((time.monotonic() - started_at) * 1000),
            type(exc).__name__,
        )
        raise StorytellerError(f"Azure OpenAI rival sect chronicle call failed: {exc}") from exc

    usage = response.usage
    if usage is None:
        _logger.warning("storyteller_call_failed kind=rival_sect error_type=MissingUsage")
        raise StorytellerError("Azure OpenAI rival sect response did not include token usage.")
    choice = response.choices[0]
    narrative = _validate_narrative(
        choice.message.content or "",
        max_paragraphs=request.max_paragraphs,
        voice=request.voice,
    )
    _logger.info(
        (
            "storyteller_call_succeeded kind=rival_sect duration_ms=%d pr"
            "ompt_tokens=%d completion_tokens=%d"
        ),
        round((time.monotonic() - started_at) * 1000),
        usage.prompt_tokens,
        usage.completion_tokens,
    )
    return RivalSectChronicleResult(
        narrative=narrative,
        prompt_tokens=usage.prompt_tokens,
        completion_tokens=usage.completion_tokens,
        model_deployment=settings.azure_openai_deployment,
        style=request.style,
        locale=locale,
        event_ids=[event.id for event in trimmed_events],
    )
