import pytest

from wuxia.domain.agents.character_development import wisdom_gain_for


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
