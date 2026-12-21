"""
World event hierarchy.

All world actions are expressed as immutable events and appended to the store.
Gameplay decisions remain deterministic and rule-based; events only record facts.
"""

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import Any


class EventKind(StrEnum):
    STORY_THREAD_RESOLVED = "story.thread.resolved"
    STORY_THREAD_SUPERSEDED = "story.thread.superseded"
    DAILY_AGENT_ACTION = "daily.agent.action"
    RECORD_REVIEW_REQUESTED = "founding.record_review.requested"
    RECORD_REVIEW_COMPLETED = "founding.record_review.completed"
    RECORD_REVIEW_BLOCKED = "founding.record_review.blocked"
    RECORD_REVIEW_ABANDONED = "founding.record_review.abandoned"
    TREATY_FULFILLED = "diplomacy.treaty_fulfilled"
    TRAINING = "training"
    EXPLORATION = "exploration"
    CONFLICT = "conflict"
    PROMOTION = "promotion"
    BREAKTHROUGH = "breakthrough"
    INVESTIGATION = "investigation"
    EXPEDITION = "expedition"
    DISCOVERY = "discovery"
    SITE_CREATED = "historical_site.created"
    SITE_EVOLVED = "historical_site.evolved"
    SITE_HAZARD_RECORDED = "historical_site.hazard_recorded"
    SURVIVAL_RETREAT_RESOLVED = "survival.safe_retreat.resolved"
    PHYSICAL_CHALLENGE_RESOLVED = "training.physical_challenge.resolved"
    SITE_ORIGIN_DISCOVERY = "historical_site.origin.discovery"
    SITE_ORIGIN_COLLAPSE = "historical_site.origin.collapse"
    SITE_ORIGIN_WAR = "historical_site.origin.war"
    SITE_ORIGIN_MIGRATION = "historical_site.origin.migration"
    VERIFIED_DISCOVERY = "discovery.verified"
    SECT_COLLAPSE = "sect.collapse"
    WAR_RESOLVED = "war.resolved"
    MIGRATION_SETTLED = "migration.settled"
    DISCOVERY_LIFECYCLE = "discovery.lifecycle.transition"
    DISCOVERY_FORGOTTEN = "discovery.forgotten"
    DISCOVERY_FRAGMENT_RECORDED = "discovery.fragment.recorded"
    DISCOVERY_RECOVERY_EVIDENCE = "discovery.recovery.evidence"
    DISCOVERY_HYPOTHESIS = "discovery.hypothesis"
    DISCOVERY_MILESTONE = "discovery.milestone"
    DISCOVERY_REDISCOVERED = "discovery.rediscovered"
    DISCOVERY_CONTEST_CANDIDATE = "discovery.contest.candidate"
    DISCOVERY_CONTEST_RESOLUTION_EVIDENCE = "discovery.contest.resolution.evidence"
    DISCOVERY_CONTEST_CONSENSUS_EVIDENCE = "discovery.contest.resolution.consensus"
    DISCOVERY_CONTEST_DISPUTE_EVIDENCE = "discovery.contest.resolution.permanent_dispute"
    DISCOVERY_CONTEST_SCHISM_EVIDENCE = "discovery.contest.resolution.schism"
    DISCOVERY_CONTEST_SYNTHESIS_EVIDENCE = "discovery.contest.resolution.synthesis"
    DISCOVERY_CONTEST_RESOLVED = "discovery.contest.resolved"
    LEGENDARY_DISCOVERY_EVALUATED = "legendary_discovery.evaluated"
    WORLD_HISTORY_EVIDENCE_RECORDED = "world.history.evidence.recorded"
    WORLD_HISTORY_LEGACY_PROJECTED = "world.history.legacy.projected"
    WORLD_HISTORY_IMPACT_PROJECTED = "world.history.impact.projected"
    WORLD_GENERATION_OPENED = "world.generation.opened"
    WORLD_DISASTER_OCCURRED = "world.disaster.occurred"
    ARCHIVE_DESTROYED = "world.disaster.archive_destroyed"


RECORD_REVIEW_EVENT_KINDS = frozenset(
    {
        EventKind.RECORD_REVIEW_REQUESTED,
        EventKind.RECORD_REVIEW_COMPLETED,
        EventKind.RECORD_REVIEW_BLOCKED,
        EventKind.RECORD_REVIEW_ABANDONED,
    }
)


