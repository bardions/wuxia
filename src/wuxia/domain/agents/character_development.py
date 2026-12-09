"""Deterministic rules for the character-development pilot."""

ATTRIBUTE_WISDOM = "wisdom"
WISDOM_RULESET_VERSION = "wisdom_assigned_research_v1"
MAX_ATTRIBUTE_VALUE = 100


def wisdom_gain_for(current_value: int) -> int:
    if isinstance(current_value, bool) or not isinstance(current_value, int):
        raise ValueError("Wisdom must be an integer.")
    if not 0 <= current_value <= MAX_ATTRIBUTE_VALUE:
        raise ValueError("Wisdom must be between 0 and 100.")
    if current_value == MAX_ATTRIBUTE_VALUE:
        return 0

    remaining = MAX_ATTRIBUTE_VALUE - current_value
    return (remaining + 19) // 20
