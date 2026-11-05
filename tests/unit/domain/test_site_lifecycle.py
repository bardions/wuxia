import uuid

import pytest

from wuxia.domain.event_sourcing.events import RECORD_REVIEW_EVENT_KINDS
from wuxia.domain.sites.lifecycle import (
    HistoricalSite,
    SiteEvolution,
    SiteLifecycle,
    SiteLifecycleRejection,
    SiteLifecycleState,
    SiteOriginFacts,
    SiteOriginFamily,
    SiteOriginRejection,
)
from wuxia.domain.sites.source_predicates import VisibilityScope


@pytest.mark.parametrize(
    ("family", "kind", "facts", "expected"),
    [
        (
            SiteOriginFamily.DISASTER,
            "world.disaster.occurred",
            {"impact_state": "committed", "site_impact": "destruction"},
            SiteLifecycleState.RUINED,
        ),
        (
            SiteOriginFamily.DISCOVERY,
            "historical_site.origin.discovery",
            {"verification_state": "verified"},
            SiteLifecycleState.ACTIVE,
        ),
        (
            SiteOriginFamily.DISCOVERY,
            "historical_site.origin.discovery",
            {"verification_state": "verified", "site_state": "ruined"},
            SiteLifecycleState.RUINED,
        ),
        (
            SiteOriginFamily.COLLAPSE,
            "historical_site.origin.collapse",
            {"collapse_state": "committed", "terminal": True},
            SiteLifecycleState.RUINED,
        ),
        (
            SiteOriginFamily.WAR,
            "historical_site.origin.war",
            {"resolution_state": "committed", "site_impact": "damage"},
            SiteLifecycleState.DECLINING,
        ),
        (
            SiteOriginFamily.MIGRATION,
            "historical_site.origin.migration",
            {"settlement_state": "established"},
            SiteLifecycleState.ACTIVE,
        ),
    ],
)
def test_each_approved_origin_family_requires_explicit_canonical_facts(
    family, kind, facts, expected
):
    decision = SiteLifecycle.evaluate_origin(
        SiteOriginFacts(
            source_event_id=uuid.uuid4(),
            source_event_kind=kind,
            family=family,
            subject_id=uuid.uuid4(),
            region_id=uuid.uuid4(),
            origin_sect_id=uuid.uuid4(),
            visibility_scope=VisibilityScope.PRIVATE,
            source_facts=facts,
        )
    )

    assert decision.qualifies is True
    assert decision.initial_state is expected
    assert decision.site_kind is not None


def test_expedition_and_unverified_discovery_cannot_originate_a_site():
    base = dict(
        source_event_id=uuid.uuid4(),
        subject_id=uuid.uuid4(),
        region_id=uuid.uuid4(),
        origin_sect_id=uuid.uuid4(),
        visibility_scope=VisibilityScope.PRIVATE,
        source_facts={"verification_state": "claimed"},
    )
    expedition = SiteLifecycle.evaluate_origin(
        SiteOriginFacts(
            source_event_kind="expedition",
            family=SiteOriginFamily.DISCOVERY,
            **base,
        )
    )
    unverified = SiteLifecycle.evaluate_origin(
        SiteOriginFacts(
            source_event_kind="historical_site.origin.discovery",
            family=SiteOriginFamily.DISCOVERY,
            **base,
        )
    )

    assert expedition.rejection is SiteOriginRejection.SOURCE_KIND_MISMATCH
    assert unverified.rejection is SiteOriginRejection.INSUFFICIENT_SOURCE_FACTS


def test_review_lifecycle_events_cannot_originate_sites():
    decisions = [
        SiteLifecycle.evaluate_origin(
            SiteOriginFacts(
                source_event_id=uuid.uuid4(),
                source_event_kind=event_kind.value,
                family=SiteOriginFamily.DISCOVERY,
                subject_id=uuid.uuid4(),
                region_id=uuid.uuid4(),
                origin_sect_id=uuid.uuid4(),
                visibility_scope=VisibilityScope.PRIVATE,
                source_facts={"verification_state": "verified"},
            )
        )
        for event_kind in RECORD_REVIEW_EVENT_KINDS
    ]

    assert all(
        decision.rejection is SiteOriginRejection.SOURCE_KIND_MISMATCH
        for decision in decisions
    )


def test_evolution_ids_are_stable_and_invalid_transitions_are_rejected():
    source_id, site_id = uuid.uuid4(), uuid.uuid4()
    inputs = dict(
        site_id=site_id,
        source_event_id=source_id,
        source_family=SiteOriginFamily.DISASTER,
        from_state=SiteLifecycleState.ACTIVE,
        to_state=SiteLifecycleState.DECLINING,
        reason="Committed regional impact damaged the site.",
    )
    first = SiteLifecycle.evolve(**inputs)
    replay = SiteLifecycle.evolve(**inputs)

    assert isinstance(first, SiteEvolution)
    assert first == replay
    assert (
        SiteLifecycle.evolve(**{**inputs, "to_state": SiteLifecycleState.RECOVERED})
        is SiteLifecycleRejection.INVALID_TRANSITION
    )


def test_historical_site_aggregate_evolves_from_canonical_source():
    site = HistoricalSite(
        id=uuid.uuid4(),
        source_event_id=uuid.uuid4(),
        site_kind="battle_site",
        source_subject_id=uuid.uuid4(),
        region_id=uuid.uuid4(),
        origin_sect_id=uuid.uuid4(),
        origin_family=SiteOriginFamily.WAR,
        visibility_scope=VisibilityScope.PRIVATE,
        lifecycle_state=SiteLifecycleState.DECLINING,
        version=2,
    )

    evolution = site.evolve(
        source_event_id=uuid.uuid4(),
        to_state=SiteLifecycleState.RECOVERED,
        reason="Stewardship was restored by a committed event.",
    )

    assert isinstance(evolution, SiteEvolution)
    assert evolution.site_id == site.id
    assert evolution.from_state is SiteLifecycleState.DECLINING
    assert evolution.to_state is SiteLifecycleState.RECOVERED
    assert evolution.source_family is SiteOriginFamily.WAR
