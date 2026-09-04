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
from datetime import datetime
from enum import StrEnum

from wuxia.core.exceptions import DomainError, InsufficientQiError

# Qi decay constant.  Override via settings in application layer if needed.
_QI_DECAY_RATE: float = 0.01


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class SectTier(StrEnum):
    MORTAL   = "mortal"
    EARTH    = "earth"
    SKY      = "sky"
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


class SectMasteryKind(StrEnum):
    SWORD = "sword"
    FIRE = "fire"
    BEAST = "beast"
    SHADOW = "shadow"
    SCHOLAR = "scholar"
    DIPLOMACY = "diplomacy"
    ALCHEMY = "alchemy"
    DEFENSE = "defense"


@dataclass(frozen=True)
class SectMasteryState:
    kind: SectMasteryKind
    score: float
    stage: SectEvolutionStage
    last_reinforced_at: datetime | None = None


@dataclass(frozen=True)
class SectIdentitySummary:
    dominant_masteries: tuple[SectMasteryKind, ...] = ()
    composite_identity: str | None = None
    stage: SectEvolutionStage = SectEvolutionStage.LATENT


class BuildingType(StrEnum):
    TRAINING_HALL      = "training_hall"
    MEDITATION_CHAMBER = "meditation_chamber"
    LIBRARY            = "library"
    FORGE              = "forge"
    GARDEN             = "garden"
    TREASURY           = "treasury"


# ---------------------------------------------------------------------------
# Child entity
# ---------------------------------------------------------------------------

