import pytest

from wuxia.domain.agents.survival_retreat import (
    eligible_responder,
    retreat_input_snapshot,
    safe_retreat,
    survival_gain,
)


@pytest.mark.parametrize(
    "survival,difficulty,expected",
    [(49, 50, False), (50, 50, True), (0, 0, True), (100, 100, True)],
)
def test_safe_retreat_inclusive_threshold(survival, difficulty, expected):
    assert safe_retreat(survival, difficulty) is expected


@pytest.mark.parametrize("value", [-1, 101, True, 0.5, None])
def test_safe_retreat_rejects_unbounded_or_missing_values(value):
    with pytest.raises(ValueError):
        safe_retreat(value, 50)
    with pytest.raises(ValueError):
        safe_retreat(50, value)


@pytest.mark.parametrize(
    "current,success,repeated,expected",
    [(99, True, False, 1), (100, True, False, 0), (50, False, False, 0), (50, True, True, 0)],
)
def test_growth_only_first_success_and_capped(current, success, repeated, expected):
    assert survival_gain(current, success=success, previously_succeeded=repeated) == expected


def test_responder_requires_both_immutable_roster_and_current_ownership():
    assert eligible_responder("a", ["a", "b"], {"a"})
    assert not eligible_responder("b", ["a", "b"], {"a"})
    assert not eligible_responder("c", ["a", "b"], {"a", "c"})


def test_missing_preparation_and_survival_are_zero_with_provenance():
    snapshot = retreat_input_snapshot(["missing", "recorded"], {"recorded": 50})
    assert snapshot["preparation"] == 0
    assert snapshot["preparation_provenance"] == "missing_producer"
    assert snapshot["participants"] == [
        {"agent_id": "missing", "survival_value": 0, "survival_state": "missing"},
        {"agent_id": "recorded", "survival_value": 50, "survival_state": "recorded"},
    ]
    assert not safe_retreat(snapshot["participants"][0]["survival_value"], 1)
