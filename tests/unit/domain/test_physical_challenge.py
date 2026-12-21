import pytest

from wuxia.domain.agents.physical_challenge import (
    PHYSICAL_CHALLENGES,
    resolve_physical_challenge,
    strength_gain,
)


@pytest.mark.parametrize("strength,expected", [(0, "failure"), (19, "failure"), (20, "success")])
def test_advanced_force_threshold(strength, expected):
    result = resolve_physical_challenge(PHYSICAL_CHALLENGES[1], strength)
    assert result["outcome"] == expected
    assert result["achieved_force"] == 50 + strength // 2


def test_foundation_bootstraps_missing_strength_and_effect_is_bounded():
    assert resolve_physical_challenge(PHYSICAL_CHALLENGES[0], 0)["outcome"] == "success"
    assert resolve_physical_challenge(PHYSICAL_CHALLENGES[1], 100)["achieved_force"] == 100
    assert strength_gain(0, success=True) == 1
    assert strength_gain(0, success=True, growth_qualified=False) == 0
    assert strength_gain(99, success=True) == 1
    assert strength_gain(100, success=True) == 0
    assert strength_gain(50, success=False) == 0


@pytest.mark.parametrize("value", [None, True, -1, 101, 1.5])
def test_invalid_strength_rejected(value):
    with pytest.raises(ValueError):
        resolve_physical_challenge(PHYSICAL_CHALLENGES[0], value)
    with pytest.raises(ValueError):
        strength_gain(value, success=True)
