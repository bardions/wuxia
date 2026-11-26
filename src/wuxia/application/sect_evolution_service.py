"""Deterministic hidden-affinity scoring for sect evolution."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from typing import Any

from wuxia.domain.agents.memory_hooks import MemoryCategory, MemoryHook
from wuxia.domain.agents.models import GoalType, MemoryType
from wuxia.domain.events.story_chain_rules import StoryChainStep, StoryChainStepKind
from wuxia.domain.sect.evidence import (
    append_evidence,
    evaluate_memory_interpretation,
    extract_event_evidence,
)
from wuxia.domain.sect.models import (
    MasteryEvolutionTier,
    Sect,
    SectEvolutionStage,
    SectIdentityKind,
    SectIdentitySummary,
    SectMasteryKind,
    SectMasteryState,
)

HALL_UNLOCK_THRESHOLD = 100.0
SCHOOL_HISTORY_THRESHOLD = 3
TRADITION_HISTORY_THRESHOLD = 3
PUBLIC_RECOGNITION_EVENTS = frozenset(
    {"festival", "publicity", "parade", "victory", "celebration", "recognition", "court"}
)
HALL_RULES: dict[SectMasteryKind, tuple[str, str, frozenset[str]]] = {
    SectMasteryKind.SWORD: ("sword_hall", "Sword Hall", frozenset({"training", "competition"})),
    SectMasteryKind.SPEAR: ("spear_hall", "Spear Hall", frozenset({"competition", "breakthrough"})),
    SectMasteryKind.BOW: ("bow_hall", "Bow Hall", frozenset({"discovery", "competition"})),
    SectMasteryKind.BLADE: ("blade_hall", "Blade Hall", frozenset({"conflict", "competition"})),
    SectMasteryKind.HAMMER: ("hammer_hall", "Hammer Hall", frozenset({"discovery", "training"})),
    SectMasteryKind.STAFF: ("staff_hall", "Staff Hall", frozenset({"training", "breakthrough"})),
    SectMasteryKind.DAGGER: ("dagger_hall", "Dagger Hall", frozenset({"espionage", "conflict"})),
    SectMasteryKind.FIRE: ("fire_hall", "Fire Hall", frozenset({"breakthrough", "ritual"})),
    SectMasteryKind.WATER: ("water_hall", "Water Hall", frozenset({"ritual", "discovery"})),
    SectMasteryKind.EARTH: ("earth_hall", "Earth Hall", frozenset({"defense", "discovery"})),
    SectMasteryKind.WIND: ("wind_hall", "Wind Hall", frozenset({"discovery", "competition"})),
    SectMasteryKind.LIGHTNING: (
        "lightning_hall",
        "Lightning Hall",
        frozenset({"breakthrough", "ritual"}),
    ),
    SectMasteryKind.ICE: ("ice_hall", "Ice Hall", frozenset({"discovery", "ritual"})),
    SectMasteryKind.WOOD: ("wood_hall", "Wood Hall", frozenset({"discovery", "training"})),
    SectMasteryKind.METAL: ("metal_hall", "Metal Hall", frozenset({"discovery", "training"})),
    SectMasteryKind.BEAST: ("beast_hall", "Beast Hall", frozenset({"discovery", "exploration"})),
    SectMasteryKind.SCHOLAR: ("scholar_hall", "Scholar Hall", frozenset({"discovery", "training"})),
    SectMasteryKind.ALCHEMY: (
        "alchemy_hall",
        "Alchemy Hall",
        frozenset({"ritual", "breakthrough"}),
    ),
    SectMasteryKind.FORMATION: (
        "formation_hall",
        "Formation Hall",
        frozenset({"defense", "upgrade_building"}),
    ),
    SectMasteryKind.SHADOW: ("shadow_hall", "Shadow Hall", frozenset({"espionage", "betrayal"})),
    SectMasteryKind.SPIRIT: ("spirit_hall", "Spirit Hall", frozenset({"ritual", "breakthrough"})),
}
SCHOOL_RULES: dict[SectMasteryKind, tuple[str, str]] = {
    SectMasteryKind.SWORD: ("azure_edge_school", "Azure Edge School"),
    SectMasteryKind.SPEAR: ("blazing_lance_school", "Blazing Lance School"),
    SectMasteryKind.BOW: ("cloudpiercer_school", "Cloudpiercer School"),
    SectMasteryKind.BLADE: ("tiger_blade_school", "Tiger Blade School"),
    SectMasteryKind.HAMMER: ("mountain_hammer_school", "Mountain Hammer School"),
    SectMasteryKind.STAFF: ("white_cloud_school", "White Cloud School"),
    SectMasteryKind.DAGGER: ("night_edge_school", "Night Edge School"),
    SectMasteryKind.FIRE: ("burning_sun_school", "Burning Sun School"),
    SectMasteryKind.WATER: ("tide_and_stream_school", "Tide and Stream School"),
    SectMasteryKind.EARTH: ("iron_mountain_school", "Iron Mountain School"),
    SectMasteryKind.WIND: ("gale_spire_school", "Gale Spire School"),
    SectMasteryKind.LIGHTNING: ("thunder_peak_school", "Thunder Peak School"),
    SectMasteryKind.ICE: ("frost_jade_school", "Frost Jade School"),
    SectMasteryKind.WOOD: ("verdant_grove_school", "Verdant Grove School"),
    SectMasteryKind.METAL: ("refined_metal_school", "Refined Metal School"),
    SectMasteryKind.BEAST: ("spirit_beast_school", "Spirit Beast School"),
    SectMasteryKind.SCHOLAR: ("grand_scripture_school", "Grand Scripture School"),
    SectMasteryKind.ALCHEMY: ("nine_cauldron_school", "Nine Cauldron School"),
    SectMasteryKind.FORMATION: ("eight_trigram_school", "Eight Trigram School"),
    SectMasteryKind.SHADOW: ("nightfall_school", "Nightfall School"),
    SectMasteryKind.SPIRIT: ("soul_spring_school", "Soul Spring School"),
}
TRADITION_RULES: dict[SectMasteryKind, tuple[str, str]] = {
    mastery: (f"{school_key}_tradition", f"{school_name} Tradition")
    for mastery, (school_key, school_name) in SCHOOL_RULES.items()
}


@dataclass(frozen=True)
class SectEvolutionDiscovery:
    discovery_type: str
    stage: SectEvolutionStage
    prior_stage: SectEvolutionStage | None = None
    mastery: SectMasteryKind | None = None
    composite_identity: str | None = None
    dominant_masteries: tuple[SectMasteryKind, ...] = ()
    identity_key: str | None = None
    identity_kind: str | None = None
    identity_name: str | None = None
    tradition_score: float = 0.0
    support_masteries: tuple[SectMasteryKind, ...] = ()
    mastery_tier: MasteryEvolutionTier = MasteryEvolutionTier.INDIVIDUAL
    prior_mastery_tier: MasteryEvolutionTier | None = None
    hall_key: str | None = None
    hall_name: str | None = None
    milestone_event: str | None = None
    school_key: str | None = None
    school_name: str | None = None
    tradition_key: str | None = None
    tradition_name: str | None = None


@dataclass(frozen=True)
class SectEvolutionApplyResult:
    updated_states: dict[SectMasteryKind, SectMasteryState]
    discoveries: tuple[SectEvolutionDiscovery, ...]


class SectEvolutionScoringService:
    """Convert canonical story, memory, and goal signals into mastery progress."""

    def apply_signals(
        self,
        sect: Sect,
        *,
        memory_hooks: Sequence[MemoryHook] = (),
        story_chain_steps: Sequence[StoryChainStep] = (),
        goal_rows: Sequence[dict[str, Any] | Any] = (),
        agent_rows: Sequence[dict[str, Any] | Any] = (),
        event_type: str | None = None,
        event_context: dict[str, Any] | None = None,
        event_severity: float = 0.0,
        source_event_id: uuid.UUID | None = None,
        participant_ids: Sequence[tuple[uuid.UUID, str]] = (),
        now: datetime | None = None,
        simulation_date: date | None = None,
    ) -> SectEvolutionApplyResult:
        timestamp = now or datetime.now(UTC)
        previous_states = dict(sect.mastery_states)
        previous_summary = sect.identity_summary
        reinforcement_deltas = self.score_signals(
            memory_hooks=memory_hooks,
            story_chain_steps=story_chain_steps,
            goal_rows=goal_rows,
            agent_rows=agent_rows,
            event_type=event_type,
            event_context=event_context,
            event_severity=event_severity,
        )
        decay_deltas = self.score_decay(
            sect,
            reinforcement_deltas=reinforcement_deltas,
        )
        updated: dict[SectMasteryKind, SectMasteryState] = {}
        for mastery in sorted(
            set(reinforcement_deltas) | set(decay_deltas), key=lambda item: item.value
        ):
            net_delta = round(
                reinforcement_deltas.get(mastery, 0.0) - decay_deltas.get(mastery, 0.0), 4
            )
            if net_delta > 0.0:
                updated[mastery] = sect.record_mastery_progress(
                    mastery, delta=net_delta, now=timestamp
                )
            elif net_delta < 0.0:
                updated[mastery] = sect.decay_mastery_progress(
                    mastery, delta=abs(net_delta), now=timestamp
                )
        sect.identity_summary = sect.refresh_identity_summary(
            timestamp,
            reinforcement_deltas=reinforcement_deltas,
        )
        sect.identity_summary = replace(
            sect.identity_summary,
            discovered_halls=previous_summary.discovered_halls,
            hall_history=dict(previous_summary.hall_history),
            discovered_schools=previous_summary.discovered_schools,
            school_history=dict(previous_summary.school_history),
            discovered_traditions=previous_summary.discovered_traditions,
            evidence_records=previous_summary.evidence_records,
            memory_interpretation=previous_summary.memory_interpretation,
        )
        if source_event_id is not None:
            memory_sources = tuple(
                (hook.agent_id, hook.memory_type.value, hook.importance)
                for hook in memory_hooks
                if hook.source_event_id == source_event_id
            )
            self.record_event_evidence(
                sect,
                event_id=source_event_id,
                event_type=event_type or "",
                context=event_context,
                participant_ids=participant_ids,
                memory_sources=memory_sources,
                occurred_at=timestamp,
                simulation_date=simulation_date,
            )
        discoveries = self._discoveries_for_transition(
            previous_states=previous_states,
            previous_summary=previous_summary,
            current_states=sect.mastery_states,
            current_summary=sect.identity_summary,
        )
        hall_discoveries = self._hall_discoveries_for_transition(
            previous_summary=previous_summary,
            current_states=sect.mastery_states,
            event_type=event_type,
            event_context=event_context,
        )
        if hall_discoveries:
            discovered_halls = tuple(
                sorted(
                    set(sect.identity_summary.discovered_halls)
                    | {
                        discovery.hall_key
                        for discovery in hall_discoveries
                        if discovery.hall_key is not None
                    }
                )
            )
            sect.identity_summary = replace(
                sect.identity_summary,
                discovered_halls=discovered_halls,
            )
        hall_history = dict(sect.identity_summary.hall_history)
        for mastery, (hall_key, _hall_name, milestone_events) in HALL_RULES.items():
            if hall_key not in sect.identity_summary.discovered_halls:
                continue
            if (
                event_type in milestone_events
                or str((event_context or {}).get("hall_milestone", "")).strip().lower()
                == mastery.value
            ):
                hall_history[hall_key] = hall_history.get(hall_key, 0) + 1
        sect.identity_summary = replace(sect.identity_summary, hall_history=hall_history)
        school_discoveries = self._school_discoveries_for_transition(
            previous_summary=previous_summary,
            current_summary=sect.identity_summary,
        )
        if school_discoveries:
            discovered_schools = tuple(
                sorted(
                    set(sect.identity_summary.discovered_schools)
                    | {
                        discovery.school_key
                        for discovery in school_discoveries
                        if discovery.school_key is not None
                    }
                )
            )
            sect.identity_summary = replace(
                sect.identity_summary, discovered_schools=discovered_schools
            )
        school_history = dict(sect.identity_summary.school_history)
        recognized = bool((event_context or {}).get("public_recognition") is True)
        recognition_event = (event_type or "").strip().lower() in PUBLIC_RECOGNITION_EVENTS
        boosted_school_keys: set[str] = set()
        for mastery, (school_key, _school_name) in SCHOOL_RULES.items():
            if school_key not in sect.identity_summary.discovered_schools:
                continue
            _hall_key, _hall_name, milestone_events = HALL_RULES[mastery]
            match_by_event = event_type in milestone_events
            match_by_context = (
                str((event_context or {}).get("school_milestone", "")).strip().lower()
                == mastery.value
            )
            match_by_hall_context = (
                str((event_context or {}).get("hall_milestone", "")).strip().lower()
                == mastery.value
            )
            if (
                match_by_event
                or match_by_context
                or match_by_hall_context
                or recognized
                and (match_by_context or match_by_hall_context)
                or recognition_event
                and mastery.value in {"spear", "fire", "sword", "scholar", "shadow"}
                and school_key not in boosted_school_keys
            ):
                school_history[school_key] = school_history.get(school_key, 0) + 1
                boosted_school_keys.add(school_key)

        if not (recognized or recognition_event) and not boosted_school_keys:
            for school_key in list(school_history):
                school_history[school_key] = max(0, school_history.get(school_key, 0) - 1)
        sect.identity_summary = replace(sect.identity_summary, school_history=school_history)

        if (
            sect.identity_summary.identity_kind == SectIdentityKind.COMPOSITE
            and len(sect.identity_summary.support_masteries) >= 2
        ):
            primary_mastery = sect.identity_summary.support_masteries[0]
            if primary_mastery in SCHOOL_RULES:
                school_key, _school_name = SCHOOL_RULES[primary_mastery]
                reinforced_school_history = dict(sect.identity_summary.school_history)
                reinforced_school_history[school_key] = (
                    reinforced_school_history.get(school_key, 0) + 1
                )
                sect.identity_summary = replace(
                    sect.identity_summary, school_history=reinforced_school_history
                )

        tradition_discoveries = self._tradition_discoveries_for_transition(
            previous_summary=previous_summary,
            current_summary=sect.identity_summary,
        )
        if tradition_discoveries:
            discovered_traditions = tuple(
                sorted(
                    set(sect.identity_summary.discovered_traditions)
                    | {
                        discovery.tradition_key
                        for discovery in tradition_discoveries
                        if discovery.tradition_key is not None
                    }
                )
            )
            sect.identity_summary = replace(
                sect.identity_summary, discovered_traditions=discovered_traditions
            )
        discoveries = tuple(
            (*discoveries, *hall_discoveries, *school_discoveries, *tradition_discoveries)
        )
        return SectEvolutionApplyResult(updated_states=updated, discoveries=discoveries)

    def record_event_evidence(
        self,
        sect: Sect,
        *,
        event_id: uuid.UUID,
        event_type: str,
        context: dict[str, Any] | None,
        participant_ids: Sequence[tuple[uuid.UUID, str]],
        memory_sources: Sequence[tuple[uuid.UUID, str, float]] = (),
        occurred_at: datetime,
        simulation_date: date | None = None,
    ) -> bool:
        """Project provenance evidence without changing mastery scores or decay."""
        incoming = extract_event_evidence(
            event_id=event_id,
            event_type=event_type,
            context=context,
            participant_ids=participant_ids,
            memory_sources=memory_sources,
            occurred_at=occurred_at,
            simulation_date=simulation_date,
        )
        if not incoming:
            return False
        existing = sect.identity_summary.evidence_records
        merged = append_evidence(existing, incoming)
        if merged == existing:
            return False
        sect.identity_summary = replace(
            sect.identity_summary,
            evidence_records=merged,
            memory_interpretation=evaluate_memory_interpretation(merged, evaluated_at=occurred_at),
        )
        return True

    def score_signals(
        self,
        *,
        memory_hooks: Sequence[MemoryHook] = (),
        story_chain_steps: Sequence[StoryChainStep] = (),
        goal_rows: Sequence[dict[str, Any] | Any] = (),
        agent_rows: Sequence[dict[str, Any] | Any] = (),
        event_type: str | None = None,
        event_context: dict[str, Any] | None = None,
        event_severity: float = 0.0,
    ) -> dict[SectMasteryKind, float]:
        deltas: dict[SectMasteryKind, float] = {}
        self._accumulate_story_chain_deltas(deltas, story_chain_steps)
        self._accumulate_memory_deltas(deltas, memory_hooks)
        self._accumulate_goal_deltas(deltas, goal_rows)
        self._accumulate_agent_affinity_deltas(deltas, agent_rows)
        self._accumulate_event_deltas(
            deltas,
            event_type=event_type,
            event_context=event_context,
            event_severity=event_severity,
        )
        return {mastery: round(delta, 4) for mastery, delta in deltas.items() if delta > 0.0}

    def _accumulate_event_deltas(
        self,
        deltas: dict[SectMasteryKind, float],
        *,
        event_type: str | None,
        event_context: dict[str, Any] | None,
        event_severity: float,
    ) -> None:
        """Map existing canonical event/action values to small DNA signals."""
        normalized_event = (event_type or "").strip().lower()
        context = event_context or {}
        action_type = str(context.get("action_type", "")).strip().lower()
        signal_key = action_type or normalized_event
        base = 1.0 + max(0.0, min(1.0, float(event_severity)))
        mappings: dict[str, tuple[tuple[SectMasteryKind, float], ...]] = {
            "meditate": ((SectMasteryKind.SPIRIT, 0.9),),
            "train": ((SectMasteryKind.SWORD, 0.8), (SectMasteryKind.SCHOLAR, 0.35)),
            "seek_breakthrough": ((SectMasteryKind.SPIRIT, 0.7), (SectMasteryKind.ALCHEMY, 0.35)),
            "forge_alliance": ((SectMasteryKind.DIPLOMACY, 0.9),),
            "challenge": ((SectMasteryKind.SWORD, 0.9),),
            "mentor": ((SectMasteryKind.SCHOLAR, 0.8), (SectMasteryKind.DIPLOMACY, 0.3)),
            "betray": ((SectMasteryKind.SHADOW, 1.0),),
            "upgrade_building": ((SectMasteryKind.FORMATION, 0.7),),
            "patrol": ((SectMasteryKind.DEFENSE, 0.8),),
            "training": ((SectMasteryKind.SWORD, 0.8), (SectMasteryKind.SCHOLAR, 0.3)),
            "breakthrough": ((SectMasteryKind.SPIRIT, 0.8), (SectMasteryKind.ALCHEMY, 0.4)),
            "discovery": ((SectMasteryKind.SCHOLAR, 0.7), (SectMasteryKind.SPIRIT, 0.35)),
            "diplomacy": ((SectMasteryKind.DIPLOMACY, 0.9),),
            "trade": ((SectMasteryKind.DIPLOMACY, 0.5), (SectMasteryKind.ALCHEMY, 0.35)),
            "espionage": ((SectMasteryKind.SHADOW, 0.9),),
            "competition": ((SectMasteryKind.SWORD, 0.7),),
        }
        for mastery, weight in mappings.get(signal_key, ()):
            self._add_delta(deltas, mastery, base * weight)

    def _hall_discoveries_for_transition(
        self,
        *,
        previous_summary: SectIdentitySummary,
        current_states: dict[SectMasteryKind, SectMasteryState],
        event_type: str | None,
        event_context: dict[str, Any] | None,
    ) -> tuple[SectEvolutionDiscovery, ...]:
        normalized_event = (event_type or "").strip().lower()
        context = event_context or {}
        milestone = str(context.get("hall_milestone", "")).strip().lower()
        discovered = set(previous_summary.discovered_halls)
        results: list[SectEvolutionDiscovery] = []
        for mastery, (hall_key, hall_name, milestone_events) in HALL_RULES.items():
            state = current_states.get(mastery)
            if state is None or state.score < HALL_UNLOCK_THRESHOLD or hall_key in discovered:
                continue
            if normalized_event not in milestone_events and milestone != mastery.value:
                continue
            results.append(
                SectEvolutionDiscovery(
                    discovery_type="hall",
                    stage=state.stage,
                    mastery=mastery,
                    dominant_masteries=(mastery,),
                    mastery_tier=state.evolution_tier,
                    hall_key=hall_key,
                    hall_name=hall_name,
                    milestone_event=milestone or normalized_event,
                )
            )
        return tuple(results)

    def _school_discoveries_for_transition(
        self,
        *,
        previous_summary: SectIdentitySummary,
        current_summary: SectIdentitySummary,
    ) -> tuple[SectEvolutionDiscovery, ...]:
        previous_schools = set(previous_summary.discovered_schools)
        results: list[SectEvolutionDiscovery] = []
        for mastery, (hall_key, hall_name, _milestone_events) in HALL_RULES.items():
            school_key, school_name = SCHOOL_RULES[mastery]
            if (
                hall_key not in current_summary.discovered_halls
                or current_summary.hall_history.get(hall_key, 0) < SCHOOL_HISTORY_THRESHOLD
                or school_key in previous_schools
            ):
                continue
            results.append(
                SectEvolutionDiscovery(
                    discovery_type="school",
                    stage=SectEvolutionStage.ESTABLISHED,
                    mastery=mastery,
                    dominant_masteries=(mastery,),
                    mastery_tier=MasteryEvolutionTier.SCHOOL,
                    hall_key=hall_key,
                    hall_name=hall_name,
                    school_key=school_key,
                    school_name=school_name,
                )
            )
        return tuple(results)

    def _tradition_discoveries_for_transition(
        self,
        *,
        previous_summary: SectIdentitySummary,
        current_summary: SectIdentitySummary,
    ) -> tuple[SectEvolutionDiscovery, ...]:
        previous_traditions = set(previous_summary.discovered_traditions)
        results: list[SectEvolutionDiscovery] = []
        for mastery, (school_key, school_name) in SCHOOL_RULES.items():
            tradition_key, tradition_name = TRADITION_RULES[mastery]
            if (
                school_key not in current_summary.discovered_schools
                or current_summary.school_history.get(school_key, 0) < TRADITION_HISTORY_THRESHOLD
                or tradition_key in previous_traditions
            ):
                continue
            hall_key, hall_name, _milestone_events = HALL_RULES[mastery]
            results.append(
                SectEvolutionDiscovery(
                    discovery_type="tradition",
                    stage=SectEvolutionStage.ESTABLISHED,
                    mastery=mastery,
                    dominant_masteries=(mastery,),
                    mastery_tier=MasteryEvolutionTier.TRADITION,
                    hall_key=hall_key,
                    hall_name=hall_name,
                    school_key=school_key,
                    school_name=school_name,
                    tradition_key=tradition_key,
                    tradition_name=tradition_name,
                )
            )
        return tuple(results)

    def _accumulate_agent_affinity_deltas(
        self,
        deltas: dict[SectMasteryKind, float],
        agent_rows: Sequence[dict[str, Any] | Any],
    ) -> None:
        """Reinforce founding latent seeds as small daily DNA signals."""
        for agent in agent_rows:
            traits = (
                agent.get("traits") if isinstance(agent, dict) else getattr(agent, "traits", None)
            )
            if not isinstance(traits, list):
                continue
            for trait in traits:
                if not isinstance(trait, dict):
                    continue
                affinity = trait.get("latent_affinity")
                if not isinstance(affinity, dict):
                    continue
                category = str(affinity.get("category", "")).strip().lower()
                value = str(affinity.get("value", "")).strip().lower()
                if category not in {"weapon", "element", "discipline"}:
                    continue
                try:
                    mastery = SectMasteryKind(value)
                except ValueError:
                    continue
                self._add_delta(deltas, mastery, 0.75)

    def score_decay(
        self,
        sect: Sect,
        *,
        reinforcement_deltas: dict[SectMasteryKind, float],
    ) -> dict[SectMasteryKind, float]:
        decays: dict[SectMasteryKind, float] = {}
        reinforced = {mastery for mastery, delta in reinforcement_deltas.items() if delta > 0.0}

        for mastery, state in sect.mastery_states.items():
            if state.score <= 0.0:
                continue
            if mastery not in reinforced:
                base_decay = (
                    2.5
                    if state.stage in {SectEvolutionStage.LATENT, SectEvolutionStage.RISING}
                    else 5.0
                )
                self._add_delta(decays, mastery, base_decay)

        for mastery, delta in reinforcement_deltas.items():
            if delta <= 0.0:
                continue
            counter_pressure = min(3.5, round(delta * 0.18, 4))
            for opposing in self._opposed_masteries(mastery):
                existing = sect.mastery_states.get(opposing)
                if existing is None or existing.score <= 0.0:
                    continue
                self._add_delta(decays, opposing, counter_pressure)

        return {mastery: round(delta, 4) for mastery, delta in decays.items() if delta > 0.0}

    def _accumulate_story_chain_deltas(
        self,
        deltas: dict[SectMasteryKind, float],
        story_chain_steps: Sequence[StoryChainStep],
    ) -> None:
        for step in story_chain_steps:
            severity = max(0.0, min(1.0, float(step.severity)))
            base = 4.0 + severity * 8.0
            if step.step_kind == StoryChainStepKind.RESENTMENT:
                self._add_delta(deltas, SectMasteryKind.SHADOW, base * 1.0)
                self._add_delta(deltas, SectMasteryKind.DEFENSE, base * 0.25)
            elif step.step_kind == StoryChainStepKind.CHALLENGE:
                self._add_delta(deltas, SectMasteryKind.SWORD, base * 0.85)
                self._add_delta(deltas, SectMasteryKind.DEFENSE, base * 0.55)
            elif step.step_kind == StoryChainStepKind.SABOTAGE:
                self._add_delta(deltas, SectMasteryKind.SHADOW, base * 1.1)
                self._add_delta(deltas, SectMasteryKind.ALCHEMY, base * 0.20)

    def _accumulate_memory_deltas(
        self,
        deltas: dict[SectMasteryKind, float],
        memory_hooks: Sequence[MemoryHook],
    ) -> None:
        for hook in memory_hooks:
            importance = max(0.0, min(1.0, float(hook.importance)))
            emotional_weight = max(-1.0, min(1.0, float(hook.emotional_weight)))
            base = 3.5 + importance * 7.0 + abs(emotional_weight) * 4.0

            if hook.memory_type == MemoryType.TRAINING:
                self._add_delta(deltas, SectMasteryKind.SWORD, base * 0.75)
                self._add_delta(deltas, SectMasteryKind.SCHOLAR, base * 0.55)
            elif hook.memory_type == MemoryType.DEFEAT:
                self._add_delta(deltas, SectMasteryKind.DEFENSE, base * 0.85)
                self._add_delta(deltas, SectMasteryKind.SHADOW, base * 0.20)
            elif hook.memory_type == MemoryType.FRIENDSHIP:
                self._add_delta(deltas, SectMasteryKind.DIPLOMACY, base * 0.85)
                self._add_delta(deltas, SectMasteryKind.SCHOLAR, base * 0.25)
            elif hook.memory_type == MemoryType.PROMOTION:
                self._add_delta(deltas, SectMasteryKind.SCHOLAR, base * 0.85)
                self._add_delta(deltas, SectMasteryKind.DIPLOMACY, base * 0.35)
            elif hook.memory_type == MemoryType.BETRAYAL:
                self._add_delta(deltas, SectMasteryKind.SHADOW, base * 1.05)
                self._add_delta(deltas, SectMasteryKind.SWORD, base * 0.20)
            elif hook.category == MemoryCategory.TRAINING:
                self._add_delta(deltas, SectMasteryKind.SWORD, base * 0.65)
            elif hook.category == MemoryCategory.BETRAYAL:
                self._add_delta(deltas, SectMasteryKind.SHADOW, base * 0.90)
            elif hook.category == MemoryCategory.PROMOTION:
                self._add_delta(deltas, SectMasteryKind.SCHOLAR, base * 0.70)
            elif hook.category == MemoryCategory.FRIENDSHIP:
                self._add_delta(deltas, SectMasteryKind.DIPLOMACY, base * 0.70)

    def _accumulate_goal_deltas(
        self,
        deltas: dict[SectMasteryKind, float],
        goal_rows: Sequence[dict[str, Any] | Any],
    ) -> None:
        for goal in goal_rows:
            goal_type = self._goal_type(goal)
            if goal_type is None:
                continue
            priority = self._goal_float(goal, "priority", default=0.0)
            progress = self._goal_float(goal, "progress", default=0.0)
            completed = self._goal_bool(goal, "completed", default=False)
            base = 5.0 + priority * 7.0 + progress * 4.0 + (2.0 if completed else 0.0)

            if goal_type in {GoalType.LEARN_SKILL, GoalType.MASTER_SKILL}:
                self._add_delta(deltas, SectMasteryKind.SCHOLAR, base * 0.95)
                self._add_delta(deltas, SectMasteryKind.ALCHEMY, base * 0.30)
            elif goal_type in {GoalType.REACH_REALM, GoalType.ADVANCE_CULTIVATION}:
                self._add_delta(deltas, SectMasteryKind.DEFENSE, base * 0.80)
                self._add_delta(deltas, SectMasteryKind.ALCHEMY, base * 0.25)
            elif goal_type in {GoalType.BECOME_ELDER, GoalType.LEAD_SECT, GoalType.BUILD_ALLIANCE}:
                self._add_delta(deltas, SectMasteryKind.DIPLOMACY, base * 0.90)
                self._add_delta(deltas, SectMasteryKind.SCHOLAR, base * 0.40)
            elif goal_type in {
                GoalType.BECOME_STRONGEST_DISCIPLE,
                GoalType.SEIZE_POWER,
                GoalType.ELIMINATE_RIVAL,
            }:
                self._add_delta(deltas, SectMasteryKind.SWORD, base * 0.85)
                self._add_delta(deltas, SectMasteryKind.SHADOW, base * 0.45)
            elif goal_type == GoalType.ACCUMULATE_QI:
                self._add_delta(deltas, SectMasteryKind.ALCHEMY, base * 0.95)
            elif goal_type == GoalType.PROTECT_DISCIPLE:
                self._add_delta(deltas, SectMasteryKind.DEFENSE, base * 0.80)
                self._add_delta(deltas, SectMasteryKind.DIPLOMACY, base * 0.25)

    def _add_delta(
        self, deltas: dict[SectMasteryKind, float], mastery: SectMasteryKind, amount: float
    ) -> None:
        if amount <= 0.0:
            return
        deltas[mastery] = deltas.get(mastery, 0.0) + amount

    def _goal_type(self, goal: dict[str, Any] | Any) -> GoalType | None:
        raw_value: object
        if isinstance(goal, dict):
            raw_value = goal.get("goal_type")
        else:
            raw_value = getattr(goal, "goal_type", None)
        if raw_value is None:
            return None
        try:
            return GoalType(str(raw_value))
        except ValueError:
            return None

    def _goal_float(self, goal: dict[str, Any] | Any, key: str, *, default: float) -> float:
        raw_value: object
        if isinstance(goal, dict):
            raw_value = goal.get(key, default)
        else:
            raw_value = getattr(goal, key, default)
        if not isinstance(raw_value, (int, float, str)):
            return default
        try:
            return float(raw_value)
        except (TypeError, ValueError):
            return default

    def _goal_bool(self, goal: dict[str, Any] | Any, key: str, *, default: bool) -> bool:
        raw_value: object
        if isinstance(goal, dict):
            raw_value = goal.get(key, default)
        else:
            raw_value = getattr(goal, key, default)
        if isinstance(raw_value, bool):
            return raw_value
        if isinstance(raw_value, str):
            return raw_value.lower() in {"1", "true", "yes", "y"}
        return bool(raw_value)

    def _discoveries_for_transition(
        self,
        *,
        previous_states: dict[SectMasteryKind, SectMasteryState],
        previous_summary: SectIdentitySummary,
        current_states: dict[SectMasteryKind, SectMasteryState],
        current_summary: SectIdentitySummary,
    ) -> tuple[SectEvolutionDiscovery, ...]:
        discoveries: list[SectEvolutionDiscovery] = []

        for mastery, current_state in current_states.items():
            previous_stage = previous_states.get(
                mastery,
                SectMasteryState(
                    kind=mastery,
                    score=0.0,
                    stage=SectEvolutionStage.LATENT,
                    evolution_tier=MasteryEvolutionTier.INDIVIDUAL,
                    last_reinforced_at=None,
                ),
            ).stage
            previous_tier = previous_states.get(
                mastery,
                SectMasteryState(
                    kind=mastery,
                    score=0.0,
                    stage=SectEvolutionStage.LATENT,
                    evolution_tier=MasteryEvolutionTier.INDIVIDUAL,
                    last_reinforced_at=None,
                ),
            ).evolution_tier
            for threshold_stage in (SectEvolutionStage.DISCOVERED, SectEvolutionStage.ESTABLISHED):
                if self._crossed_stage(previous_stage, current_state.stage, threshold_stage):
                    discoveries.append(
                        SectEvolutionDiscovery(
                            discovery_type="mastery",
                            mastery=mastery,
                            stage=threshold_stage,
                            prior_stage=previous_stage,
                            dominant_masteries=(mastery,),
                            mastery_tier=current_state.evolution_tier,
                            prior_mastery_tier=previous_tier,
                        )
                    )

            for threshold_tier in (
                MasteryEvolutionTier.SCHOOL,
                MasteryEvolutionTier.TRADITION,
                MasteryEvolutionTier.SECT_IDENTITY,
            ):
                if self._crossed_mastery_tier(
                    previous_tier, current_state.evolution_tier, threshold_tier
                ):
                    discoveries.append(
                        SectEvolutionDiscovery(
                            discovery_type="mastery_path",
                            mastery=mastery,
                            stage=current_state.stage,
                            prior_stage=previous_stage,
                            dominant_masteries=(mastery,),
                            mastery_tier=threshold_tier,
                            prior_mastery_tier=previous_tier,
                        )
                    )

            if self._stage_rank(previous_stage) >= self._stage_rank(
                SectEvolutionStage.DISCOVERED
            ) and self._stage_rank(current_state.stage) < self._stage_rank(previous_stage):
                discoveries.append(
                    SectEvolutionDiscovery(
                        discovery_type="mastery_drift",
                        mastery=mastery,
                        stage=current_state.stage,
                        prior_stage=previous_stage,
                        dominant_masteries=(mastery,),
                        mastery_tier=current_state.evolution_tier,
                        prior_mastery_tier=previous_tier,
                    )
                )

            if (
                self._mastery_tier_rank(previous_tier)
                > self._mastery_tier_rank(current_state.evolution_tier)
                and self._mastery_tier_rank(previous_tier)
                >= self._mastery_tier_rank(MasteryEvolutionTier.SCHOOL)
            ):
                discoveries.append(
                    SectEvolutionDiscovery(
                        discovery_type="mastery_path_drift",
                        mastery=mastery,
                        stage=current_state.stage,
                        prior_stage=previous_stage,
                        dominant_masteries=(mastery,),
                        mastery_tier=current_state.evolution_tier,
                        prior_mastery_tier=previous_tier,
                    )
                )

        previous_composite = previous_summary.composite_identity
        current_composite = current_summary.composite_identity
        if current_composite is not None:
            for threshold_stage in (SectEvolutionStage.DISCOVERED, SectEvolutionStage.ESTABLISHED):
                if self._crossed_stage(
                    previous_summary.stage, current_summary.stage, threshold_stage
                ):
                    discoveries.append(
                        SectEvolutionDiscovery(
                            discovery_type="composite",
                            composite_identity=current_composite,
                            stage=threshold_stage,
                            prior_stage=previous_summary.stage,
                            dominant_masteries=current_summary.dominant_masteries,
                        )
                    )
                    break
                if (
                    threshold_stage == current_summary.stage
                    and current_summary.stage
                    in {SectEvolutionStage.DISCOVERED, SectEvolutionStage.ESTABLISHED}
                    and previous_composite != current_composite
                ):
                    discoveries.append(
                        SectEvolutionDiscovery(
                            discovery_type="composite",
                            composite_identity=current_composite,
                            stage=current_summary.stage,
                            prior_stage=previous_summary.stage,
                            dominant_masteries=current_summary.dominant_masteries,
                        )
                    )
                    break

        if (
            previous_composite is not None
            and (
                current_composite is None
                or current_composite != previous_composite
                or self._stage_rank(current_summary.stage)
                < self._stage_rank(previous_summary.stage)
            )
            and self._stage_rank(previous_summary.stage)
            >= self._stage_rank(SectEvolutionStage.DISCOVERED)
        ):
            discoveries.append(
                SectEvolutionDiscovery(
                    discovery_type="composite_drift",
                    composite_identity=previous_composite,
                    stage=current_summary.stage,
                    prior_stage=previous_summary.stage,
                    dominant_masteries=current_summary.dominant_masteries,
                )
            )

        previous_identity_key = previous_summary.identity_key
        current_identity_key = current_summary.identity_key
        previous_identity_name = previous_summary.identity_name
        current_identity_name = current_summary.identity_name
        if current_identity_key is not None and current_identity_name is not None:
            for threshold_stage in (SectEvolutionStage.DISCOVERED, SectEvolutionStage.ESTABLISHED):
                if self._crossed_stage(
                    previous_summary.stage, current_summary.stage, threshold_stage
                ):
                    discoveries.append(
                        SectEvolutionDiscovery(
                            discovery_type="identity",
                            stage=threshold_stage,
                            prior_stage=previous_summary.stage,
                            mastery=current_summary.support_masteries[0]
                            if current_summary.identity_kind == "mastery"
                            and current_summary.support_masteries
                            else None,
                            composite_identity=current_summary.composite_identity,
                            dominant_masteries=current_summary.dominant_masteries,
                            identity_key=current_identity_key,
                            identity_kind=current_summary.identity_kind.value
                            if current_summary.identity_kind is not None
                            else None,
                            identity_name=current_identity_name,
                            tradition_score=current_summary.tradition_score,
                            support_masteries=current_summary.support_masteries,
                            mastery_tier=current_summary.mastery_focus_tier,
                            prior_mastery_tier=previous_summary.mastery_focus_tier,
                        )
                    )
                    break
                if (
                    threshold_stage == current_summary.stage
                    and previous_identity_key != current_identity_key
                ):
                    discoveries.append(
                        SectEvolutionDiscovery(
                            discovery_type="identity",
                            stage=current_summary.stage,
                            prior_stage=previous_summary.stage,
                            mastery=current_summary.support_masteries[0]
                            if current_summary.identity_kind == "mastery"
                            and current_summary.support_masteries
                            else None,
                            composite_identity=current_summary.composite_identity,
                            dominant_masteries=current_summary.dominant_masteries,
                            identity_key=current_identity_key,
                            identity_kind=current_summary.identity_kind.value
                            if current_summary.identity_kind is not None
                            else None,
                            identity_name=current_identity_name,
                            tradition_score=current_summary.tradition_score,
                            support_masteries=current_summary.support_masteries,
                            mastery_tier=current_summary.mastery_focus_tier,
                            prior_mastery_tier=previous_summary.mastery_focus_tier,
                        )
                    )
                    break

        if (
            previous_identity_key is not None
            and previous_identity_name is not None
            and (
                current_identity_key != previous_identity_key
                or self._stage_rank(current_summary.stage)
                < self._stage_rank(SectEvolutionStage.DISCOVERED)
            )
            and self._stage_rank(previous_summary.stage)
            >= self._stage_rank(SectEvolutionStage.DISCOVERED)
        ):
            discoveries.append(
                SectEvolutionDiscovery(
                    discovery_type="identity_drift",
                    stage=current_summary.stage,
                    prior_stage=previous_summary.stage,
                    mastery=previous_summary.support_masteries[0]
                    if previous_summary.identity_kind == "mastery"
                    and previous_summary.support_masteries
                    else None,
                    composite_identity=previous_summary.composite_identity,
                    dominant_masteries=current_summary.dominant_masteries,
                    identity_key=previous_identity_key,
                    identity_kind=previous_summary.identity_kind.value
                    if previous_summary.identity_kind is not None
                    else None,
                    identity_name=previous_identity_name,
                    tradition_score=current_summary.tradition_score,
                    support_masteries=previous_summary.support_masteries,
                    mastery_tier=current_summary.mastery_focus_tier,
                    prior_mastery_tier=previous_summary.mastery_focus_tier,
                )
            )

        return tuple(discoveries)

    def _crossed_stage(
        self,
        previous_stage: SectEvolutionStage,
        current_stage: SectEvolutionStage,
        threshold_stage: SectEvolutionStage,
    ) -> bool:
        return (
            self._stage_rank(previous_stage)
            < self._stage_rank(threshold_stage)
            <= self._stage_rank(current_stage)
        )

    def _stage_rank(self, stage: SectEvolutionStage) -> int:
        ranks = {
            SectEvolutionStage.LATENT: 0,
            SectEvolutionStage.RISING: 1,
            SectEvolutionStage.STRONG: 2,
            SectEvolutionStage.DISCOVERED: 3,
            SectEvolutionStage.ESTABLISHED: 4,
        }
        return ranks[stage]

    def _crossed_mastery_tier(
        self,
        previous_tier: MasteryEvolutionTier,
        current_tier: MasteryEvolutionTier,
        threshold_tier: MasteryEvolutionTier,
    ) -> bool:
        return (
            self._mastery_tier_rank(previous_tier)
            < self._mastery_tier_rank(threshold_tier)
            <= self._mastery_tier_rank(current_tier)
        )

    def _mastery_tier_rank(self, tier: MasteryEvolutionTier) -> int:
        ranks = {
            MasteryEvolutionTier.INDIVIDUAL: 0,
            MasteryEvolutionTier.LINEAGE: 1,
            MasteryEvolutionTier.SCHOOL: 2,
            MasteryEvolutionTier.TRADITION: 3,
            MasteryEvolutionTier.SECT_IDENTITY: 4,
        }
        return ranks[tier]

    def _opposed_masteries(self, mastery: SectMasteryKind) -> tuple[SectMasteryKind, ...]:
        opposed = {
            SectMasteryKind.SWORD: (SectMasteryKind.DIPLOMACY, SectMasteryKind.SCHOLAR),
            SectMasteryKind.SHADOW: (SectMasteryKind.DIPLOMACY, SectMasteryKind.SCHOLAR),
            SectMasteryKind.DIPLOMACY: (SectMasteryKind.SWORD, SectMasteryKind.SHADOW),
            SectMasteryKind.SCHOLAR: (SectMasteryKind.SWORD, SectMasteryKind.SHADOW),
            SectMasteryKind.ALCHEMY: (SectMasteryKind.SWORD,),
            SectMasteryKind.DEFENSE: (SectMasteryKind.SHADOW,),
            SectMasteryKind.BEAST: (SectMasteryKind.SCHOLAR,),
            SectMasteryKind.FIRE: (SectMasteryKind.DEFENSE,),
        }
        return opposed.get(mastery, ())