@dataclass(frozen=True)
class EventMetadata:
    """Envelope metadata for every world event."""

    event_id: uuid.UUID
    stream_id: uuid.UUID  # aggregate/stream identity (usually sect_id)
    actor_id: uuid.UUID
    sect_id: uuid.UUID
    occurred_at: datetime
    simulation_date: date | None = None
    stream_version: int | None = None
    correlation_id: uuid.UUID | None = None
    causation_id: uuid.UUID | None = None
    version: int = 1


@dataclass(frozen=True, kw_only=True)
class WorldEvent:
    """Base event type for all world actions."""

    kind: EventKind
    meta: EventMetadata
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class TrainingEvent(WorldEvent):
    kind: EventKind = EventKind.TRAINING


@dataclass(frozen=True, kw_only=True)
class SiteHazardRecordedEvent(WorldEvent):
    kind: EventKind = EventKind.SITE_HAZARD_RECORDED


@dataclass(frozen=True, kw_only=True)
class SurvivalRetreatResolvedEvent(WorldEvent):
    kind: EventKind = EventKind.SURVIVAL_RETREAT_RESOLVED


@dataclass(frozen=True, kw_only=True)
class PhysicalChallengeResolvedEvent(WorldEvent):
    kind: EventKind = EventKind.PHYSICAL_CHALLENGE_RESOLVED


@dataclass(frozen=True, kw_only=True)
class StoryThreadResolvedEvent(WorldEvent):
    kind: EventKind = EventKind.STORY_THREAD_RESOLVED


@dataclass(frozen=True, kw_only=True)
class StoryThreadSupersededEvent(WorldEvent):
    kind: EventKind = EventKind.STORY_THREAD_SUPERSEDED


@dataclass(frozen=True, kw_only=True)
class DailyAgentActionEvent(WorldEvent):
    kind: EventKind = EventKind.DAILY_AGENT_ACTION


@dataclass(frozen=True, kw_only=True)
class RecordReviewRequestedEvent(WorldEvent):
    kind: EventKind = EventKind.RECORD_REVIEW_REQUESTED


@dataclass(frozen=True, kw_only=True)
class RecordReviewCompletedEvent(WorldEvent):
    kind: EventKind = EventKind.RECORD_REVIEW_COMPLETED


@dataclass(frozen=True, kw_only=True)
class RecordReviewBlockedEvent(WorldEvent):
    kind: EventKind = EventKind.RECORD_REVIEW_BLOCKED


@dataclass(frozen=True, kw_only=True)
class RecordReviewAbandonedEvent(WorldEvent):
    kind: EventKind = EventKind.RECORD_REVIEW_ABANDONED


@dataclass(frozen=True, kw_only=True)
class TreatyFulfilledEvent(WorldEvent):
    kind: EventKind = EventKind.TREATY_FULFILLED


@dataclass(frozen=True, kw_only=True)
class ExplorationEvent(WorldEvent):
    kind: EventKind = EventKind.EXPLORATION


@dataclass(frozen=True, kw_only=True)
class ConflictEvent(WorldEvent):
    kind: EventKind = EventKind.CONFLICT


@dataclass(frozen=True, kw_only=True)
class PromotionEvent(WorldEvent):
    kind: EventKind = EventKind.PROMOTION


@dataclass(frozen=True, kw_only=True)
class BreakthroughEvent(WorldEvent):
    kind: EventKind = EventKind.BREAKTHROUGH


@dataclass(frozen=True, kw_only=True)
class InvestigationEvent(WorldEvent):
    kind: EventKind = EventKind.INVESTIGATION


@dataclass(frozen=True, kw_only=True)
class ExpeditionResolvedEvent(WorldEvent):
    kind: EventKind = EventKind.EXPEDITION


@dataclass(frozen=True, kw_only=True)
class CanonicalDiscoveryEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY


@dataclass(frozen=True, kw_only=True)
class SiteCreatedEvent(WorldEvent):
    kind: EventKind = EventKind.SITE_CREATED


@dataclass(frozen=True, kw_only=True)
class SiteEvolutionEvent(WorldEvent):
    kind: EventKind = EventKind.SITE_EVOLVED


@dataclass(frozen=True, kw_only=True)
class VerifiedDiscoverySiteOriginEvent(WorldEvent):
    kind: EventKind = EventKind.SITE_ORIGIN_DISCOVERY


@dataclass(frozen=True, kw_only=True)
class SectCollapseSiteOriginEvent(WorldEvent):
    kind: EventKind = EventKind.SITE_ORIGIN_COLLAPSE


