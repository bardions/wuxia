"""
Sect bounded context.

Aggregate root : Sect
Owned entities : Building
Qi state       : Embedded on Sect (qi_current, qi_lifetime_total, qi_last_updated)

Ownership rule : Only Sect mutates its own Buildings and Qi state.
                 Agents are a separate aggregate referenced by ID only.
"""

import math
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

from wuxia.core.exceptions import DomainError, InsufficientQiError
from wuxia.domain.sect.evidence import EvidenceRecord, MemoryInterpretation

# Qi decay constant.  Override via settings in application layer if needed.
_QI_DECAY_RATE: float = 0.01


def _utc_now() -> datetime:
    return datetime.now(UTC)


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class SectTier(StrEnum):
    MORTAL = "mortal"
    EARTH = "earth"
    SKY = "sky"
    IMMORTAL = "immortal"


class SectSpecialization(StrEnum):
    BALANCED = "balanced"
    MARTIAL = "martial"
    SCHOLAR = "scholar"
    DIPLOMATIC = "diplomatic"
    SHADOW = "shadow"


class SectSpecializationTier(StrEnum):
    FOUNDER = "founder"
    ESTABLISHED = "established"
    RENOWNED = "renowned"


class SectEvolutionStage(StrEnum):
    LATENT = "latent"
    RISING = "rising"
    STRONG = "strong"
    DISCOVERED = "discovered"
    ESTABLISHED = "established"


class SectIdentityKind(StrEnum):
    MASTERY = "mastery"
    COMPOSITE = "composite"


class MasteryEvolutionTier(StrEnum):
    INDIVIDUAL = "individual"
    LINEAGE = "lineage"
    SCHOOL = "school"
    TRADITION = "tradition"
    SECT_IDENTITY = "sect_identity"


class SectMasteryKind(StrEnum):
    SWORD = "sword"
    SPEAR = "spear"
    BOW = "bow"
    BLADE = "blade"
    HAMMER = "hammer"
    STAFF = "staff"
    DAGGER = "dagger"
    FIRE = "fire"
    WATER = "water"
    EARTH = "earth"
    WIND = "wind"
    LIGHTNING = "lightning"
    ICE = "ice"
    WOOD = "wood"
    METAL = "metal"
    BEAST = "beast"
    SHADOW = "shadow"
    SCHOLAR = "scholar"
    ALCHEMY = "alchemy"
    FORMATION = "formation"
    SPIRIT = "spirit"
    # Compatibility tracks retained outside the canonical 21-dimension DNA vector.
    DIPLOMACY = "diplomacy"
    DEFENSE = "defense"


SECT_DNA_DIMENSIONS: tuple[SectMasteryKind, ...] = (
    SectMasteryKind.SWORD,
    SectMasteryKind.SPEAR,
    SectMasteryKind.BOW,
    SectMasteryKind.BLADE,
    SectMasteryKind.HAMMER,
    SectMasteryKind.STAFF,
    SectMasteryKind.DAGGER,
    SectMasteryKind.FIRE,
    SectMasteryKind.WATER,
    SectMasteryKind.EARTH,
    SectMasteryKind.WIND,
    SectMasteryKind.LIGHTNING,
    SectMasteryKind.ICE,
    SectMasteryKind.WOOD,
    SectMasteryKind.METAL,
    SectMasteryKind.BEAST,
    SectMasteryKind.SCHOLAR,
    SectMasteryKind.ALCHEMY,
    SectMasteryKind.FORMATION,
    SectMasteryKind.SHADOW,
    SectMasteryKind.SPIRIT,
)


@dataclass(frozen=True)
class SectMasteryState:
    kind: SectMasteryKind
    score: float
    stage: SectEvolutionStage
    evolution_tier: MasteryEvolutionTier = MasteryEvolutionTier.INDIVIDUAL
    last_reinforced_at: datetime | None = None


