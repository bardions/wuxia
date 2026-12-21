import pytest

from wuxia.domain.agents.route_traversal import effective_route_duration


@pytest.mark.parametrize(
    ("base_seconds", "exploration_value", "expected"),
    [
        (900, 0, 900),
        (900, 1, 900),
        (900, 50, 878),
        (900, 100, 855),
        (901, 100, 856),
        (43_200, 100, 41_040),
    ],
)
def test_route_duration_uses_bounded_integer_ceiling(
    base_seconds: int, exploration_value: int, expected: int
) -> None:
    assert effective_route_duration(base_seconds, exploration_value) == expected


@pytest.mark.parametrize(
    ("base_seconds", "exploration_value"),
    [
        (899, 0),
        (43_201, 0),
        (900.0, 0),
        (True, 0),
        (900, True),
        (900, -1),
        (900, 101),
        (900, 1.5),
    ],
)
def test_route_duration_rejects_invalid_values(
    base_seconds: object, exploration_value: object
) -> None:
    with pytest.raises(ValueError):
        effective_route_duration(base_seconds, exploration_value)  # type: ignore[arg-type]
