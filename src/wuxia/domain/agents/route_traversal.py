"""Deterministic rules for authored-route traversal."""

from wuxia.domain.agents.character_development import MAX_ATTRIBUTE_VALUE

BASE_ROUTE_DURATION_SECONDS = 900
MIN_ROUTE_DURATION_SECONDS = 900
MAX_ROUTE_DURATION_SECONDS = 43_200


def effective_route_duration(base_seconds: int, exploration_value: int) -> int:
    if isinstance(base_seconds, bool) or not isinstance(base_seconds, int):
        raise ValueError("Route duration must be an integer.")
    if not MIN_ROUTE_DURATION_SECONDS <= base_seconds <= MAX_ROUTE_DURATION_SECONDS:
        raise ValueError("Route duration is outside the supported range.")
    if isinstance(exploration_value, bool) or not isinstance(exploration_value, int):
        raise ValueError("Exploration must be an integer.")
    if not 0 <= exploration_value <= MAX_ATTRIBUTE_VALUE:
        raise ValueError("Exploration must be between 0 and 100.")
    return (base_seconds * (2000 - exploration_value) + 1999) // 2000