@dataclass(frozen=True)
class SectIdentitySummary:
    dominant_masteries: tuple[SectMasteryKind, ...] = ()
    composite_identity: str | None = None
    stage: SectEvolutionStage = SectEvolutionStage.LATENT
    identity_key: str | None = None
    identity_kind: SectIdentityKind | None = None
    identity_name: str | None = None
    tradition_score: float = 0.0
    support_masteries: tuple[SectMasteryKind, ...] = ()
    tradition_scores: dict[SectMasteryKind, float] = field(default_factory=dict)
    mastery_focus_tier: MasteryEvolutionTier = MasteryEvolutionTier.INDIVIDUAL
    discovered_halls: tuple[str, ...] = ()
    hall_history: dict[str, int] = field(default_factory=dict)
    discovered_schools: tuple[str, ...] = ()
    school_history: dict[str, int] = field(default_factory=dict)
    discovered_traditions: tuple[str, ...] = ()
    evidence_records: tuple[EvidenceRecord, ...] = ()
    memory_interpretation: MemoryInterpretation | None = None


class BuildingType(StrEnum):
    TRAINING_HALL = "training_hall"
    MEDITATION_CHAMBER = "meditation_chamber"
    LIBRARY = "library"
    FORGE = "forge"
    GARDEN = "garden"
    TREASURY = "treasury"


# ---------------------------------------------------------------------------
# Child entity
# ---------------------------------------------------------------------------


@dataclass
class Building:
    """A physical structure inside the sect. Owned by Sect."""

    id: uuid.UUID
    sect_id: uuid.UUID
    name: str
    building_type: BuildingType
    level: int
    qi_cost_to_upgrade: float
    is_active: bool
    built_at: datetime


# ---------------------------------------------------------------------------
# Aggregate root
# ---------------------------------------------------------------------------

_TIERS = list(SectTier)


