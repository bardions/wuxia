"""Application service for localized daily chronicle generation."""

import uuid
from collections.abc import Sequence

from wuxia.application.chronicle_pipeline import (
    ChronicleBudget,
    ChroniclePipeline,
    ChroniclePipelineResult,
    MemorySignal,
    RelationshipSignal,
    SectEvolutionSignal,
)
from wuxia.core.config import settings
from wuxia.domain.culture.voice import VoiceDirective
from wuxia.domain.events.models import Event
from wuxia.domain.sect.models import SectSpecialization
from wuxia.infrastructure.ai.storyteller import (
    ChronicleRequest,
    ChronicleResult,
    ChronicleStyle,
    generate_daily_chronicle,
)


class ChronicleService:
    """Orchestrates style-aware, localized chronicle generation for one sect-day."""

    def __init__(
        self,
        *,
        default_style: ChronicleStyle = ChronicleStyle.CLASSICAL,
        default_locale: str = "en-US",
    ) -> None:
        self._default_style = default_style
        self._default_locale = default_locale
        self._pipeline = ChroniclePipeline(
            budget=ChronicleBudget(llm_min_priority_score=settings.ai_llm_min_priority_score),
            default_style=default_style,
            default_locale=default_locale,
        )

    async def generate(
        self,
        *,
        events: Sequence[Event],
        participant_names_by_event: dict[str, list[str]] | None = None,
        style: ChronicleStyle | None = None,
        locale: str | None = None,
    ) -> ChronicleResult:
        request = ChronicleRequest(
            events=list(events),
            participant_names_by_event=participant_names_by_event or {},
            style=style or self._default_style,
            locale=locale or self._default_locale,
        )
        return await generate_daily_chronicle(request)

    async def generate_with_context(
        self,
        *,
        events: Sequence[Event],
        memories: Sequence[MemorySignal | object],
        relationships: Sequence[RelationshipSignal | object],
        agent_names: dict[uuid.UUID, str],
        participant_names_by_event: dict[str, list[str]] | None = None,
        style: ChronicleStyle | None = None,
        locale: str | None = None,
        allow_llm: bool = True,
        culture_slug: str | None = None,
        sect_specialization: SectSpecialization | str | None = None,
        sect_evolution: SectEvolutionSignal | object | None = None,
        voice: VoiceDirective | None = None,
    ) -> ChroniclePipelineResult:
        return await self._pipeline.generate(
            events=events,
            memories=memories,
            relationships=relationships,
            agent_names=agent_names,
            participant_names_by_event=participant_names_by_event,
            style=style,
            locale=locale,
            allow_llm=allow_llm,
            culture_slug=culture_slug,
            sect_specialization=sect_specialization,
            sect_evolution=sect_evolution,
            voice=voice,
        )