@dataclass
class Building:
    """A physical structure inside the sect. Owned by Sect."""
    id:                 uuid.UUID
    sect_id:            uuid.UUID
    name:               str
    building_type:      BuildingType
    level:              int
    qi_cost_to_upgrade: float
    is_active:          bool
    built_at:           datetime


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
    id:                uuid.UUID
    player_id:         uuid.UUID
    name:              str
    tier:              SectTier
    qi_current:        float
    qi_lifetime_total: float
    qi_last_updated:   datetime
    created_at:        datetime
    buildings:         list[Building] = field(default_factory=list)
    momentum_current:  float = 0.0
    momentum_cap:      float = 100.0
    momentum_last_updated: datetime | None = None
    specialization: SectSpecialization = SectSpecialization.BALANCED
    specialization_tier: SectSpecializationTier = SectSpecializationTier.FOUNDER
    specialization_history: list[tuple[SectSpecialization, datetime, str | None]] = field(default_factory=list)
    mastery_states: dict[SectMasteryKind, SectMasteryState] = field(default_factory=dict)
    identity_summary: SectIdentitySummary = field(default_factory=SectIdentitySummary)

    # --- Qi state --------------------------------------------------------

    def add_qi(self, amount: float) -> None:
        """Credit raw Qi from a player activity."""
        if amount < 0:
            raise DomainError("Qi amount must be non-negative.")
        self.qi_current        = round(self.qi_current + amount, 4)
        self.qi_lifetime_total = round(self.qi_lifetime_total + amount, 4)
        self.qi_last_updated   = datetime.utcnow()

    def spend_qi(self, amount: float) -> None:
        """Debit Qi for a sect operation. Raises InsufficientQiError if low."""
        if self.qi_current < amount:
            raise InsufficientQiError(
                f"Sect '{self.name}' has {self.qi_current:.2f} Qi "
                f"but {amount:.2f} was requested."
            )
        self.qi_current      = round(self.qi_current - amount, 4)
        self.qi_last_updated = datetime.utcnow()

    def apply_decay(self, elapsed_seconds: float, rate: float = _QI_DECAY_RATE) -> None:
        """
        Apply exponential Qi decay: Q(t) = Q₀ · e^(−rate · t).
        Call once per simulation tick with real elapsed wall-clock seconds.
        """
        decayed = self.qi_current * math.exp(-rate * elapsed_seconds)
        self.qi_current      = round(max(decayed, 0.0), 4)
        self.qi_last_updated = datetime.utcnow()

    # --- Momentum state ---------------------------------------------------

    def add_momentum(self, amount: float) -> None:
        """Increase the sect's daily momentum within the hard cap."""
        if amount < 0:
            raise DomainError("Momentum amount must be non-negative.")
        self.momentum_current = round(min(self.momentum_cap, self.momentum_current + amount), 4)
        self.momentum_last_updated = datetime.utcnow()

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
        self.momentum_last_updated = datetime.utcnow()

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
        self.specialization_history.append((specialization, datetime.utcnow(), None))
        return self.specialization

    def change_specialization(
        self,
        specialization: SectSpecialization,
        *,
        reason: str | None = None,
    ) -> SectSpecialization:
        """Apply a specialization change only when the sect has enough historical evidence."""
        if self.current_specialization_evidence() <= 0 and self.specialization == SectSpecialization.BALANCED:
            raise DomainError(
                "Sect specialization change requires prior specialization history or clear evidence. "
                "Choose a specialization first and build identity through events and relationships."
            )
        self.specialization = specialization
        self.specialization_history.append((specialization, datetime.utcnow(), reason))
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
                f"Sect '{self.name}' has already reached the highest specialization tier: {self.specialization_tier}."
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
        timestamp = now or datetime.utcnow()
        previous = self.mastery_states.get(
            mastery,
            SectMasteryState(
                kind=mastery,
                score=0.0,
                stage=SectEvolutionStage.LATENT,
                last_reinforced_at=None,
            ),
        )
        score = round(min(100.0, previous.score + delta), 4)
        stage = self._stage_for_mastery_score(score)
        updated = SectMasteryState(
            kind=mastery,
            score=score,
            stage=stage,
            last_reinforced_at=timestamp,
        )
        self.mastery_states[mastery] = updated
        self.identity_summary = self._update_identity_summary(timestamp)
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
        timestamp = now or datetime.utcnow()
        previous = self.mastery_states.get(
            mastery,
            SectMasteryState(
                kind=mastery,
                score=0.0,
                stage=SectEvolutionStage.LATENT,
                last_reinforced_at=None,
            ),
        )
        score = round(max(0.0, previous.score - delta), 4)
        stage = self._stage_for_mastery_score(score)
        updated = SectMasteryState(
            kind=mastery,
            score=score,
            stage=stage,
            last_reinforced_at=previous.last_reinforced_at,
        )
        self.mastery_states[mastery] = updated
        self.identity_summary = self._update_identity_summary(timestamp)
        return updated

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

    def _update_identity_summary(self, now: datetime) -> SectIdentitySummary:
        active = sorted(
            (
                state.kind
                for state in self.mastery_states.values()
                if state.score >= 40.0
            ),
            key=lambda mastery: self.mastery_states[mastery].score,
            reverse=True,
        )
        composite = self._derive_composite_identity(active)
        stage = SectEvolutionStage.LATENT
        if active:
            stage = max(
                (self.mastery_states[mastery].stage for mastery in active),
                key=self._evolution_stage_rank,
            )
        return SectIdentitySummary(
            dominant_masteries=tuple(active),
            composite_identity=composite,
            stage=stage,
        )

    def _derive_composite_identity(self, masteries: list[SectMasteryKind]) -> str | None:
        if len(masteries) < 2:
            return None
        pair = tuple(masteries[:2])
        combo_names: dict[tuple[SectMasteryKind, SectMasteryKind], str] = {
            (SectMasteryKind.SWORD, SectMasteryKind.FIRE): "Blazing Blade Sect",
            (SectMasteryKind.SWORD, SectMasteryKind.BEAST): "Beast Riders",
            (SectMasteryKind.FIRE, SectMasteryKind.ALCHEMY): "Flame Forgers",
            (SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY): "Imperial Advisors",
            (SectMasteryKind.SHADOW, SectMasteryKind.BEAST): "Night Hunt Masters",
        }
        return combo_names.get(pair) or combo_names.get((pair[1], pair[0]))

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
            raise DomainError(
                f"Sect '{self.name}' already has a building named '{building.name}'."
            )
        self.buildings.append(building)

    def upgrade_building(self, building_id: uuid.UUID) -> Building:
        """Spend Qi and increment the building's level."""
        building = next((b for b in self.buildings if b.id == building_id), None)
        if building is None:
            raise DomainError(f"Building {building_id} not found in sect '{self.name}'.")
        self.spend_qi(building.qi_cost_to_upgrade)
        building.level += 1
        return building
