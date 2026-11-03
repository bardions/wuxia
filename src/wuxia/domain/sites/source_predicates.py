"""Typed contracts for the archive-fire -> archive-ruin site projection.

The producer is explicit; no schedule invokes it. Profiles are source facts, never prose-derived.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from math import isfinite

from wuxia.domain.sect.models import SectMasteryKind


class DisasterType(StrEnum):
    ARCHIVE_FIRE = "archive_fire"


class ImpactState(StrEnum):
    PENDING = "pending"
    COMMITTED = "committed"
    REVERTED = "reverted"


class VisibilityScope(StrEnum):
    PRIVATE = "private"
    REGIONAL = "regional"
    WORLD = "world"


class DestructionLevel(StrEnum):
    NONE = "none"
    PARTIAL = "partial"
    TOTAL = "total"


class SiteDangerTier(StrEnum):
    MORTAL = "mortal"
    EARTH = "earth"
    SKY = "sky"
    IMMORTAL = "immortal"


class SiteKind(StrEnum):
    ARCHIVE_RUIN = "archive_ruin"


class ScarType(StrEnum):
    LOST_ARCHIVE = "lost_archive"


class SiteRejection(StrEnum):
    UNSUPPORTED_DISASTER_TYPE = "unsupported_disaster_type"
    IMPACT_NOT_COMMITTED = "impact_not_committed"
    MISSING_REGION = "missing_region"
    NO_DESTRUCTION = "no_destruction"
    DISASTER_MISMATCH = "disaster_mismatch"
    PUBLIC_EXPOSURE_UNCONFIRMED = "public_exposure_unconfirmed"


@dataclass(frozen=True)
class WorldDisasterOccurred:
    id: uuid.UUID
    disaster_type: DisasterType
    region_id: uuid.UUID | None
    site_id: uuid.UUID | None
    impact_state: ImpactState
    root_event_id: uuid.UUID
    visibility_scope: VisibilityScope = VisibilityScope.PRIVATE
    public_exposure: bool = False


@dataclass(frozen=True)
class KnowledgeLossProfile:
    discoveries_lost: tuple[uuid.UUID, ...] = ()
    fragments_survived: tuple[uuid.UUID, ...] = ()
    certainty: float = 1.0


@dataclass(frozen=True)
class SiteArtifactProfile:
    id: uuid.UUID
    name: str
    mastery_affinity: str
    prestige_value: float
    lore_summary: str
    lineage_fragment: str | None = None

    def __post_init__(self) -> None:
        if not self.name.strip() or not self.lore_summary.strip():
            raise ValueError("artifact name and lore summary must be non-empty")
        try:
            SectMasteryKind(self.mastery_affinity)
        except ValueError as exc:
            raise ValueError("artifact mastery affinity must use a canonical mastery id") from exc
        if not isfinite(self.prestige_value) or self.prestige_value < 0:
            raise ValueError("artifact prestige value must be finite and non-negative")


@dataclass(frozen=True)
class SiteResolutionProfile:
    """Explicit canonical ruin facts; absent profiles make a site non-resolvable."""

    site_name: str
    danger_tier: SiteDangerTier
    primary_affinity: str
    base_required_power: float
    discovered_at: datetime
    artifacts: tuple[SiteArtifactProfile, ...]
    investigation_progress: float
    schema_version: int = 1

    def __post_init__(self) -> None:
        if not self.site_name.strip():
            raise ValueError("site name must be non-empty")
        try:
            SectMasteryKind(self.primary_affinity)
        except ValueError as exc:
            raise ValueError("site affinity must use a canonical mastery id") from exc
        if not isfinite(self.base_required_power) or self.base_required_power <= 0:
            raise ValueError("base required power must be finite and positive")
        if self.discovered_at.tzinfo is None:
            raise ValueError("site discovered_at must be timezone-aware")
        if (
            not isfinite(self.investigation_progress)
            or not 0.0 <= self.investigation_progress <= 100.0
        ):
            raise ValueError("investigation progress must be between 0 and 100")
        if self.schema_version != 1:
            raise ValueError("unsupported site resolution profile version")

    def to_payload(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "site_name": self.site_name,
            "danger_tier": self.danger_tier.value,
            "primary_affinity": self.primary_affinity,
            "base_required_power": self.base_required_power,
            "discovered_at": self.discovered_at.isoformat(),
            "investigation_progress": self.investigation_progress,
            "artifacts": [
                {
                    "id": str(artifact.id),
                    "name": artifact.name,
                    "mastery_affinity": artifact.mastery_affinity,
                    "prestige_value": artifact.prestige_value,
                    "lore_summary": artifact.lore_summary,
                    "lineage_fragment": artifact.lineage_fragment,
                }
                for artifact in self.artifacts
            ],
        }


@dataclass(frozen=True)
class ArchiveDestroyed:
    archive_id: uuid.UUID
    root_disaster_id: uuid.UUID
    destruction_level: DestructionLevel
    records_lost: int = 0
    records_recovered: int = 0
    knowledge_loss_profile: KnowledgeLossProfile = KnowledgeLossProfile()
    resolution_profile: SiteResolutionProfile | None = None


@dataclass(frozen=True)
class ScarCandidate:
    scar_type: ScarType
    root_event_id: uuid.UUID
    recovery_possible: bool


@dataclass(frozen=True)
class WorldDisasterFacts:
    """Projection consumed by discovery, scar, chronicle, and rediscovery engines."""

    disaster_id: uuid.UUID
    affected_site: uuid.UUID | None
    affected_discoveries: tuple[uuid.UUID, ...] = ()
    affected_characters: tuple[uuid.UUID, ...] = ()
    affected_traditions: tuple[str, ...] = ()
    fragment_candidates: tuple[uuid.UUID, ...] = ()
    scar_candidates: tuple[ScarCandidate, ...] = ()


@dataclass(frozen=True)
class SiteCandidate:
    source_event_id: uuid.UUID
    site_kind: SiteKind
    source_subject_id: uuid.UUID
    region_id: uuid.UUID
    visibility_scope: VisibilityScope
    resolution_profile: SiteResolutionProfile | None = None

    @property
    def stable_key(self) -> tuple[uuid.UUID, str, uuid.UUID]:
        return (self.source_event_id, self.site_kind.value, self.source_subject_id)


def evaluate_archive_fire(
    disaster: WorldDisasterOccurred, impact: ArchiveDestroyed
) -> SiteCandidate | SiteRejection:
    if disaster.disaster_type is not DisasterType.ARCHIVE_FIRE:
        return SiteRejection.UNSUPPORTED_DISASTER_TYPE
    if impact.root_disaster_id != disaster.id:
        return SiteRejection.DISASTER_MISMATCH
    if disaster.impact_state is not ImpactState.COMMITTED:
        return SiteRejection.IMPACT_NOT_COMMITTED
    if disaster.region_id is None:
        return SiteRejection.MISSING_REGION
    if impact.destruction_level is DestructionLevel.NONE:
        return SiteRejection.NO_DESTRUCTION
    if disaster.visibility_scope is not VisibilityScope.PRIVATE and not disaster.public_exposure:
        return SiteRejection.PUBLIC_EXPOSURE_UNCONFIRMED
    return SiteCandidate(
        source_event_id=disaster.id,
        site_kind=SiteKind.ARCHIVE_RUIN,
        source_subject_id=impact.archive_id,
        region_id=disaster.region_id,
        visibility_scope=disaster.visibility_scope,
        resolution_profile=impact.resolution_profile,
    )


def derive_scar_candidates(
    disaster: WorldDisasterOccurred, impact: ArchiveDestroyed
) -> tuple[ScarCandidate, ...]:
    """A scar forms only from committed loss, never from the fire event alone."""
    if disaster.impact_state is not ImpactState.COMMITTED or impact.root_disaster_id != disaster.id:
        return ()
    profile = impact.knowledge_loss_profile
    if impact.records_lost <= 0 and not profile.discoveries_lost:
        return ()
    return (
        ScarCandidate(
            scar_type=ScarType.LOST_ARCHIVE,
            root_event_id=disaster.root_event_id,
            recovery_possible=bool(profile.fragments_survived or impact.records_recovered > 0),
        ),
    )


def project_disaster_facts(
    disaster: WorldDisasterOccurred, impact: ArchiveDestroyed
) -> WorldDisasterFacts:
    profile = impact.knowledge_loss_profile
    return WorldDisasterFacts(
        disaster_id=disaster.id,
        affected_site=disaster.site_id,
        affected_discoveries=profile.discoveries_lost,
        fragment_candidates=profile.fragments_survived,
        scar_candidates=derive_scar_candidates(disaster, impact),
    )
