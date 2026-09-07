"""Deterministic hidden-affinity scoring for sect evolution."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from wuxia.domain.agents.memory_hooks import MemoryHook, MemoryCategory
from wuxia.domain.agents.models import GoalType, MemoryType
from wuxia.domain.events.story_chain_rules import StoryChainStep, StoryChainStepKind
from wuxia.domain.sect.models import MasteryEvolutionTier, Sect, SectEvolutionStage, SectIdentitySummary, SectMasteryKind, SectMasteryState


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
        now: datetime | None = None,
    ) -> SectEvolutionApplyResult:
        timestamp = now or datetime.now(UTC)
        previous_states = dict(sect.mastery_states)
        previous_summary = sect.identity_summary
        reinforcement_deltas = self.score_signals(
            memory_hooks=memory_hooks,
            story_chain_steps=story_chain_steps,
            goal_rows=goal_rows,
        )
        decay_deltas = self.score_decay(
            sect,
            reinforcement_deltas=reinforcement_deltas,
        )
        updated: dict[SectMasteryKind, SectMasteryState] = {}
        for mastery in sorted(set(reinforcement_deltas) | set(decay_deltas), key=lambda item: item.value):
            net_delta = round(reinforcement_deltas.get(mastery, 0.0) - decay_deltas.get(mastery, 0.0), 4)
            if net_delta > 0.0:
                updated[mastery] = sect.record_mastery_progress(mastery, delta=net_delta, now=timestamp)
            elif net_delta < 0.0:
                updated[mastery] = sect.decay_mastery_progress(mastery, delta=abs(net_delta), now=timestamp)
        sect.identity_summary = sect.refresh_identity_summary(
            timestamp,
            reinforcement_deltas=reinforcement_deltas,
        )
        discoveries = self._discoveries_for_transition(
            previous_states=previous_states,
            previous_summary=previous_summary,
            current_states=sect.mastery_states,
            current_summary=sect.identity_summary,
        )
        return SectEvolutionApplyResult(updated_states=updated, discoveries=discoveries)

    def score_signals(
        self,
        *,
        memory_hooks: Sequence[MemoryHook] = (),
        story_chain_steps: Sequence[StoryChainStep] = (),
        goal_rows: Sequence[dict[str, Any] | Any] = (),
    ) -> dict[SectMasteryKind, float]:
        deltas: dict[SectMasteryKind, float] = {}
        self._accumulate_story_chain_deltas(deltas, story_chain_steps)
        self._accumulate_memory_deltas(deltas, memory_hooks)
        self._accumulate_goal_deltas(deltas, goal_rows)
        return {mastery: round(delta, 4) for mastery, delta in deltas.items() if delta > 0.0}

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
                base_decay = 2.5 if state.stage in {SectEvolutionStage.LATENT, SectEvolutionStage.RISING} else 5.0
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
            elif goal_type in {GoalType.BECOME_STRONGEST_DISCIPLE, GoalType.SEIZE_POWER, GoalType.ELIMINATE_RIVAL}:
                self._add_delta(deltas, SectMasteryKind.SWORD, base * 0.85)
                self._add_delta(deltas, SectMasteryKind.SHADOW, base * 0.45)
            elif goal_type == GoalType.ACCUMULATE_QI:
                self._add_delta(deltas, SectMasteryKind.ALCHEMY, base * 0.95)
            elif goal_type == GoalType.PROTECT_DISCIPLE:
                self._add_delta(deltas, SectMasteryKind.DEFENSE, base * 0.80)
                self._add_delta(deltas, SectMasteryKind.DIPLOMACY, base * 0.25)

    def _add_delta(self, deltas: dict[SectMasteryKind, float], mastery: SectMasteryKind, amount: float) -> None:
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
            previous_stage = previous_states.get(mastery, SectMasteryState(
                kind=mastery,
                score=0.0,
                stage=SectEvolutionStage.LATENT,
                evolution_tier=MasteryEvolutionTier.INDIVIDUAL,
                last_reinforced_at=None,
            )).stage
            previous_tier = previous_states.get(mastery, SectMasteryState(
                kind=mastery,
                score=0.0,
                stage=SectEvolutionStage.LATENT,
                evolution_tier=MasteryEvolutionTier.INDIVIDUAL,
                last_reinforced_at=None,
            )).evolution_tier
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
                if self._crossed_mastery_tier(previous_tier, current_state.evolution_tier, threshold_tier):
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

            if (
                self._stage_rank(previous_stage) >= self._stage_rank(SectEvolutionStage.DISCOVERED)
                and self._stage_rank(current_state.stage) < self._stage_rank(previous_stage)
            ):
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

            if self._mastery_tier_rank(previous_tier) > self._mastery_tier_rank(current_state.evolution_tier):
                if self._mastery_tier_rank(previous_tier) >= self._mastery_tier_rank(MasteryEvolutionTier.SCHOOL):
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
                if self._crossed_stage(previous_summary.stage, current_summary.stage, threshold_stage):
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
                    and current_summary.stage in {SectEvolutionStage.DISCOVERED, SectEvolutionStage.ESTABLISHED}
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
                current_composite != previous_composite
                or self._stage_rank(current_summary.stage) < self._stage_rank(previous_summary.stage)
            )
            and self._stage_rank(previous_summary.stage) >= self._stage_rank(SectEvolutionStage.DISCOVERED)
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
                if self._crossed_stage(previous_summary.stage, current_summary.stage, threshold_stage):
                    discoveries.append(
                        SectEvolutionDiscovery(
                            discovery_type="identity",
                            stage=threshold_stage,
                            prior_stage=previous_summary.stage,
                            mastery=current_summary.support_masteries[0] if current_summary.identity_kind == "mastery" and current_summary.support_masteries else None,
                            composite_identity=current_summary.composite_identity,
                            dominant_masteries=current_summary.dominant_masteries,
                            identity_key=current_identity_key,
                            identity_kind=current_summary.identity_kind.value if current_summary.identity_kind is not None else None,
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
                            mastery=current_summary.support_masteries[0] if current_summary.identity_kind == "mastery" and current_summary.support_masteries else None,
                            composite_identity=current_summary.composite_identity,
                            dominant_masteries=current_summary.dominant_masteries,
                            identity_key=current_identity_key,
                            identity_kind=current_summary.identity_kind.value if current_summary.identity_kind is not None else None,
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
                or self._stage_rank(current_summary.stage) < self._stage_rank(SectEvolutionStage.DISCOVERED)
            )
            and self._stage_rank(previous_summary.stage) >= self._stage_rank(SectEvolutionStage.DISCOVERED)
        ):
            discoveries.append(
                SectEvolutionDiscovery(
                    discovery_type="identity_drift",
                    stage=current_summary.stage,
                    prior_stage=previous_summary.stage,
                    mastery=previous_summary.support_masteries[0] if previous_summary.identity_kind == "mastery" and previous_summary.support_masteries else None,
                    composite_identity=previous_summary.composite_identity,
                    dominant_masteries=current_summary.dominant_masteries,
                    identity_key=previous_identity_key,
                    identity_kind=previous_summary.identity_kind.value if previous_summary.identity_kind is not None else None,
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
        return self._stage_rank(previous_stage) < self._stage_rank(threshold_stage) <= self._stage_rank(current_stage)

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
        return self._mastery_tier_rank(previous_tier) < self._mastery_tier_rank(threshold_tier) <= self._mastery_tier_rank(current_tier)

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
