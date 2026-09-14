"""
Azure OpenAI storytelling client.

RULE: This module is the ONLY place in the codebase that calls an LLM.
      It is used exclusively for generating narrative text from structured event data.
      It must never make gameplay decisions.
"""
import uuid
from dataclasses import dataclass, field
from enum import StrEnum

from openai import AsyncAzureOpenAI

from wuxia.core.config import settings
from wuxia.core.exceptions import StorytellerError
from wuxia.domain.events.models import Event
from wuxia.domain.sect.rival_sects import RivalSectDailyEvent


_client: AsyncAzureOpenAI | None = None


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
        )
    return _client


# Fully static system prompt for 100% prefix caching across all chronicle generations
STATIC_SYSTEM_PROMPT = (
    "You are the official chronicler of a xianxia cultivation sect. "
    "Write vivid, atmospheric narrative prose only from the provided structured event facts. "
    "Do not invent game mechanics, numbers, causes, motivations, or outcomes not present in the input. "
    "If input is sparse, stay brief instead of filling gaps. "
    "Output only the chronicle text."
)
SYSTEM_PROMPT = STATIC_SYSTEM_PROMPT  # backwards-compatible alias

STYLE_INSTRUCTIONS: dict[ChronicleStyle, str] = {
    ChronicleStyle.CLASSICAL: "Write like a refined sect chronicle: elevated, lyrical, and restrained.",
    ChronicleStyle.DRAMATIC: "Write with high dramatic tension, but remain faithful to the facts provided.",
    ChronicleStyle.CONCISE: "Write economically, with compact sentences and minimal ornament.",
    ChronicleStyle.COURT: "Write like an official court annal: formal, composed, and records-oriented.",
}

LOCALE_FALLBACK = "en-US"


def _normalize_locale(locale: str | None) -> str:
    if locale is None or not locale.strip():
        return LOCALE_FALLBACK
    return locale.strip()


def _sorted_events(events: list[Event]) -> list[Event]:
    return sorted(events, key=lambda event: (-event.severity, event.occurred_at, str(event.id)))


def _participant_names(event: Event, names_by_event: dict[str, list[str]]) -> str:
    names = names_by_event.get(str(event.id), [])
    if names:
        return ", ".join(names)
    if not event.participants:
        return "none recorded"
    return ", ".join(str(participant.agent_id) for participant in event.participants)


def _compact_context(context: dict, max_length: int = 180) -> str:
    if not context:
        return "no additional context"
    compact = "; ".join(f"{key}={value}" for key, value in sorted(context.items()))
    return compact[:max_length]


def build_daily_chronicle_prompt(request: ChronicleRequest) -> tuple[str, list[Event]]:
    locale = _normalize_locale(request.locale)
    trimmed_events = _sorted_events(request.events)[: max(request.max_events, 1)]
    facts: list[str] = []
    for idx, event in enumerate(trimmed_events, start=1):
        facts.append(
            " | ".join(
                [
                    f"{idx}.",
                    event.occurred_at.isoformat(),
                    event.event_type,
                    f"severity={event.severity:.2f}",
                    f"participants={_participant_names(event, request.participant_names_by_event)}",
                    f"context={_compact_context(event.context)}",
                ]
            )
        )

    style_instruction = STYLE_INSTRUCTIONS.get(
        request.style, STYLE_INSTRUCTIONS[ChronicleStyle.CLASSICAL]
    )

    user_prompt = "\n".join(
        [
            "Task: Write the daily sect chronicle.",
            f"Locale: {locale}",
            f"Style: {request.style.value if isinstance(request.style, ChronicleStyle) else request.style}",
            f"Style instruction: {style_instruction}",
            f"Length: {max(request.max_paragraphs, 1)} short paragraphs maximum.",
            "",
            "Facts:",
            *facts,
            "",
            "Requirements:",
            "- Keep all facts consistent with the input.",
            "- Do not invent mechanics, numbers, causes, motivations, or outcomes not present in the input.",
            "- Mention the most severe event early in the chronicle.",
            "- Preserve names as given unless transliteration is explicitly required by the locale.",
            f"- Write entirely in locale {locale}.",
            "- Output only the chronicle text.",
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
                event.occurred_at.isoformat(),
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
    prompt = "\n".join(
        [
            "Task: Write the daily inter-sect chronicle.",
            f"Locale: {locale}",
            f"Style: {request.style.value if isinstance(request.style, ChronicleStyle) else request.style}",
            f"Style instruction: {style_instruction}",
            f"Primary sect: {request.sect_name}",
            f"Rival sect: {request.rival_sect_name}",
            f"Length: {max(request.max_paragraphs, 1)} short paragraphs maximum.",
            "",
            "Facts:",
            *facts,
            "",
            "Requirements:",
            "- Preserve the rivalry dynamics exactly as provided.",
            "- Mention diplomacy, trade, espionage, or competition only when present in the facts.",
            "- Do not invent mechanics, numbers, causes, motivations, winners, losses, or strategy beyond the input.",
            f"- Write entirely in locale {locale}.",
            "- Output only the chronicle text.",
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
        )
    )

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
        raise StorytellerError(f"Azure OpenAI chronicle call failed: {exc}") from exc

    choice = response.choices[0]
    return ChronicleResult(
        narrative=(choice.message.content or "").strip(),
        prompt_tokens=response.usage.prompt_tokens,
        completion_tokens=response.usage.completion_tokens,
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
        )
    )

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
        raise StorytellerError(f"Azure OpenAI rival sect chronicle call failed: {exc}") from exc

    choice = response.choices[0]
    return RivalSectChronicleResult(
        narrative=(choice.message.content or "").strip(),
        prompt_tokens=response.usage.prompt_tokens,
        completion_tokens=response.usage.completion_tokens,
        model_deployment=settings.azure_openai_deployment,
        style=request.style,
        locale=locale,
        event_ids=[event.id for event in trimmed_events],
    )