@dataclass(frozen=True, kw_only=True)
class WarSiteOriginEvent(WorldEvent):
    kind: EventKind = EventKind.SITE_ORIGIN_WAR


@dataclass(frozen=True, kw_only=True)
class MigrationSiteOriginEvent(WorldEvent):
    kind: EventKind = EventKind.SITE_ORIGIN_MIGRATION


@dataclass(frozen=True, kw_only=True)
class VerifiedDiscoveryEvent(WorldEvent):
    kind: EventKind = EventKind.VERIFIED_DISCOVERY


@dataclass(frozen=True, kw_only=True)
class SectCollapseEvent(WorldEvent):
    kind: EventKind = EventKind.SECT_COLLAPSE


@dataclass(frozen=True, kw_only=True)
class WarResolvedEvent(WorldEvent):
    kind: EventKind = EventKind.WAR_RESOLVED


@dataclass(frozen=True, kw_only=True)
class MigrationSettledEvent(WorldEvent):
    kind: EventKind = EventKind.MIGRATION_SETTLED


@dataclass(frozen=True, kw_only=True)
class LostDiscoveryTransitionEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_LIFECYCLE


@dataclass(frozen=True, kw_only=True)
class DiscoveryForgottenEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_FORGOTTEN


@dataclass(frozen=True, kw_only=True)
class DiscoveryFragmentRecordedEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_FRAGMENT_RECORDED


@dataclass(frozen=True, kw_only=True)
class DiscoveryRecoveryEvidenceEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_RECOVERY_EVIDENCE


@dataclass(frozen=True, kw_only=True)
class DiscoveryHypothesisEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_HYPOTHESIS


@dataclass(frozen=True, kw_only=True)
class DiscoveryMilestoneEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_MILESTONE


@dataclass(frozen=True, kw_only=True)
class DiscoveryRediscoveredEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_REDISCOVERED


@dataclass(frozen=True, kw_only=True)
class DiscoveryContestCandidateEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_CONTEST_CANDIDATE


@dataclass(frozen=True, kw_only=True)
class DiscoveryContestResolutionEvidenceEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_CONTEST_RESOLUTION_EVIDENCE


@dataclass(frozen=True, kw_only=True)
class DiscoveryContestConsensusEvidenceEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_CONTEST_CONSENSUS_EVIDENCE


@dataclass(frozen=True, kw_only=True)
class DiscoveryContestDisputeEvidenceEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_CONTEST_DISPUTE_EVIDENCE


@dataclass(frozen=True, kw_only=True)
class DiscoveryContestSchismEvidenceEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_CONTEST_SCHISM_EVIDENCE


@dataclass(frozen=True, kw_only=True)
class DiscoveryContestSynthesisEvidenceEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_CONTEST_SYNTHESIS_EVIDENCE


@dataclass(frozen=True, kw_only=True)
class DiscoveryContestResolvedEvent(WorldEvent):
    kind: EventKind = EventKind.DISCOVERY_CONTEST_RESOLVED


@dataclass(frozen=True, kw_only=True)
class LegendaryDiscoveryEvaluatedEvent(WorldEvent):
    kind: EventKind = EventKind.LEGENDARY_DISCOVERY_EVALUATED


@dataclass(frozen=True, kw_only=True)
class WorldHistoryEvidenceRecordedEvent(WorldEvent):
    kind: EventKind = EventKind.WORLD_HISTORY_EVIDENCE_RECORDED


@dataclass(frozen=True, kw_only=True)
class WorldHistoryLegacyProjectedEvent(WorldEvent):
    kind: EventKind = EventKind.WORLD_HISTORY_LEGACY_PROJECTED


@dataclass(frozen=True, kw_only=True)
class WorldHistoryImpactProjectedEvent(WorldEvent):
    kind: EventKind = EventKind.WORLD_HISTORY_IMPACT_PROJECTED


@dataclass(frozen=True, kw_only=True)
class WorldGenerationOpenedEvent(WorldEvent):
    kind: EventKind = EventKind.WORLD_GENERATION_OPENED


@dataclass(frozen=True, kw_only=True)
class WorldDisasterOccurredEvent(WorldEvent):
    kind: EventKind = EventKind.WORLD_DISASTER_OCCURRED


@dataclass(frozen=True, kw_only=True)
class ArchiveDestroyedEvent(WorldEvent):
    kind: EventKind = EventKind.ARCHIVE_DESTROYED
