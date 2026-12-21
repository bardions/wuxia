import uuid

import pytest

from wuxia.domain.agents.character_development import (
    exploration_gain_for,
    perception_detects,
    perception_gain_for,
    wisdom_gain_for,
)
from wuxia.domain.agents.research_timing import (
    ResearchTimingEffect,
    build_research_timing_effect,
    research_duration_seconds,
)
from wuxia.domain.agents.route_detection import site_origin_detection_fact


@pytest.mark.parametrize("invalid_source", [None, "foreign", "subject", "uncommitted", "prose"])
def test_route_detection_requires_exact_structured_canonical_source(invalid_source):
    sect_id, subject_id, region_id, source_id = (uuid.uuid4() for _ in range(4))
    facts = {
        "family": "collapse",
        "subject_id": str(subject_id),
        "region_id": str(region_id),
        "origin_sect_id": str(sect_id),
        "visibility_scope": "private",
        "collapse_state": "committed",
        "terminal": True,
    }
    source_sect_id = uuid.uuid4() if invalid_source == "foreign" else sect_id
    if invalid_source == "subject":
        facts["subject_id"] = str(uuid.uuid4())
    elif invalid_source == "uncommitted":
        facts["collapse_state"] = "pending"
    elif invalid_source == "prose":
        facts = {"summary": "A collapse occurred."}
    args = dict(
        source_event_id=source_id,
        source_event_kind="historical_site.origin.collapse",
        source_sect_id=source_sect_id,
        source_payload={"site_origin_facts": facts},
        sect_id=sect_id,
        subject_id=subject_id,
        region_id=region_id,
        origin_family="collapse",
        visibility_scope="private",
    )
    if invalid_source is not None:
        with pytest.raises(ValueError):
            site_origin_detection_fact(**args)
    else:
        assert site_origin_detection_fact(**args) == {
            "schema_version": 1,
            "fact_type": "site_origin_record",
            "source_event_id": str(source_id),
            "subject_id": str(subject_id),
            "origin_family": "collapse",
            "source_facts": {"collapse_state": "committed", "terminal": True},
        }


@pytest.mark.parametrize(
    ("current_value", "expected_gain"),
    [
        (0, 5),
        (19, 5),
        (20, 4),
        (40, 3),
        (60, 2),
        (80, 1),
        (99, 1),
        (100, 0),
    ],
)
def test_wisdom_growth_is_diminishing_and_capped(current_value: int, expected_gain: int) -> None:
    assert wisdom_gain_for(current_value) == expected_gain


@pytest.mark.parametrize("current_value", [-1, 101, True, 1.5])
def test_wisdom_growth_rejects_invalid_current_values(current_value: object) -> None:
    with pytest.raises(ValueError):
        wisdom_gain_for(current_value)  # type: ignore[arg-type]


@pytest.mark.parametrize(("current_value", "expected_gain"), [(0, 1), (99, 1), (100, 0)])
def test_exploration_growth_is_one_point_and_capped(
    current_value: int, expected_gain: int
) -> None:
    assert exploration_gain_for(current_value) == expected_gain


@pytest.mark.parametrize("current_value", [-1, 101, True, 1.5])
def test_exploration_growth_rejects_invalid_current_values(current_value: object) -> None:
    with pytest.raises(ValueError):
        exploration_gain_for(current_value)  # type: ignore[arg-type]


@pytest.mark.parametrize(("current_value", "expected_gain"), [(0, 1), (99, 1), (100, 0)])
def test_perception_growth_is_one_point_and_capped(
    current_value: int, expected_gain: int
) -> None:
    assert perception_gain_for(current_value) == expected_gain


@pytest.mark.parametrize("current_value", [-1, 101, True, 1.5])
def test_perception_growth_rejects_invalid_current_values(current_value: object) -> None:
    with pytest.raises(ValueError):
        perception_gain_for(current_value)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("perception_value", "threshold", "expected"),
    [(0, 0, True), (49, 50, False), (50, 50, True), (100, 100, True)],
)
def test_perception_detection_uses_inclusive_threshold(
    perception_value: int, threshold: int, expected: bool
) -> None:
    assert perception_detects(perception_value, threshold) is expected


@pytest.mark.parametrize(
    ("perception_value", "threshold"),
    [(-1, 0), (101, 0), (True, 0), (0, -1), (0, 101), (0, True)],
)
def test_perception_detection_rejects_invalid_inputs(
    perception_value: object, threshold: object
) -> None:
    with pytest.raises(ValueError):
        perception_detects(perception_value, threshold)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("base", "wisdom", "expected"),
    [
        (900, 0, 900),
        (900, 1, 900),
        (900, 50, 878),
        (900, 100, 855),
        (901, 100, 856),
        (14400, 60, 13968),
        (43200, 100, 41040),
    ],
)
def test_research_eligibility_uses_bounded_integer_ceiling(base, wisdom, expected) -> None:
    assert research_duration_seconds(base, wisdom) == expected


@pytest.mark.parametrize(
    ("base", "wisdom"),
    [(899, 0), (43201, 0), (900.0, 0), (True, 0), (900, True), (900, -1), (900, 101), (900, 1.5)],
)
def test_research_duration_rejects_invalid_input_even_when_disabled(base, wisdom) -> None:
    with pytest.raises(ValueError):
        research_duration_seconds(base, wisdom)


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("wisdom", [None, 0, 60, 100])
def test_research_audit_records_snapshot_and_disabled_baseline(enabled, wisdom) -> None:
    import uuid

    audit = build_research_timing_effect(
        base_seconds=14400, researcher_id=uuid.uuid4(), wisdom=wisdom, enabled=enabled
    )
    assert audit.wisdom_snapshot == wisdom
    assert audit.wisdom_state == ("missing" if wisdom is None else "recorded")
    assert audit.effective_duration_seconds == (
        research_duration_seconds(14400, wisdom or 0) if enabled else 14400
    )
    assert ResearchTimingEffect.model_validate(audit.model_dump(mode="json")) == audit
    bad = audit.model_dump()
    bad["saved_duration_seconds"] += 1
    with pytest.raises(ValueError):
        ResearchTimingEffect.model_validate(bad)
