"""Canonical origin predicates and lifecycle rules for Historical Sites V1."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from wuxia.domain.event_sourcing.events import RECORD_REVIEW_EVENT_KINDS
from wuxia.domain.sites.source_predicates import VisibilityScope


class SiteOriginFamily(StrEnum):
    DISASTER = "disaster"
    DISCOVERY = "discovery"
    COLLAPSE = "collapse"
    WAR = "war"
    MIGRATION = "migration"


class SiteLifecycleState(StrEnum):
    ACTIVE = "active"
    DECLINING = "declining"
    RUINED = "ruined"
    LOST = "lost"
    RECOVERED = "recovered"


class SiteOriginRejection(StrEnum):
    SOURCE_KIND_MISMATCH = "source_kind_mismatch"
    INSUFFICIENT_SOURCE_FACTS = "insufficient_source_facts"
    PRIVATE_ORIGIN_REQUIRED = "private_origin_required"
    PUBLIC_EXPOSURE_REQUIRED = "public_exposure_required"


class SiteLifecycleRejection(StrEnum):
    INVALID_TRANSITION = "invalid_transition"
    SOURCE_EVENT_REQUIRED = "source_event_required"


@dataclass(frozen=True)
class SiteOriginFacts:
    source_event_id: uuid.UUID
    source_event_kind: str
    family: SiteOriginFamily
    subject_id: uuid.UUID
    region_id: uuid.UUID
    origin_sect_id: uuid.UUID | None
    visibility_scope: VisibilityScope
    source_facts: dict[str, Any]
    public_exposure: bool = False


@dataclass(frozen=True)
class SiteOriginDecision:
    qualifies: bool
    rejection: SiteOriginRejection | None
    site_kind: str | None = None
    initial_state: SiteLifecycleState | None = None


@dataclass(frozen=True)
class SiteEvolution:
    id: uuid.UUID
    site_id: uuid.UUID
    source_event_id: uuid.UUID
    from_state: SiteLifecycleState | None
    to_state: SiteLifecycleState
    source_family: SiteOriginFamily
    reason: str


@dataclass(frozen=True)
class HistoricalSite:
    id: uuid.UUID
    source_event_id: uuid.UUID
    site_kind: str
    source_subject_id: uuid.UUID
    region_id: uuid.UUID
    origin_sect_id: uuid.UUID | None
    origin_family: SiteOriginFamily
    visibility_scope: VisibilityScope
    lifecycle_state: SiteLifecycleState
    version: int

    def evolve(
        self,
        *,
        source_event_id: uuid.UUID,
        to_state: SiteLifecycleState,
        reason: str,
    ) -> SiteEvolution | SiteLifecycleRejection:
        return SiteLifecycle.evolve(
            site_id=self.id,
            source_event_id=source_event_id,
            source_family=self.origin_family,
            from_state=self.lifecycle_state,
            to_state=to_state,
            reason=reason,
        )


_SOURCE_KINDS = {
    SiteOriginFamily.DISASTER: "world.disaster.occurred",
    SiteOriginFamily.DISCOVERY: "historical_site.origin.discovery",
    SiteOriginFamily.COLLAPSE: "historical_site.origin.collapse",
    SiteOriginFamily.WAR: "historical_site.origin.war",
    SiteOriginFamily.MIGRATION: "historical_site.origin.migration",
}

_SITE_KINDS = {
    SiteOriginFamily.DISASTER: "disaster_site",
    SiteOriginFamily.DISCOVERY: "discovery_site",
    SiteOriginFamily.COLLAPSE: "collapsed_site",
    SiteOriginFamily.WAR: "battle_site",
    SiteOriginFamily.MIGRATION: "settlement_site",
}

_TRANSITIONS = {
    SiteLifecycleState.ACTIVE: {
        SiteLifecycleState.DECLINING,
        SiteLifecycleState.RUINED,
        SiteLifecycleState.LOST,
    },
    SiteLifecycleState.DECLINING: {
        SiteLifecycleState.ACTIVE,
        SiteLifecycleState.RUINED,
        SiteLifecycleState.LOST,
        SiteLifecycleState.RECOVERED,
    },
    SiteLifecycleState.RUINED: {
        SiteLifecycleState.LOST,
        SiteLifecycleState.RECOVERED,
    },
    SiteLifecycleState.LOST: {SiteLifecycleState.RECOVERED},
    SiteLifecycleState.RECOVERED: {
        SiteLifecycleState.ACTIVE,
        SiteLifecycleState.DECLINING,
        SiteLifecycleState.RUINED,
        SiteLifecycleState.LOST,
    },
}


class SiteLifecycle:
    """Pure, replay-stable lifecycle transition policy."""

    @staticmethod
    def evaluate_origin(facts: SiteOriginFacts) -> SiteOriginDecision:
        if facts.source_event_kind in {kind.value for kind in RECORD_REVIEW_EVENT_KINDS}:
            return SiteOriginDecision(False, SiteOriginRejection.SOURCE_KIND_MISMATCH)
        if facts.source_event_kind != _SOURCE_KINDS[facts.family]:
            return SiteOriginDecision(False, SiteOriginRejection.SOURCE_KIND_MISMATCH)
        if facts.visibility_scope is VisibilityScope.PRIVATE and facts.origin_sect_id is None:
            return SiteOriginDecision(False, SiteOriginRejection.PRIVATE_ORIGIN_REQUIRED)
        if facts.visibility_scope is not VisibilityScope.PRIVATE and not facts.public_exposure:
            return SiteOriginDecision(False, SiteOriginRejection.PUBLIC_EXPOSURE_REQUIRED)

        source = facts.source_facts
        state: SiteLifecycleState | None = None
        if facts.family is SiteOriginFamily.DISASTER and source.get("impact_state") == "committed":
            impact = source.get("site_impact")
            state = {
                "damage": SiteLifecycleState.DECLINING,
                "destruction": SiteLifecycleState.RUINED,
            }.get(impact) if isinstance(impact, str) else None
        elif (
            facts.family is SiteOriginFamily.DISCOVERY
            and source.get("verification_state") == "verified"
        ):
            raw_state = source.get("site_state", SiteLifecycleState.ACTIVE.value)
            if raw_state in {
                SiteLifecycleState.ACTIVE.value,
                SiteLifecycleState.RUINED.value,
            }:
                state = SiteLifecycleState(raw_state)
        elif (
            facts.family is SiteOriginFamily.COLLAPSE
            and source.get("collapse_state") == "committed"
            and source.get("terminal") is True
        ):
            state = SiteLifecycleState.RUINED
        elif facts.family is SiteOriginFamily.WAR and source.get("resolution_state") == "committed":
            impact = source.get("site_impact")
            state = {
                "damage": SiteLifecycleState.DECLINING,
                "destruction": SiteLifecycleState.RUINED,
            }.get(impact) if isinstance(impact, str) else None
        elif (
            facts.family is SiteOriginFamily.MIGRATION
            and source.get("settlement_state") == "established"
        ):
            state = SiteLifecycleState.ACTIVE

        if state is None:
            return SiteOriginDecision(False, SiteOriginRejection.INSUFFICIENT_SOURCE_FACTS)
        return SiteOriginDecision(
            True,
            None,
            site_kind=_SITE_KINDS[facts.family],
            initial_state=state,
        )

    @staticmethod
    def evolve(
        *,
        site_id: uuid.UUID,
        source_event_id: uuid.UUID | None,
        source_family: SiteOriginFamily,
        from_state: SiteLifecycleState | None,
        to_state: SiteLifecycleState,
        reason: str,
    ) -> SiteEvolution | SiteLifecycleRejection:
        if source_event_id is None:
            return SiteLifecycleRejection.SOURCE_EVENT_REQUIRED
        if not reason.strip():
            return SiteLifecycleRejection.INVALID_TRANSITION
        if from_state is not None and to_state not in _TRANSITIONS[from_state]:
            return SiteLifecycleRejection.INVALID_TRANSITION
        evolution_id = uuid.uuid5(
            source_event_id,
            f"historical-site-evolution-v1:{site_id}:{to_state.value}",
        )
        return SiteEvolution(
            id=evolution_id,
            site_id=site_id,
            source_event_id=source_event_id,
            from_state=from_state,
            to_state=to_state,
            source_family=source_family,
            reason=reason.strip(),
        )
