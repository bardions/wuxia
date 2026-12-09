"""Budget-aware chronicle pipeline with deterministic prioritization and fallback output."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime

from wuxia.core.exceptions import StorytellerError
from wuxia.domain.chronicle import FactSet, MemoryFactRecord, enforce_grounding
from wuxia.domain.culture.voice import VoiceDirective
from wuxia.domain.diplomacy.treaties import RegionalInfluenceMap
from wuxia.domain.events.models import Event, EventType
from wuxia.domain.sect.models import (
    MasteryEvolutionTier,
    SectEvolutionStage,
    SectIdentitySummary,
    SectMasteryKind,
    SectSpecialization,
)
from wuxia.infrastructure.ai.storyteller import (
    ChronicleRequest,
    ChronicleResult,
    ChronicleStyle,
    generate_daily_chronicle,
)

_logger = logging.getLogger(__name__)


def _voice_terms(voice: VoiceDirective | None) -> tuple[str, ...]:
    """Words a voice card may legitimately capitalize: its form, calendar and wording."""
    if voice is None:
        return ()
    phrases = [voice.form_label, voice.calendar, *voice.lexicon]
    phrases += [word for pair in voice.wording for word in pair]
    return tuple(word for phrase in phrases for word in phrase.split())


def _event_chronology_key(event: Event) -> tuple[int, int, str]:
    return (
        event.simulation_date.toordinal()
        if event.simulation_date is not None
        else date.max.toordinal(),
        event.stream_version if event.stream_version is not None else 2**31,
        str(event.id),
    )


_EVENT_TYPE_WEIGHT: dict[EventType, int] = {
    EventType.BREAKTHROUGH: 18,
    EventType.BETRAYAL: 17,
    EventType.DEATH: 16,
    EventType.CONFLICT: 14,
    EventType.ESPIONAGE: 13,
    EventType.COMPETITION: 10,
    EventType.DIPLOMACY: 8,
    EventType.ALLIANCE: 8,
    EventType.DISCOVERY: 7,
    EventType.TRADE: 6,
    EventType.RITUAL: 5,
    EventType.TRAINING: 4,
}

_SPECIALIZATION_EVENT_BONUS: dict[SectSpecialization, dict[EventType, float]] = {
    SectSpecialization.BALANCED: {
        EventType.TRAINING: 1.5,
        EventType.ALLIANCE: 1.5,
        EventType.DISCOVERY: 1.0,
        EventType.DIPLOMACY: 1.0,
    },
    SectSpecialization.MARTIAL: {
        EventType.CONFLICT: 12.0,
        EventType.COMPETITION: 8.0,
        EventType.BREAKTHROUGH: 6.0,
        EventType.TRAINING: 5.0,
        EventType.DEATH: 3.0,
    },
    SectSpecialization.SCHOLAR: {
        EventType.DISCOVERY: 12.0,
        EventType.RITUAL: 7.0,
        EventType.TRAINING: 9.0,
        EventType.DIPLOMACY: 2.0,
        EventType.COMPETITION: 3.0,
    },
    SectSpecialization.DIPLOMATIC: {
        EventType.DIPLOMACY: 12.0,
        EventType.ALLIANCE: 9.0,
        EventType.TRADE: 6.0,
        EventType.RITUAL: 4.0,
        EventType.DISCOVERY: 2.0,
    },
    SectSpecialization.SHADOW: {
        EventType.ESPIONAGE: 12.0,
        EventType.BETRAYAL: 10.0,
        EventType.CONFLICT: 6.0,
        EventType.DISCOVERY: 3.0,
        EventType.DIPLOMACY: -2.0,
    },
}

_FOUNDING_OPENING_NARRATIVE_BONUS = 25.0


@dataclass(frozen=True)
class ChronicleBudget:
    max_events: int = 10
    max_fact_chars: int = 1800
    max_memories: int = 30
    max_memories_per_agent: int = 3
    max_daily_words: int = 400
    max_journal_entries: int = 6
    max_journal_words: int = 70
    llm_max_paragraphs: int = 4
    llm_min_priority_score: float = 55.0


@dataclass(frozen=True)
class PrioritizedEvent:
    event: Event
    score: float
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class AgentJournalEntry:
    agent_id: uuid.UUID
    agent_name: str
    text: str
    linked_event_id: uuid.UUID | None


@dataclass(frozen=True)
class ChroniclePipelineResult:
    daily_chronicle: str
    journal_entries: tuple[AgentJournalEntry, ...]
    selected_event_ids: tuple[uuid.UUID, ...]
    used_fallback: bool
    prompt_tokens: int
    completion_tokens: int
    model_deployment: str | None
    generation_mode: str
    style: ChronicleStyle
    locale: str
    scoring_trace: tuple[PrioritizedEvent, ...]
    what_changed: str | None = None
    who_changed: str | None = None
    why_it_matters: str | None = None
    what_happens_next: str | None = None
    future_pressure: str | None = None
    unresolved_question: str | None = None
    selected_memory_ids: tuple[uuid.UUID, ...] = ()


@dataclass(frozen=True)
class MemorySignal:
    agent_id: uuid.UUID
    event_id: uuid.UUID | None
    summary: str
    importance: float
    emotional_weight: float
    memory_type: str
    memory_id: uuid.UUID | None = None
    created_at: datetime | None = None


@dataclass(frozen=True)
class RelationshipSignal:
    agent_id: uuid.UUID
    target_agent_id: uuid.UUID
    score: int
    relationship_type: str
    previous_type: str | None
    last_event_id: uuid.UUID | None


@dataclass(frozen=True)
class SectEvolutionSignal:
    dominant_masteries: tuple[SectMasteryKind, ...] = ()
    composite_identity: str | None = None
    stage: SectEvolutionStage = SectEvolutionStage.LATENT
    identity_name: str | None = None
    identity_kind: str | None = None
    tradition_score: float = 0.0


@dataclass(frozen=True)
class SectEvolutionDiscoverySignal:
    summary: str
    stage: SectEvolutionStage
    discovery_type: str
    prior_stage: SectEvolutionStage | None = None
    is_drift: bool = False
    mastery: str | None = None
    composite_identity: str | None = None
    identity_name: str | None = None
    mastery_tier: MasteryEvolutionTier = MasteryEvolutionTier.INDIVIDUAL
    prior_mastery_tier: MasteryEvolutionTier | None = None
    occurred_at: datetime | None = None
    simulation_date: date | None = None
    stream_version: int | None = None


@dataclass
class ChroniclePipeline:
    """Narrative pipeline balancing deterministic selection quality and cost safety."""

    budget: ChronicleBudget = field(default_factory=ChronicleBudget)
    default_style: ChronicleStyle = ChronicleStyle.CLASSICAL
    default_locale: str = "en-US"

    async def generate(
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
        sect_evolution: SectEvolutionSignal | SectIdentitySummary | object | None = None,
        regional_influence: Sequence[RegionalInfluenceMap] | None = None,
        sect_id: uuid.UUID | None = None,
        voice: VoiceDirective | None = None,
    ) -> ChroniclePipelineResult:
        evolution_signal = self._normalize_sect_evolution(sect_evolution)
        candidate_memories = self._select_memories(memories, events=events)
        prioritized = self._prioritize_events(
            events=events,
            memories=candidate_memories,
            relationships=relationships,
            sect_specialization=sect_specialization,
        )
        selected = self._fit_budget(prioritized)
        selected_participant_ids = {
            participant.agent_id for item in selected for participant in item.event.participants
        }
        selected_memories = self._select_memories(
            candidate_memories,
            events=[item.event for item in selected],
            agent_ids=selected_participant_ids,
        )
        selected_discoveries = self._selected_sect_evolution_discoveries(
            [item.event for item in selected]
        )
        selected_events = [item.event for item in selected]
        selected_event_ids = {event.id for event in selected_events}
        selected_relationships = [
            relationship
            for relationship in self._normalize_relationships(relationships)
            if relationship.last_event_id in selected_event_ids
        ]
        memory_facts = self._build_memory_facts(
            selected_memories,
            agent_names=agent_names,
        )

        (
            what_changed,
            who_changed,
            why_it_matters,
            what_happens_next,
            future_pressure,
            unresolved_question,
        ) = self._derive_daily_hooks(
            events=[item.event for item in selected] if selected else events,
            memories=selected_memories,
            relationships=relationships,
            agent_names=agent_names,
            sect_evolution=evolution_signal,
            regional_influence=regional_influence,
        )

        used_fallback = False
        prompt_tokens = 0
        completion_tokens = 0
        model_deployment: str | None = None
        generation_mode = "deterministic_disabled"
        effective_locale = locale or self.default_locale
        effective_culture = culture_slug or "eastern_realm"
        if allow_llm and selected and self._llm_is_warranted(selected):
            try:
                llm_result = await self._generate_with_llm(
                    events=selected_events,
                    participant_names_by_event=participant_names_by_event or {},
                    memory_facts=memory_facts,
                    style=style or self.default_style,
                    locale=effective_locale,
                    voice=voice,
                )
                if not llm_result.narrative or not llm_result.narrative.strip():
                    raise StorytellerError("Azure OpenAI returned empty chronicle content.")
                daily = self._truncate_words(llm_result.narrative, self.budget.max_daily_words)
                prompt_tokens = llm_result.prompt_tokens
                completion_tokens = llm_result.completion_tokens
                model_deployment = llm_result.model_deployment
                generation_mode = "llm"
            except (StorytellerError, IndexError, TypeError, ValueError):
                used_fallback = True
                generation_mode = "deterministic_failure"
                daily = self._render_fallback_daily(
                    [item.event for item in selected],
                    agent_names,
                    culture_slug=effective_culture,
                    locale=effective_locale,
                    future_pressure=future_pressure,
                )
        else:
            used_fallback = True
            generation_mode = (
                "deterministic_disabled"
                if not allow_llm or not selected
                else "deterministic_low_value"
            )
            daily = self._render_fallback_daily(
                [item.event for item in selected],
                agent_names,
                culture_slug=effective_culture,
                locale=effective_locale,
                future_pressure=future_pressure,
            )
        if generation_mode == "llm":
            grounding = enforce_grounding(
                daily,
                FactSet.from_chronicle_inputs(
                    events=selected_events,
                    agent_names=agent_names,
                    relationships=selected_relationships,
                    memories=memory_facts,
                    allowed_terms=_voice_terms(voice),
                    flavor_words=voice.lexicon if voice else (),
                    participant_names_by_event=participant_names_by_event,
                    locale=effective_locale,
                ),
                lambda: self._render_fallback_daily(
                    [item.event for item in selected],
                    agent_names,
                    culture_slug=effective_culture,
                    locale=effective_locale,
                    future_pressure=future_pressure,
                ),
            )
            if grounding.used_fallback:
                used_fallback = True
                generation_mode = "deterministic_ungrounded"
                daily = grounding.text
                _logger.warning("chronicle_ungrounded kinds=%s", ",".join(grounding.report.kinds()))
        daily = self._deduplicate_repeated_paragraphs(daily)
        daily = self._apply_sect_evolution_overlay(daily, evolution_signal, selected_discoveries)
        daily = self._apply_regional_influence_overlay(daily, sect_id, regional_influence)

        journals = self._build_agent_journals(
            events=[item.event for item in selected],
            memories=selected_memories,
            relationships=relationships,
            agent_names=agent_names,
            sect_evolution=evolution_signal,
            selected_discoveries=selected_discoveries,
            sect_id=sect_id,
            regional_influence=regional_influence,
        )
        return ChroniclePipelineResult(
            daily_chronicle=daily,
            journal_entries=tuple(journals),
            selected_event_ids=tuple(item.event.id for item in selected),
            used_fallback=used_fallback,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            model_deployment=model_deployment,
            generation_mode=generation_mode,
            style=style or self.default_style,
            locale=locale or self.default_locale,
            scoring_trace=tuple(prioritized),
            what_changed=what_changed,
            who_changed=who_changed,
            why_it_matters=why_it_matters,
            what_happens_next=what_happens_next,
            future_pressure=future_pressure,
            unresolved_question=unresolved_question,
            selected_memory_ids=tuple(
                memory.memory_id for memory in selected_memories if memory.memory_id is not None
            ),
        )

    def _prioritize_events(
        self,
        *,
        events: Sequence[Event],
        memories: Sequence[MemorySignal | object],
        relationships: Sequence[RelationshipSignal | object],
        sect_specialization: SectSpecialization | str | None = None,
    ) -> list[PrioritizedEvent]:
        normalized_memories = self._normalize_memories(memories)
        normalized_relationships = self._normalize_relationships(relationships)

        memories_by_event: dict[uuid.UUID, list[MemorySignal]] = {}
        for memory in normalized_memories:
            if memory.event_id is None:
                continue
            memories_by_event.setdefault(memory.event_id, []).append(memory)

        relationships_by_event: dict[uuid.UUID, list[RelationshipSignal]] = {}
        for relationship in normalized_relationships:
            if relationship.last_event_id is None:
                continue
            relationships_by_event.setdefault(relationship.last_event_id, []).append(relationship)

        prioritized: list[PrioritizedEvent] = []
        for event in events:
            reasons: list[str] = []
            score = round(max(0.0, min(1.0, event.severity)) * 100.0, 3)
            reasons.append(f"severity={event.severity:.2f}")

            weight = _EVENT_TYPE_WEIGHT.get(event.event_type, 0)
            score += weight
            reasons.append(f"event_type_weight={weight}")

            memory_bonus = self._memory_bonus(memories_by_event.get(event.id, []))
            score += memory_bonus
            reasons.append(f"memory_bonus={memory_bonus:.2f}")

            relationship_bonus = self._relationship_bonus(relationships_by_event.get(event.id, []))
            score += relationship_bonus
            reasons.append(f"relationship_bonus={relationship_bonus:.2f}")

            discovery_bonus = self._sect_evolution_discovery_bonus(event)
            score += discovery_bonus
            reasons.append(f"sect_evolution_discovery_bonus={discovery_bonus:.2f}")

            feud_bonus = self._feud_resolution_bonus(event)
            score += feud_bonus
            reasons.append(f"feud_resolution_bonus={feud_bonus:.2f}")

            specialization_bonus = self._specialization_bonus(event.event_type, sect_specialization)
            score += specialization_bonus
            reasons.append(f"specialization_bonus={specialization_bonus:.2f}")

            participant_bonus = min(len(event.participants), 5) * 1.5
            score += participant_bonus
            reasons.append(f"participant_bonus={participant_bonus:.2f}")

            founding_opening_bonus = self._founding_opening_bonus(event)
            score += founding_opening_bonus
            reasons.append(f"founding_opening_bonus={founding_opening_bonus:.2f}")

            prioritized.append(
                PrioritizedEvent(event=event, score=round(score, 3), reasons=tuple(reasons))
            )

        prioritized.sort(
            key=lambda item: (
                -item.score,
                *_event_chronology_key(item.event),
            )
        )
        return prioritized

    def _select_memories(
        self,
        memories: Sequence[MemorySignal | object],
        *,
        events: Sequence[Event],
        agent_ids: set[uuid.UUID] | None = None,
    ) -> list[MemorySignal]:
        """Select a bounded, stable set of memories relevant to this day's events and cast."""
        if not events or self.budget.max_memories <= 0:
            return []
        event_by_id = {event.id: event for event in events}
        participants = (
            agent_ids
            if agent_ids is not None
            else {participant.agent_id for event in events for participant in event.participants}
        )
        candidates = [
            memory
            for memory in self._normalize_memories(memories)
            if memory.agent_id in participants and memory.event_id in event_by_id
        ]
        candidates.sort(
            key=lambda memory: (
                0 if memory.event_id in event_by_id else 1,
                -event_by_id[memory.event_id].severity if memory.event_id in event_by_id else 0,
                -max(0.0, min(1.0, memory.importance)),
                -abs(max(-1.0, min(1.0, memory.emotional_weight))),
                -self._memory_created_at_timestamp(memory.created_at),
                str(memory.agent_id),
                str(memory.event_id or ""),
                str(memory.memory_id or ""),
                memory.summary,
                memory.memory_type,
            )
        )
        selected: list[MemorySignal] = []
        per_agent: dict[uuid.UUID, int] = {}
        seen: set[tuple[uuid.UUID, uuid.UUID | None, str, uuid.UUID | None]] = set()
        for memory in candidates:
            key = (memory.agent_id, memory.event_id, memory.summary, memory.memory_id)
            if key in seen:
                continue
            if per_agent.get(memory.agent_id, 0) >= self.budget.max_memories_per_agent:
                continue
            selected.append(memory)
            seen.add(key)
            per_agent[memory.agent_id] = per_agent.get(memory.agent_id, 0) + 1
            if len(selected) >= self.budget.max_memories:
                break
        return selected

    @staticmethod
    def _memory_created_at_timestamp(value: datetime | None) -> float:
        if value is None:
            return float("-inf")
        normalized = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        return normalized.timestamp()

    @staticmethod
    def _founding_opening_bonus(event: Event) -> float:
        """Make the authored opening and first player response chronicle-worthy."""
        context = event.context if isinstance(event.context, dict) else {}
        is_first_founding_beat = (
            context.get("system") == "founding_era"
            and context.get("chapter") == 1
            and context.get("resolution_mode") in {"founding_scene", "immediate"}
        )
        return _FOUNDING_OPENING_NARRATIVE_BONUS if is_first_founding_beat else 0.0

    def _fit_budget(self, prioritized: Sequence[PrioritizedEvent]) -> list[PrioritizedEvent]:
        selected: list[PrioritizedEvent] = []
        used_chars = 0
        remaining = list(prioritized)
        selected_types: set[EventType] = set()
        selected_participants: set[uuid.UUID] = set()
        while remaining and len(selected) < self.budget.max_events:
            fitting: list[tuple[float, float, int, int, str, PrioritizedEvent, int]] = []
            for item in remaining:
                fact_size = len(self._fact_line(item.event))
                projected = used_chars + fact_size
                if projected > self.budget.max_fact_chars:
                    continue
                new_participants = {
                    participant.agent_id for participant in item.event.participants
                } - selected_participants
                coverage_bonus = (
                    3.0 if item.event.event_type not in selected_types else 0.0
                ) + min(3, len(new_participants)) * 2.0
                fitting.append(
                    (
                        item.score + coverage_bonus,
                        item.score,
                        *_event_chronology_key(item.event),
                        item,
                        fact_size,
                    )
                )
            if not fitting:
                if not selected and remaining:
                    item = min(
                        remaining,
                        key=lambda candidate: (
                            len(self._fact_line(candidate.event)),
                            -candidate.score,
                            *_event_chronology_key(candidate.event),
                        ),
                    )
                    selected.append(
                        replace(
                            item,
                            reasons=(*item.reasons, "single_event_preserved_over_budget"),
                        )
                    )
                break
            fitting.sort(
                key=lambda candidate: (
                    -candidate[0],
                    -candidate[1],
                    candidate[2],
                    candidate[3],
                    candidate[4],
                )
            )
            _, _, _, _, _, chosen, fact_size = fitting[0]
            coverage_bonus = max(
                0.0,
                fitting[0][0] - chosen.score,
            )
            reasons = chosen.reasons
            if coverage_bonus:
                reasons = (*reasons, f"selection_coverage_bonus={coverage_bonus:.2f}")
            selected.append(replace(chosen, reasons=reasons))
            used_chars += fact_size
            selected_types.add(chosen.event.event_type)
            selected_participants.update(
                participant.agent_id for participant in chosen.event.participants
            )
            remaining.remove(chosen)
        return selected

    def _llm_is_warranted(self, selected: Sequence[PrioritizedEvent]) -> bool:
        """Use prose synthesis only when the selected facts justify its cost."""
        return max(item.score for item in selected) >= self.budget.llm_min_priority_score

    async def _generate_with_llm(
        self,
        *,
        events: list[Event],
        participant_names_by_event: dict[str, list[str]],
        memory_facts: list[MemoryFactRecord],
        style: ChronicleStyle,
        locale: str,
        voice: VoiceDirective | None = None,
    ) -> ChronicleResult:
        return await generate_daily_chronicle(
            ChronicleRequest(
                events=events,
                participant_names_by_event=participant_names_by_event,
                memory_facts=memory_facts,
                style=style,
                locale=locale,
                max_events=min(self.budget.max_events, len(events) or 1),
                max_paragraphs=self.budget.llm_max_paragraphs,
                voice=voice,
            )
        )

    def _build_memory_facts(
        self,
        memories: Sequence[MemorySignal],
        *,
        agent_names: dict[uuid.UUID, str],
    ) -> list[MemoryFactRecord]:
        facts: list[MemoryFactRecord] = []
        for memory in memories:
            if memory.memory_id is None or memory.event_id is None:
                continue
            agent_name = agent_names.get(memory.agent_id)
            if not agent_name:
                continue
            summary = " ".join(
                memory.summary.replace("\r", " ")
                .replace("\n", " ")
                .replace("|", "/")
                .replace("<", "(")
                .replace(">", ")")
                .split()
            )
            if not summary:
                continue
            summary = self._truncate_words(summary, 24)
            summary = summary.replace("|", "/").replace("<", "(").replace(">", ")")
            if len(summary) > 200:
                summary = summary[:197].rsplit(" ", 1)[0] + "..."
            facts.append(
                MemoryFactRecord(
                    memory_id=memory.memory_id,
                    agent_id=memory.agent_id,
                    agent_name=agent_name,
                    source_event_id=memory.event_id,
                    summary=summary,
                )
            )
        return facts

    def _render_fallback_daily(
        self,
        events: Sequence[Event],
        agent_names: dict[uuid.UUID, str],
        *,
        culture_slug: str = "eastern_realm",
        locale: str = "en-US",
        future_pressure: str | None = None,
    ) -> str:
        if not events:
            return "No events were recorded for this day."

        lines: list[str] = []
        explicit_pressure = {
            value.strip()
            for event in events[: self.budget.max_events]
            if isinstance(event.context, dict)
            for key in ("future_hook", "social_pressure")
            if isinstance((value := event.context.get(key)), str) and value.strip()
        }
        for event in events[: self.budget.max_events]:
            context = event.context if isinstance(event.context, dict) else {}
            summary = next(
                (
                    context[key].strip()
                    for key in ("what_changed", "consequence", "summary", "headline")
                    if (
                        isinstance(context.get(key), str)
                        and context[key].strip()
                        and context[key].strip().casefold() != event.event_type.value.casefold()
                    )
                ),
                None,
            )
            if summary:
                lines.append(summary)
                continue
            actor_names = [
                agent_names.get(participant.agent_id, str(participant.agent_id)[:8])
                for participant in event.participants
            ]
            actor_text = ", ".join(actor_names) if actor_names else "Participants were not recorded"
            lines.append(
                f"{actor_text}: {event.event_type.value} recorded (severity {event.severity:.2f})."
            )

        if future_pressure and future_pressure in explicit_pressure:
            lines.append(f"Unresolved pressure: {future_pressure}")
        return self._truncate_words(" ".join(lines), self.budget.max_daily_words)

    def _derive_daily_hooks(
        self,
        *,
        events: Sequence[Event],
        memories: Sequence[MemorySignal | object],
        relationships: Sequence[RelationshipSignal | object],
        agent_names: dict[uuid.UUID, str],
        sect_evolution: SectEvolutionSignal | None = None,
        regional_influence: Sequence[RegionalInfluenceMap] | None = None,
    ) -> tuple[str, str, str, str, str, str]:
        "Derive deterministic structured facts and forward-looking anticipation hooks for the day."
        primary_event = events[0] if events else None
        ctx = (
            primary_event.context
            if primary_event and isinstance(primary_event.context, dict)
            else {}
        )

        # 1. Who changed
        if primary_event and primary_event.participants:
            actor_names = [
                agent_names.get(p.agent_id, str(p.agent_id)[:8]) for p in primary_event.participants
            ]
            who_changed = ", ".join(actor_names) if actor_names else "The founding disciples"
        elif isinstance(ctx.get("who_changed"), str) and ctx.get("who_changed"):
            who_changed = str(ctx.get("who_changed"))
        elif isinstance(ctx.get("who_noticed"), str) and ctx.get("who_noticed"):
            who_changed = str(ctx.get("who_noticed"))
        else:
            who_changed = "No participant is recorded"

        # 2. What changed
        if isinstance(ctx.get("what_changed"), str) and ctx.get("what_changed"):
            what_changed = str(ctx.get("what_changed"))
        elif isinstance(ctx.get("summary"), str) and ctx.get("summary"):
            what_changed = str(ctx.get("summary"))
        elif isinstance(ctx.get("consequence"), str) and ctx.get("consequence"):
            what_changed = str(ctx.get("consequence"))
        elif primary_event is not None:
            what_changed = (
                f"A {primary_event.event_type.value.replace('_', ' ')} event was recorded."
            )
        else:
            what_changed = "No event was recorded for this day."

        # 3. Why it matters
        if isinstance(ctx.get("why_it_matters"), str) and ctx.get("why_it_matters"):
            why_it_matters = str(ctx.get("why_it_matters"))
        elif isinstance(ctx.get("tension"), str) and ctx.get("tension"):
            why_it_matters = str(ctx.get("tension"))
        else:
            why_it_matters = "No consequence explanation is recorded."

        # 4. Future pressure must have been explicitly recorded with the event.
        if isinstance(ctx.get("future_hook"), str) and ctx.get("future_hook"):
            future_pressure = str(ctx.get("future_hook"))
        elif isinstance(ctx.get("social_pressure"), str) and ctx.get("social_pressure"):
            future_pressure = str(ctx.get("social_pressure"))
        else:
            future_pressure = ""

        # 5. What happens next
        if isinstance(ctx.get("what_happens_next"), str) and ctx.get("what_happens_next"):
            what_happens_next = str(ctx.get("what_happens_next"))
        else:
            what_happens_next = "No next step is recorded."

        # 6. Unresolved question
        if isinstance(ctx.get("next_question"), str) and ctx.get("next_question"):
            unresolved_question = str(ctx.get("next_question"))
        else:
            unresolved_question = "No unresolved question is recorded."

        return (
            what_changed,
            who_changed,
            why_it_matters,
            what_happens_next,
            future_pressure,
            unresolved_question,
        )

    def _build_agent_journals(
        self,
        *,
        events: Sequence[Event],
        memories: Sequence[MemorySignal | object],
        relationships: Sequence[RelationshipSignal | object],
        agent_names: dict[uuid.UUID, str],
        sect_evolution: SectEvolutionSignal | None = None,
        selected_discoveries: Sequence[SectEvolutionDiscoverySignal] = (),
        sect_id: uuid.UUID | None = None,
        regional_influence: Sequence[RegionalInfluenceMap] | None = None,
    ) -> list[AgentJournalEntry]:
        normalized_memories = self._normalize_memories(memories)
        normalized_relationships = self._normalize_relationships(relationships)

        memory_by_agent: dict[uuid.UUID, list[MemorySignal]] = {}
        for memory in normalized_memories:
            memory_by_agent.setdefault(memory.agent_id, []).append(memory)

        relationship_by_agent: dict[uuid.UUID, list[RelationshipSignal]] = {}
        selected_event_ids = {event.id for event in events}
        for relationship in normalized_relationships:
            if relationship.last_event_id not in selected_event_ids:
                continue
            relationship_by_agent.setdefault(relationship.agent_id, []).append(relationship)

        event_involvement: dict[uuid.UUID, Event] = {}
        for selected_event in sorted(
            events,
            key=lambda item: (
                -item.severity,
                item.simulation_date.toordinal() if item.simulation_date else 99_999_999,
                item.stream_version if item.stream_version is not None else 2**31,
                str(item.id),
            ),
        ):
            for participant in selected_event.participants:
                event_involvement.setdefault(participant.agent_id, selected_event)

        scored_agents: list[tuple[uuid.UUID, float]] = []
        candidate_agents = set(event_involvement.keys()) | set(memory_by_agent.keys())
        for agent_id in candidate_agents:
            score = 0.0
            if agent_id in event_involvement:
                score += max(0.0, min(1.0, event_involvement[agent_id].severity)) * 50.0
            score += sum(
                max(0.0, min(1.0, memory.importance)) * 20.0
                for memory in memory_by_agent.get(agent_id, [])[:3]
            )
            score += sum(
                abs(rel.score) * 0.15 for rel in relationship_by_agent.get(agent_id, [])[:3]
            )
            scored_agents.append((agent_id, round(score, 3)))

        scored_agents.sort(key=lambda item: (-item[1], str(item[0])))

        journals: list[AgentJournalEntry] = []
        for agent_id, _ in scored_agents[: self.budget.max_journal_entries]:
            event = event_involvement.get(agent_id)
            strongest_memory = self._strongest_memory(memory_by_agent.get(agent_id, []))
            strongest_relationship = self._strongest_relationship(
                relationship_by_agent.get(agent_id, [])
            )
            agent_name = agent_names.get(agent_id, f"Agent-{str(agent_id)[:8]}")

            clauses = [f"{agent_name}'s recorded note:"]
            if event is not None:
                if (
                    isinstance(event.context, dict)
                    and event.context.get("system") == "rival_sect_feud"
                ):
                    outcome = event.context.get("outcome", "feud")
                    rival = event.context.get("rival_sect_name", "the rival sect")
                    if outcome == "public_win":
                        clauses.append(
                            f"They celebrated the sect's decisive "
                            f"victory over {rival} in the public feud."
                        )
                    elif outcome == "public_loss":
                        clauses.append(
                            f"They bore the bitter shame of defeat "
                            f"against {rival}, vowing future reckoning."
                        )
                    elif outcome == "truce":
                        clauses.append(
                            f"They noted the fragile truce struck with {rival} under watchful eyes."
                        )
                    else:
                        clauses.append(f"They braced for the deepening feud with {rival}.")
                else:
                    clauses.append(
                        f"They recorded the {event.event_type.value.replace('_', ' ')} "
                        f"in the canonical record."
                    )
            if strongest_memory is not None:
                clauses.append(
                    f"A {strongest_memory.memory_type} memory "
                    f"returned: {strongest_memory.summary[:90]}."
                )
            if strongest_relationship is not None:
                target_name = agent_names.get(
                    strongest_relationship.target_agent_id,
                    str(strongest_relationship.target_agent_id)[:8],
                )
                clauses.append(
                    f"Their recorded {strongest_relationship.relationship_type} bond "
                    f"with {target_name} stands at {strongest_relationship.score}."
                )
            evolution_clause = self._journal_evolution_clause(sect_evolution, selected_discoveries)
            if evolution_clause is not None:
                clauses.append(evolution_clause)
            regional_clause = self._journal_regional_clause(sect_id, regional_influence)
            if regional_clause is not None:
                clauses.append(regional_clause)
            entry = self._truncate_words(" ".join(clauses), self.budget.max_journal_words)
            journals.append(
                AgentJournalEntry(
                    agent_id=agent_id,
                    agent_name=agent_name,
                    text=entry,
                    linked_event_id=event.id if event is not None else None,
                )
            )
        return journals

    def _apply_regional_influence_overlay(
        self,
        narrative: str,
        sect_id: uuid.UUID | None,
        regional_influences: Sequence[RegionalInfluenceMap] | None,
    ) -> str:
        if not regional_influences or sect_id is None:
            return self._truncate_words(narrative, self.budget.max_daily_words)
        dominant_landmarks = [
            m.landmark_name for m in regional_influences if m.dominant_sect_id == sect_id
        ]
        if dominant_landmarks:
            clause = (
                f"Across the provinces, the sect's authority holds "
                f"undisputed sway over {', '.join(dominant_landmarks)}."
            )
            return self._truncate_words(f"{narrative} {clause}", self.budget.max_daily_words)
        return self._truncate_words(narrative, self.budget.max_daily_words)

    def _journal_regional_clause(
        self,
        sect_id: uuid.UUID | None,
        regional_influences: Sequence[RegionalInfluenceMap] | None,
    ) -> str | None:
        if not regional_influences or sect_id is None:
            return None
        dominant_landmarks = [
            m.landmark_name for m in regional_influences if m.dominant_sect_id == sect_id
        ]
        if dominant_landmarks:
            return f"They note the sect's banner standing supreme over {dominant_landmarks[0]}."
        return None

    def _apply_sect_evolution_overlay(
        self,
        narrative: str,
        sect_evolution: SectEvolutionSignal | None,
        selected_discoveries: Sequence[SectEvolutionDiscoverySignal],
    ) -> str:
        clause = self._sect_evolution_clause(sect_evolution, selected_discoveries)
        if clause is None:
            return self._truncate_words(narrative, self.budget.max_daily_words)
        return self._truncate_words(f"{narrative} {clause}", self.budget.max_daily_words)

    def _sect_evolution_clause(
        self,
        sect_evolution: SectEvolutionSignal | None,
        selected_discoveries: Sequence[SectEvolutionDiscoverySignal],
    ) -> str | None:
        if selected_discoveries:
            primary = selected_discoveries[0]
            if primary.summary:
                return primary.summary
        if sect_evolution is None:
            return None
        masteries = [
            self._mastery_label(mastery) for mastery in sect_evolution.dominant_masteries[:2]
        ]
        if sect_evolution.identity_name and sect_evolution.stage in {
            SectEvolutionStage.DISCOVERED,
            SectEvolutionStage.ESTABLISHED,
        }:
            return (
                f"Chroniclers now openly name the sect {sect_evolution.identity_name}, "
                f"after repeated evidence of {' and '.join(masteries)} traditions."
            )
        if sect_evolution.composite_identity and sect_evolution.stage in {
            SectEvolutionStage.DISCOVERED,
            SectEvolutionStage.ESTABLISHED,
        }:
            return (
                f"Chroniclers now openly name the sect {sect_evolution.composite_identity}, "
                f"after repeated evidence of {' and '.join(masteries)} traditions."
            )
        if (
            sect_evolution.composite_identity
            and sect_evolution.stage == SectEvolutionStage.STRONG
            and len(masteries) >= 2
        ):
            return (
                f"Chroniclers increasingly note a composite identity forming around "
                f"{' and '.join(masteries)} traditions."
            )
        if (
            sect_evolution.stage in {SectEvolutionStage.DISCOVERED, SectEvolutionStage.ESTABLISHED}
            and masteries
        ):
            return f"The sect is now plainly known for its {masteries[0]} tradition."
        if sect_evolution.stage == SectEvolutionStage.STRONG and masteries:
            return f"A strong {masteries[0]} pattern now threads through the sect's public record."
        if sect_evolution.stage == SectEvolutionStage.RISING and masteries:
            return f"A rising {masteries[0]} tendency can be read in the sect's recent record."
        return None

    def _journal_evolution_clause(
        self,
        sect_evolution: SectEvolutionSignal | None,
        selected_discoveries: Sequence[SectEvolutionDiscoverySignal],
    ) -> str | None:
        if selected_discoveries:
            primary = selected_discoveries[0]
            if primary.discovery_type in {"mastery_path", "mastery_path_drift"} and primary.summary:
                return primary.summary
            if primary.is_drift and primary.identity_name is not None:
                return f"They record the sect drifting away from {primary.identity_name}."
            if primary.identity_name is not None:
                return f"They record the sect being publicly named {primary.identity_name}."
            if primary.is_drift and primary.composite_identity is not None:
                return f"They record the sect drifting away from {primary.composite_identity}."
            if primary.is_drift and primary.mastery is not None:
                return (
                    f"They record the sect's {primary.mastery} "
                    f"tradition receding from public notice."
                )
            if primary.composite_identity is not None:
                return f"They record the sect being publicly named {primary.composite_identity}."
            if primary.mastery is not None:
                return f"They record the sect's {primary.mastery} tradition being named openly."
        if sect_evolution is None:
            return None
        masteries = [
            self._mastery_label(mastery) for mastery in sect_evolution.dominant_masteries[:2]
        ]
        if sect_evolution.composite_identity and sect_evolution.stage in {
            SectEvolutionStage.DISCOVERED,
            SectEvolutionStage.ESTABLISHED,
        }:
            return f"Whispers now call the sect {sect_evolution.composite_identity}."
        if (
            sect_evolution.composite_identity
            and sect_evolution.stage == SectEvolutionStage.STRONG
            and len(masteries) >= 2
        ):
            return f"They sense {masteries[0]} and {masteries[1]} reinforcing one another."
        if masteries and sect_evolution.stage in {
            SectEvolutionStage.RISING,
            SectEvolutionStage.STRONG,
            SectEvolutionStage.DISCOVERED,
            SectEvolutionStage.ESTABLISHED,
        }:
            return f"They note the sect leaning toward a {masteries[0]} tradition."
        return None

    def _normalize_sect_evolution(
        self,
        sect_evolution: SectEvolutionSignal | SectIdentitySummary | object | None,
    ) -> SectEvolutionSignal | None:
        if sect_evolution is None:
            return None
        if isinstance(sect_evolution, SectEvolutionSignal):
            return sect_evolution
        dominant_raw = getattr(sect_evolution, "dominant_masteries", ())
        if isinstance(sect_evolution, SectIdentitySummary):
            dominant_raw = sect_evolution.dominant_masteries
            composite_identity = sect_evolution.composite_identity
            stage = sect_evolution.stage
            identity_name = sect_evolution.identity_name
            identity_kind = (
                sect_evolution.identity_kind.value
                if sect_evolution.identity_kind is not None
                else None
            )
            tradition_score = sect_evolution.tradition_score
        else:
            composite_identity = getattr(sect_evolution, "composite_identity", None)
            stage = getattr(sect_evolution, "stage", SectEvolutionStage.LATENT)
            identity_name = getattr(sect_evolution, "identity_name", None)
            identity_kind = getattr(sect_evolution, "identity_kind", None)
            tradition_score = float(getattr(sect_evolution, "tradition_score", 0.0) or 0.0)
        dominant_masteries: list[SectMasteryKind] = []
        for item in dominant_raw:
            try:
                dominant_masteries.append(
                    item if isinstance(item, SectMasteryKind) else SectMasteryKind(item)
                )
            except (TypeError, ValueError):
                continue
        try:
            normalized_stage = (
                stage if isinstance(stage, SectEvolutionStage) else SectEvolutionStage(stage)
            )
        except (TypeError, ValueError):
            normalized_stage = SectEvolutionStage.LATENT
        return SectEvolutionSignal(
            dominant_masteries=tuple(dominant_masteries),
            composite_identity=composite_identity if isinstance(composite_identity, str) else None,
            stage=normalized_stage,
            identity_name=identity_name if isinstance(identity_name, str) else None,
            identity_kind=identity_kind if isinstance(identity_kind, str) else None,
            tradition_score=tradition_score,
        )

    def _mastery_label(self, mastery: SectMasteryKind) -> str:
        labels = {
            SectMasteryKind.SWORD: "sword",
            SectMasteryKind.FIRE: "fire",
            SectMasteryKind.BEAST: "beast",
            SectMasteryKind.SHADOW: "shadow",
            SectMasteryKind.SCHOLAR: "scholarly",
            SectMasteryKind.DIPLOMACY: "diplomatic",
            SectMasteryKind.ALCHEMY: "alchemical",
            SectMasteryKind.DEFENSE: "defensive",
        }
        return labels.get(mastery, mastery.value.replace("_", " "))

    def _sect_evolution_discovery_bonus(self, event: Event) -> float:
        discovery = self._sect_evolution_discovery_from_event(event)
        if discovery is None:
            return 0.0
        if discovery.stage == SectEvolutionStage.ESTABLISHED:
            return 22.0
        if discovery.stage == SectEvolutionStage.DISCOVERED:
            return 18.0
        return 10.0

    def _feud_resolution_bonus(self, event: Event) -> float:
        if not isinstance(event.context, dict):
            return 0.0
        if event.context.get("system") == "rival_sect_feud":
            outcome = event.context.get("outcome")
            if outcome == "public_win":
                return 20.0
            if outcome == "public_loss":
                return 18.0
            if outcome == "truce":
                return 14.0
            return 12.0
        return 0.0

    def _selected_sect_evolution_discoveries(
        self,
        events: Sequence[Event],
    ) -> list[SectEvolutionDiscoverySignal]:
        discoveries: list[SectEvolutionDiscoverySignal] = []
        for event in events:
            discovery = self._sect_evolution_discovery_from_event(event)
            if discovery is not None:
                discoveries.append(discovery)
        discoveries.sort(
            key=lambda item: (
                -self._evolution_stage_rank(item.stage),
                item.simulation_date.toordinal()
                if item.simulation_date is not None
                else date.max.toordinal(),
                item.stream_version if item.stream_version is not None else 2**31,
                item.summary,
            )
        )
        return discoveries

    def _sect_evolution_discovery_from_event(
        self, event: Event
    ) -> SectEvolutionDiscoverySignal | None:
        if event.event_type is not EventType.DISCOVERY:
            return None
        if not isinstance(event.context, dict):
            return None
        if event.context.get("system") != "sect_evolution":
            return None
        summary = event.context.get("summary")
        stage = event.context.get("stage")
        parsed_stage = self._parse_evolution_stage(stage) or SectEvolutionStage.LATENT
        return SectEvolutionDiscoverySignal(
            summary=str(summary) if isinstance(summary, str) else "",
            stage=parsed_stage,
            discovery_type=str(event.context.get("discovery_type", "discovery")),
            prior_stage=self._parse_evolution_stage(event.context.get("prior_stage")),
            is_drift=bool(event.context.get("is_drift", False)),
            mastery=event.context.get("mastery")
            if isinstance(event.context.get("mastery"), str)
            else None,
            composite_identity=(
                event.context.get("composite_identity")
                if isinstance(event.context.get("composite_identity"), str)
                else None
            ),
            identity_name=(
                event.context.get("identity_name")
                if isinstance(event.context.get("identity_name"), str)
                else None
            ),
            mastery_tier=self._parse_mastery_tier(event.context.get("mastery_tier")),
            prior_mastery_tier=self._parse_optional_mastery_tier(
                event.context.get("prior_mastery_tier")
            ),
            occurred_at=event.occurred_at,
            simulation_date=event.simulation_date,
            stream_version=event.stream_version,
        )

    def _parse_mastery_tier(self, value: object) -> MasteryEvolutionTier:
        if not isinstance(value, str):
            return MasteryEvolutionTier.INDIVIDUAL
        try:
            return MasteryEvolutionTier(value)
        except (TypeError, ValueError):
            return MasteryEvolutionTier.INDIVIDUAL

    def _parse_optional_mastery_tier(self, value: object) -> MasteryEvolutionTier | None:
        if not isinstance(value, str):
            return None
        try:
            return MasteryEvolutionTier(value)
        except (TypeError, ValueError):
            return None

    def _evolution_stage_rank(self, stage: SectEvolutionStage) -> int:
        ranks = {
            SectEvolutionStage.LATENT: 0,
            SectEvolutionStage.RISING: 1,
            SectEvolutionStage.STRONG: 2,
            SectEvolutionStage.DISCOVERED: 3,
            SectEvolutionStage.ESTABLISHED: 4,
        }
        return ranks[stage]

    def _parse_evolution_stage(self, value: object) -> SectEvolutionStage | None:
        if not isinstance(value, str):
            return None
        try:
            return SectEvolutionStage(value)
        except (TypeError, ValueError):
            return None

    def _memory_bonus(self, memories: Sequence[MemorySignal]) -> float:
        # Important and emotionally charged memories increase narrative value.
        bonus = 0.0
        for memory in sorted(memories, key=self._memory_rank_key)[:4]:
            importance = max(0.0, min(1.0, memory.importance))
            emotion = abs(max(-1.0, min(1.0, memory.emotional_weight)))
            bonus += (importance * 7.0) + (emotion * 3.0)
        return round(min(bonus, 20.0), 3)

    def _relationship_bonus(self, relationships: Sequence[RelationshipSignal]) -> float:
        bonus = 0.0
        for rel in relationships[:4]:
            intensity = min(abs(rel.score), 100) / 100.0
            bonus += intensity * 6.0
            if rel.previous_type is not None and rel.previous_type != rel.relationship_type:
                bonus += 2.5
        return round(min(bonus, 18.0), 3)

    @staticmethod
    def _specialization_bonus(
        event_type: EventType,
        specialization: SectSpecialization | str | None,
    ) -> float:
        if specialization is None:
            return 0.0
        if isinstance(specialization, str):
            try:
                specialization = SectSpecialization(specialization)
            except ValueError:
                return 0.0
        return float(_SPECIALIZATION_EVENT_BONUS.get(specialization, {}).get(event_type, 0.0))

    def _strongest_memory(self, memories: Sequence[MemorySignal]) -> MemorySignal | None:
        if not memories:
            return None
        return min(memories, key=self._memory_rank_key)

    @staticmethod
    def _memory_rank_key(memory: MemorySignal) -> tuple[float, float, str, str, str]:
        return (
            -max(0.0, min(1.0, memory.importance)),
            -abs(max(-1.0, min(1.0, memory.emotional_weight))),
            str(memory.event_id or ""),
            str(memory.memory_id or ""),
            memory.summary,
        )

    def _strongest_relationship(
        self, relationships: Sequence[RelationshipSignal]
    ) -> RelationshipSignal | None:
        if not relationships:
            return None
        return max(
            relationships,
            key=lambda rel: (
                abs(rel.score),
                str(rel.target_agent_id),
                str(rel.last_event_id or ""),
            ),
        )

    def _fact_line(self, event: Event) -> str:
        context_keys = sorted(
            key for key in event.context if key != "research_focus"
        )
        return (
            f"{event.simulation_date.isoformat() if event.simulation_date else 'date_unknown'}|"
            f"{event.stream_version if event.stream_version is not None else 'sequence_unknown'}|"
            f"{event.event_type}|{event.severity:.2f}|"
            f"participants={len(event.participants)}|context={context_keys}"
        )

    def _truncate_words(self, text: str, max_words: int) -> str:
        words = text.split()
        if len(words) <= max_words:
            return text.strip()
        return " ".join(words[:max_words]).strip() + "..."

    @staticmethod
    def _deduplicate_repeated_paragraphs(text: str) -> str:
        paragraphs: list[str] = []
        seen: set[str] = set()
        for paragraph in text.splitlines():
            normalized = " ".join(paragraph.split()).casefold()
            if not normalized:
                if paragraphs and paragraphs[-1] != "":
                    paragraphs.append("")
                continue
            if normalized in seen:
                continue
            seen.add(normalized)
            paragraphs.append(paragraph.strip())
        while paragraphs and not paragraphs[-1]:
            paragraphs.pop()
        return "\n".join(paragraphs)

    def _normalize_memories(self, memories: Sequence[MemorySignal | object]) -> list[MemorySignal]:
        normalized: list[MemorySignal] = []
        for memory in memories:
            if isinstance(memory, MemorySignal):
                normalized.append(memory)
                continue
            agent_id = getattr(memory, "agent_id", None)
            if not isinstance(agent_id, uuid.UUID):
                continue
            normalized.append(
                MemorySignal(
                    agent_id=agent_id,
                    event_id=getattr(memory, "event_id", None),
                    summary=str(getattr(memory, "summary", "")),
                    importance=float(getattr(memory, "importance", 0.0)),
                    emotional_weight=float(getattr(memory, "emotional_weight", 0.0)),
                    memory_type=str(getattr(memory, "memory_type", "memory")),
                    memory_id=getattr(memory, "memory_id", getattr(memory, "id", None)),
                    created_at=getattr(memory, "created_at", getattr(memory, "timestamp", None)),
                )
            )
        return normalized

    def _normalize_relationships(
        self,
        relationships: Sequence[RelationshipSignal | object],
    ) -> list[RelationshipSignal]:
        normalized: list[RelationshipSignal] = []
        for relationship in relationships:
            if isinstance(relationship, RelationshipSignal):
                normalized.append(relationship)
                continue
            agent_id = getattr(relationship, "source_agent_id", None) or getattr(
                relationship, "target_agent_id", None
            )
            target_agent_id = getattr(relationship, "target_agent_id", None)
            if not isinstance(agent_id, uuid.UUID) or not isinstance(target_agent_id, uuid.UUID):
                continue
            previous_type = getattr(relationship, "previous_type", None)
            normalized.append(
                RelationshipSignal(
                    agent_id=agent_id,
                    target_agent_id=target_agent_id,
                    score=int(getattr(relationship, "score", 0)),
                    relationship_type=str(getattr(relationship, "relationship_type", "neutral")),
                    previous_type=str(previous_type) if previous_type is not None else None,
                    last_event_id=getattr(relationship, "last_event_id", None),
                )
            )
        return normalized
