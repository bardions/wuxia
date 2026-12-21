"""Source-backed recognition of a site's recorded origin, not hazard mitigation."""

import uuid

from wuxia.domain.sites.lifecycle import SiteLifecycle, SiteOriginFacts, SiteOriginFamily
from wuxia.domain.sites.source_predicates import VisibilityScope


def source_detection_threshold(raw: dict[str, object]) -> int:
    value = raw.get("perception_difficulty")
    if type(value) is not int or not 0 <= value <= 100:
        raise ValueError("Canonical source requires explicit Perception difficulty (0-100).")
    return value


def active_site_hazard_fact(
    *,
    source_event_id: uuid.UUID,
    source_event_kind: str,
    source_sect_id: uuid.UUID,
    source_payload: dict[str, object],
    sect_id: uuid.UUID,
    site_id: uuid.UUID,
    subject_id: uuid.UUID,
    region_id: uuid.UUID,
    visibility_scope: str,
) -> dict[str, object]:
    raw = source_payload.get("site_hazard_facts")
    if (
        source_event_kind != "historical_site.hazard_recorded"
        or source_sect_id != sect_id
        or not isinstance(raw, dict)
        or raw.get("site_id") != str(site_id)
        or raw.get("subject_id") != str(subject_id)
        or raw.get("region_id") != str(region_id)
        or raw.get("origin_sect_id") != str(sect_id)
        or raw.get("visibility_scope") != visibility_scope
        or raw.get("hazard_type") != "unstable_passage"
        or raw.get("active") is not True
        or type(raw.get("public_exposure")) is not bool
        or (visibility_scope != "private" and raw.get("public_exposure") is not True)
    ):
        raise ValueError("Detection requires an explicit active same-sect site hazard.")
    VisibilityScope(visibility_scope)
    threshold = source_detection_threshold(raw)
    return {
        "schema_version": 1,
        "fact_type": "active_site_hazard",
        "source_event_id": str(source_event_id),
        "subject_id": str(subject_id),
        "site_id": str(site_id),
        "source_facts": {
            "hazard_type": "unstable_passage",
            "active": True,
            "perception_difficulty": threshold,
        },
    }


def site_origin_detection_fact(
    *,
    source_event_id: uuid.UUID,
    source_event_kind: str,
    source_sect_id: uuid.UUID,
    source_payload: dict[str, object],
    sect_id: uuid.UUID,
    subject_id: uuid.UUID,
    region_id: uuid.UUID,
    origin_family: str,
    visibility_scope: str,
) -> dict[str, object]:
    """Allow only qualifying canonical origin facts for this exact owner/site."""
    raw = source_payload.get("site_origin_facts")
    if source_sect_id != sect_id or not isinstance(raw, dict):
        raise ValueError("Detection requires a same-sect structured site origin.")
    if (
        raw.get("subject_id") != str(subject_id)
        or raw.get("region_id") != str(region_id)
        or raw.get("origin_sect_id") != str(sect_id)
        or raw.get("family") != origin_family
        or raw.get("visibility_scope") != visibility_scope
        or type(raw.get("public_exposure", False)) is not bool
    ):
        raise ValueError("Detection source does not match the site's canonical origin.")
    family = SiteOriginFamily(origin_family)
    if family is SiteOriginFamily.DISCOVERY and not isinstance(
        raw.get("site_state", "active"), str
    ):
        raise ValueError("Detection source has an invalid discovery state.")
    decision = SiteLifecycle.evaluate_origin(
        SiteOriginFacts(
            source_event_id=source_event_id,
            source_event_kind=source_event_kind,
            family=family,
            subject_id=subject_id,
            region_id=region_id,
            origin_sect_id=sect_id,
            visibility_scope=VisibilityScope(visibility_scope),
            source_facts=raw,
            public_exposure=raw.get("public_exposure", False),
        )
    )
    if not decision.qualifies:
        raise ValueError("Detection source is not a qualifying canonical origin.")
    keys = {
        SiteOriginFamily.DISASTER: ("impact_state", "site_impact"),
        SiteOriginFamily.DISCOVERY: ("verification_state",),
        SiteOriginFamily.COLLAPSE: ("collapse_state", "terminal"),
        SiteOriginFamily.WAR: ("resolution_state", "site_impact"),
        SiteOriginFamily.MIGRATION: ("settlement_state",),
    }[family]
    return {
        "schema_version": 1,
        "fact_type": "site_origin_record",
        "source_event_id": str(source_event_id),
        "subject_id": str(subject_id),
        "origin_family": family.value,
        "source_facts": {key: raw[key] for key in keys},
    }