@dataclass
class Sect:
    """
    Aggregate root for the Sect bounded context.

    Qi state is managed here, not in a separate QiPool entity.
    All Qi mutations must go through the methods below.
    Buildings are owned child entities — add/remove via this root.
    """

    id: uuid.UUID
    player_id: uuid.UUID
    name: str
    tier: SectTier
    qi_current: float
    qi_lifetime_total: float
    qi_last_updated: datetime
    created_at: datetime
    buildings: list[Building] = field(default_factory=list)
    momentum_current: float = 0.0
    momentum_cap: float = 100.0
    momentum_last_updated: datetime | None = None
    specialization: SectSpecialization = SectSpecialization.BALANCED
    specialization_tier: SectSpecializationTier = SectSpecializationTier.FOUNDER
    specialization_history: list[tuple[SectSpecialization, datetime, str | None]] = field(
        default_factory=list
    )
    mastery_states: dict[SectMasteryKind, SectMasteryState] = field(default_factory=dict)
    identity_summary: SectIdentitySummary = field(default_factory=SectIdentitySummary)

    # --- Qi state --------------------------------------------------------

    def add_qi(self, amount: float) -> None:
        """Credit raw Qi from a player activity."""
        if amount < 0:
            raise DomainError("Qi amount must be non-negative.")
        self.qi_current = round(self.qi_current + amount, 4)
        self.qi_lifetime_total = round(self.qi_lifetime_total + amount, 4)
        self.qi_last_updated = _utc_now()

    def spend_qi(self, amount: float) -> None:
        """Debit Qi for a sect operation. Raises InsufficientQiError if low."""
        if self.qi_current < amount:
            raise InsufficientQiError(
                f"Sect '{self.name}' has {self.qi_current:.2f} Qi but {amount:.2f} was requested."
            )
        self.qi_current = round(self.qi_current - amount, 4)
        self.qi_last_updated = _utc_now()

    def apply_decay(self, elapsed_seconds: float, rate: float = _QI_DECAY_RATE) -> None:
        """
        Apply exponential Qi decay: Q(t) = Q₀ · e^(−rate · t).
        Call once per simulation tick with real elapsed wall-clock seconds.
        """
        decayed = self.qi_current * math.exp(-rate * elapsed_seconds)
        self.qi_current = round(max(decayed, 0.0), 4)
        self.qi_last_updated = _utc_now()

    # --- Momentum state ---------------------------------------------------

    def add_momentum(self, amount: float) -> None:
        """Increase the sect's daily momentum within the hard cap."""
        if amount < 0:
            raise DomainError("Momentum amount must be non-negative.")
        self.momentum_current = round(min(self.momentum_cap, self.momentum_current + amount), 4)
        self.momentum_last_updated = _utc_now()

    def spend_momentum(self, amount: float) -> None:
        """Spend a portion of the sect's current day's momentum."""
        if amount < 0:
            raise DomainError("Momentum spend must be non-negative.")
        if self.momentum_current < amount:
            raise DomainError(
                f"Sect '{self.name}' has {self.momentum_current:.2f}% momentum "
                f"but {amount:.2f}% was requested."
            )
        self.momentum_current = round(self.momentum_current - amount, 4)
        self.momentum_last_updated = _utc_now()

    # --- Tier progression ------------------------------------------------

    def advance_tier(self) -> SectTier:
        """Advance to the next sect tier. Raises DomainError at max."""
        idx = _TIERS.index(self.tier)
        if idx >= len(_TIERS) - 1:
            raise DomainError(
                f"Sect '{self.name}' has already reached the highest tier: {self.tier}."
            )
        self.tier = _TIERS[idx + 1]
        return self.tier

    # --- Specialization ----------------------------------------------------

    def set_specialization(self, specialization: SectSpecialization) -> SectSpecialization:
        """Set the sect's current specialization without requiring a transition check."""
        self.specialization = specialization
        self.specialization_history.append((specialization, _utc_now(), None))
        return self.specialization

    def change_specialization(
        self,
        specialization: SectSpecialization,
        *,
        reason: str | None = None,
    ) -> SectSpecialization:
        """Apply a specialization change only when the sect has enough historical evidence."""
        if (
            self.current_specialization_evidence() <= 0
            and self.specialization == SectSpecialization.BALANCED
        ):
            raise DomainError(
                "Sect specialization change requires prior specialization history "
                "or clear evidence. "
                "Choose a specialization first and build identity through events and relationships."
            )
        self.specialization = specialization
        self.specialization_history.append((specialization, _utc_now(), reason))
        return self.specialization

    def current_specialization_evidence(self) -> int:
        """Return a minimal heuristic for whether a specialization has already been established."""
        if not self.specialization_history:
            return 0
        return len(self.specialization_history)

    def upgrade_specialization(self) -> SectSpecializationTier:
        """Advance the specialization tier using the existing progression ladder."""
        tiers = list(SectSpecializationTier)
        idx = tiers.index(self.specialization_tier)
        if idx >= len(tiers) - 1:
            raise DomainError(
                f"Sect '{self.name}' has already reached the highest specialization tier: "
                f"{self.specialization_tier}."
            )
        self.specialization_tier = tiers[idx + 1]
        return self.specialization_tier

    # --- Sect evolution ---------------------------------------------------

    def record_mastery_progress(
        self,
        mastery: SectMasteryKind,
        *,
        delta: float,
        now: datetime | None = None,
    ) -> SectMasteryState:
        """Record deterministic progress for a mastery track."""
        if delta < 0:
            raise DomainError("Mastery delta must be non-negative.")
        timestamp = now or _utc_now()
        previous = self.mastery_states.get(
            mastery,
            SectMasteryState(
                kind=mastery,
                score=0.0,
                stage=SectEvolutionStage.LATENT,
                evolution_tier=MasteryEvolutionTier.INDIVIDUAL,
                last_reinforced_at=None,
            ),
        )
        score = round(min(100.0, previous.score + delta), 4)
        stage = self._stage_for_mastery_score(score)
        evolution_tier = self._evolution_tier_for_mastery_score(score)
        updated = SectMasteryState(
            kind=mastery,
            score=score,
            stage=stage,
            evolution_tier=evolution_tier,
            last_reinforced_at=timestamp,
        )
        self.mastery_states[mastery] = updated
        self.identity_summary = self.refresh_identity_summary(timestamp)
        return updated

    def decay_mastery_progress(
        self,
        mastery: SectMasteryKind,
        *,
        delta: float,
        now: datetime | None = None,
    ) -> SectMasteryState:
        """Apply deterministic decay to a mastery track."""
        if delta < 0:
            raise DomainError("Mastery decay must be non-negative.")
        timestamp = now or _utc_now()
        previous = self.mastery_states.get(
            mastery,
            SectMasteryState(
                kind=mastery,
                score=0.0,
                stage=SectEvolutionStage.LATENT,
                evolution_tier=MasteryEvolutionTier.INDIVIDUAL,
                last_reinforced_at=None,
            ),
        )
        score = round(max(0.0, previous.score - delta), 4)
        stage = self._stage_for_mastery_score(score)
        evolution_tier = self._evolution_tier_for_mastery_score(score)
        updated = SectMasteryState(
            kind=mastery,
            score=score,
            stage=stage,
            evolution_tier=evolution_tier,
            last_reinforced_at=previous.last_reinforced_at,
        )
        self.mastery_states[mastery] = updated
        self.identity_summary = self.refresh_identity_summary(timestamp)
        return updated

    def refresh_identity_summary(
        self,
        now: datetime | None = None,
        *,
        reinforcement_deltas: dict[SectMasteryKind, float] | None = None,
    ) -> SectIdentitySummary:
        timestamp = now or _utc_now()
        return self._update_identity_summary(
            timestamp, reinforcement_deltas=reinforcement_deltas or {}
        )

    def _stage_for_mastery_score(self, score: float) -> SectEvolutionStage:
        if score >= 80.0:
            return SectEvolutionStage.ESTABLISHED
        if score >= 60.0:
            return SectEvolutionStage.DISCOVERED
        if score >= 40.0:
            return SectEvolutionStage.STRONG
        if score >= 20.0:
            return SectEvolutionStage.RISING
        return SectEvolutionStage.LATENT

    def _evolution_tier_for_mastery_score(self, score: float) -> MasteryEvolutionTier:
        if score >= 85.0:
            return MasteryEvolutionTier.SECT_IDENTITY
        if score >= 65.0:
            return MasteryEvolutionTier.TRADITION
        if score >= 45.0:
            return MasteryEvolutionTier.SCHOOL
        if score >= 25.0:
            return MasteryEvolutionTier.LINEAGE
        return MasteryEvolutionTier.INDIVIDUAL

    def _update_identity_summary(
        self,
        now: datetime,
        *,
        reinforcement_deltas: dict[SectMasteryKind, float],
    ) -> SectIdentitySummary:
        tradition_scores = self._build_tradition_scores(
            now, reinforcement_deltas=reinforcement_deltas
        )
        active = sorted(
            (state.kind for state in self.mastery_states.values() if state.score >= 20.0),
            key=lambda mastery: (
                tradition_scores.get(mastery, 0.0),
                self.mastery_states[mastery].score,
                mastery.value,
            ),
            reverse=True,
        )
        dominant_masteries = tuple(active)
        composite_support = tuple(active[:2]) if len(active) >= 2 else ()
        composite = self._derive_composite_identity(list(composite_support))
        composite_stage = (
            self._composite_stage(composite_support)
            if composite is not None
            else SectEvolutionStage.LATENT
        )
        composite_score = (
            self._composite_tradition_score(
                composite_support,
                tradition_scores=tradition_scores,
                reinforcement_deltas=reinforcement_deltas,
            )
            if composite is not None
            else 0.0
        )

        identity_key: str | None = None
        identity_kind: SectIdentityKind | None = None
        identity_name: str | None = None
        support_masteries: tuple[SectMasteryKind, ...] = ()
        tradition_score = 0.0
        stage = SectEvolutionStage.LATENT

        if active:
            primary = active[0]
            primary_state = self.mastery_states[primary]
            primary_score = tradition_scores.get(primary, 0.0)
            second_score = tradition_scores.get(active[1], 0.0) if len(active) > 1 else 0.0

            if (
                composite is not None
                and self._evolution_stage_rank(composite_stage)
                >= self._evolution_stage_rank(SectEvolutionStage.STRONG)
                and (
                    composite_score >= primary_score + 4.0
                    or (
                        self._evolution_stage_rank(composite_stage)
                        >= self._evolution_stage_rank(SectEvolutionStage.DISCOVERED)
                        and composite_score >= primary_score - 2.0
                    )
                )
            ):
                identity_key = (
                    f"composite:{':'.join(mastery.value for mastery in composite_support)}"
                )
                identity_kind = SectIdentityKind.COMPOSITE
                support_masteries = composite_support
                tradition_score = composite_score
                stage = composite_stage
                if stage in {SectEvolutionStage.DISCOVERED, SectEvolutionStage.ESTABLISHED}:
                    identity_name = composite
            else:
                identity_key = f"mastery:{primary.value}"
                identity_kind = SectIdentityKind.MASTERY
                support_masteries = (primary,)
                tradition_score = primary_score
                stage = primary_state.stage
                if stage in {SectEvolutionStage.DISCOVERED, SectEvolutionStage.ESTABLISHED} and (
                    len(active) == 1 or primary_score >= second_score + 4.0
                ):
                    identity_name = self._mastery_identity_name(primary)

        summary_stage = stage
        if summary_stage == SectEvolutionStage.LATENT and active:
            summary_stage = self.mastery_states[active[0]].stage

        return SectIdentitySummary(
            dominant_masteries=dominant_masteries,
            composite_identity=composite,
            stage=summary_stage,
            identity_key=identity_key,
            identity_kind=identity_kind,
            identity_name=identity_name,
            tradition_score=round(tradition_score, 4),
            support_masteries=support_masteries,
            tradition_scores=tradition_scores,
            mastery_focus_tier=(
                self.mastery_states[support_masteries[0]].evolution_tier
                if support_masteries
                else MasteryEvolutionTier.INDIVIDUAL
            ),
        )

    def _build_tradition_scores(
        self,
        now: datetime,
        *,
        reinforcement_deltas: dict[SectMasteryKind, float],
    ) -> dict[SectMasteryKind, float]:
        tradition_scores: dict[SectMasteryKind, float] = {}
        for mastery, state in self.mastery_states.items():
            if state.score <= 0.0:
                continue
            recent_bonus = min(10.0, max(0.0, reinforcement_deltas.get(mastery, 0.0)) * 0.25)
            recency_bonus = self._recency_bonus(now, state.last_reinforced_at)
            stage_bonus = {
                SectEvolutionStage.LATENT: 0.0,
                SectEvolutionStage.RISING: 2.0,
                SectEvolutionStage.STRONG: 4.0,
                SectEvolutionStage.DISCOVERED: 8.0,
                SectEvolutionStage.ESTABLISHED: 12.0,
            }[state.stage]
            opposition_penalty = min(10.0, self._highest_opposed_score(mastery) * 0.20)
            tradition_scores[mastery] = round(
                max(
                    0.0,
                    min(
                        100.0,
                        state.score
                        + recent_bonus
                        + recency_bonus
                        + stage_bonus
                        - opposition_penalty,
                    ),
                ),
                4,
            )
        return tradition_scores

    def _recency_bonus(self, now: datetime, last_reinforced_at: datetime | None) -> float:
        if last_reinforced_at is None:
            return 0.0
        elapsed_days = max(0.0, (now - last_reinforced_at).total_seconds() / 86400.0)
        if elapsed_days <= 7.0:
            return 8.0
        if elapsed_days <= 21.0:
            return 4.0
        return 0.0

    def _highest_opposed_score(self, mastery: SectMasteryKind) -> float:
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
        return max(
            (
                state.score
                for item in opposed.get(mastery, ())
                if (state := self.mastery_states.get(item)) is not None
            ),
            default=0.0,
        )

    def _composite_stage(
        self, support_masteries: tuple[SectMasteryKind, ...]
    ) -> SectEvolutionStage:
        if len(support_masteries) < 2:
            return SectEvolutionStage.LATENT
        ranked = sorted(
            (self.mastery_states[item].stage for item in support_masteries),
            key=self._evolution_stage_rank,
        )
        return ranked[0]

    def _composite_tradition_score(
        self,
        support_masteries: tuple[SectMasteryKind, ...],
        *,
        tradition_scores: dict[SectMasteryKind, float],
        reinforcement_deltas: dict[SectMasteryKind, float],
    ) -> float:
        if len(support_masteries) < 2:
            return 0.0
        first, second = support_masteries[:2]
        first_state = self.mastery_states[first]
        second_state = self.mastery_states[second]
        balance_bonus = max(0.0, 12.0 - 0.5 * abs(first_state.score - second_state.score))
        recent_pair_bonus = min(
            8.0,
            0.20 * min(reinforcement_deltas.get(first, 0.0), reinforcement_deltas.get(second, 0.0)),
        )
        pair_stage_bonus = 0.0
        composite_stage = self._composite_stage(support_masteries)
        if composite_stage == SectEvolutionStage.STRONG:
            pair_stage_bonus = 2.0
        elif composite_stage in {SectEvolutionStage.DISCOVERED, SectEvolutionStage.ESTABLISHED}:
            pair_stage_bonus = 6.0
        return round(
            max(
                0.0,
                min(
                    100.0,
                    min(tradition_scores.get(first, 0.0), tradition_scores.get(second, 0.0))
                    + balance_bonus
                    + recent_pair_bonus
                    + pair_stage_bonus,
                ),
            ),
            4,
        )

    def _derive_composite_identity(self, masteries: list[SectMasteryKind]) -> str | None:
        if len(masteries) < 2:
            return None
        first, second = masteries[:2]
        combo_names: dict[tuple[SectMasteryKind, SectMasteryKind], str] = {
            (SectMasteryKind.SWORD, SectMasteryKind.FIRE): "Blazing Blade Sect",
            (SectMasteryKind.SPEAR, SectMasteryKind.FIRE): "Blazing Lance Sect",
            (SectMasteryKind.SPEAR, SectMasteryKind.LIGHTNING): "Thunder Piercer Sect",
            (SectMasteryKind.SWORD, SectMasteryKind.BEAST): "Beast Riders",
            (SectMasteryKind.BOW, SectMasteryKind.WIND): "Tempest Archers",
            (SectMasteryKind.FIRE, SectMasteryKind.ALCHEMY): "Flame Forgers",
            (SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY): "Imperial Advisors",
            (SectMasteryKind.SHADOW, SectMasteryKind.BEAST): "Night Hunt Masters",
            (SectMasteryKind.SHADOW, SectMasteryKind.FIRE): "Ashen Veil Sect",
        }
        return combo_names.get((first, second)) or combo_names.get((second, first))

    def _mastery_identity_name(self, mastery: SectMasteryKind) -> str:
        labels = {
            SectMasteryKind.SWORD: "Sword Tradition",
            SectMasteryKind.FIRE: "Fire Tradition",
            SectMasteryKind.BEAST: "Beast Tradition",
            SectMasteryKind.SHADOW: "Shadow Tradition",
            SectMasteryKind.SCHOLAR: "Scholarly Tradition",
            SectMasteryKind.DIPLOMACY: "Diplomatic Tradition",
            SectMasteryKind.ALCHEMY: "Alchemical Tradition",
            SectMasteryKind.DEFENSE: "Defensive Tradition",
        }
        return labels.get(mastery, mastery.value.replace("_", " ").title())

    def _evolution_stage_rank(self, stage: SectEvolutionStage) -> int:
        ranks = {
            SectEvolutionStage.LATENT: 0,
            SectEvolutionStage.RISING: 1,
            SectEvolutionStage.STRONG: 2,
            SectEvolutionStage.DISCOVERED: 3,
            SectEvolutionStage.ESTABLISHED: 4,
        }
        return ranks[stage]

    # --- Buildings -------------------------------------------------------

    def add_building(self, building: Building) -> None:
        if any(b.name == building.name for b in self.buildings):
            raise DomainError(f"Sect '{self.name}' already has a building named '{building.name}'.")
        self.buildings.append(building)

    def upgrade_building(self, building_id: uuid.UUID) -> Building:
        """Spend Qi and increment the building's level."""
        building = next((b for b in self.buildings if b.id == building_id), None)
        if building is None:
            raise DomainError(f"Building {building_id} not found in sect '{self.name}'.")
        self.spend_qi(building.qi_cost_to_upgrade)
        building.level += 1
        return building
