import uuid

import pytest

from wuxia.domain.agents.route_detection import active_site_hazard_fact, source_detection_threshold


def _hazard():
    sect_id, site_id, subject_id, region_id = (uuid.uuid4() for _ in range(4))
    return {
        "source_event_id": uuid.uuid4(),
        "source_event_kind": "historical_site.hazard_recorded",
        "source_sect_id": sect_id,
        "sect_id": sect_id,
        "site_id": site_id,
        "subject_id": subject_id,
        "region_id": region_id,
        "visibility_scope": "private",
        "source_payload": {"site_hazard_facts": {
            "site_id": str(site_id),
            "subject_id": str(subject_id),
            "region_id": str(region_id),
            "origin_sect_id": str(sect_id),
            "visibility_scope": "private",
            "public_exposure": False,
            "hazard_type": "unstable_passage",
            "active": True,
            "perception_difficulty": 43,
        }},
    }


def test_explicit_active_hazard_has_bounded_source_content():
    inputs = _hazard()
    fact = active_site_hazard_fact(**inputs)
    assert fact["fact_type"] == "active_site_hazard"
    assert fact["source_event_id"] == str(inputs["source_event_id"])
    assert fact["source_facts"] == {
        "hazard_type": "unstable_passage", "active": True, "perception_difficulty": 43,
    }


@pytest.mark.parametrize("field,value", [
    ("active", False),
    ("active", 1),
    ("subject_id", str(uuid.uuid4())),
    ("site_id", str(uuid.uuid4())),
    ("region_id", str(uuid.uuid4())),
    ("origin_sect_id", str(uuid.uuid4())),
    ("visibility_scope", "world"),
    ("hazard_type", "archive_fire"),
    ("perception_difficulty", None),
])
def test_hazard_rejects_inactive_missing_or_mismatched_source(field, value):
    inputs = _hazard()
    inputs["source_payload"]["site_hazard_facts"][field] = value
    with pytest.raises(ValueError):
        active_site_hazard_fact(**inputs)


def test_historical_damage_or_foreign_source_never_establishes_active_hazard():
    inputs = _hazard()
    inputs["source_event_kind"] = "historical_site.origin.disaster"
    with pytest.raises(ValueError):
        active_site_hazard_fact(**inputs)
    inputs = _hazard()
    inputs["source_sect_id"] = uuid.uuid4()
    with pytest.raises(ValueError):
        active_site_hazard_fact(**inputs)


@pytest.mark.parametrize("value", [None, True, "50", 1.5, -1, 101])
def test_source_difficulty_cannot_be_coerced_or_inferred(value):
    with pytest.raises(ValueError):
        source_detection_threshold({"perception_difficulty": value})
