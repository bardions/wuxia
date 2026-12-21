"""Deterministic rules for the character-development pilot."""

ATTRIBUTE_WISDOM = "wisdom"
ATTRIBUTE_DISCOVERY = "discovery"
ATTRIBUTE_EXPLORATION = "exploration"
ATTRIBUTE_PERCEPTION = "perception"
WISDOM_RULESET_VERSION = "wisdom_assigned_research_v1"
LEGACY_DISCOVERY_RULESET_VERSION = "discovery_artifact_recovery_v1"
DISCOVERY_RULESET_VERSION = "discovery_designated_recovery_v2"
DISCOVERY_EXPEDITION_RULESET_VERSION = "discovery_expedition_investigator_v2"
EXPLORATION_ROUTE_RULESET_VERSION = "exploration_route_traversal_v1"
PERCEPTION_ROUTE_DETECTION_RULESET_VERSION = "perception_route_detection_v1"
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


def discovery_gain_for(current_value: int) -> int:
    if isinstance(current_value, bool) or not isinstance(current_value, int):
        raise ValueError("Discovery must be an integer.")
    if not 0 <= current_value <= MAX_ATTRIBUTE_VALUE:
        raise ValueError("Discovery must be between 0 and 100.")
    return int(current_value < MAX_ATTRIBUTE_VALUE)


def exploration_gain_for(current_value: int) -> int:
    if isinstance(current_value, bool) or not isinstance(current_value, int):
        raise ValueError("Exploration must be an integer.")
    if not 0 <= current_value <= MAX_ATTRIBUTE_VALUE:
        raise ValueError("Exploration must be between 0 and 100.")
    return int(current_value < MAX_ATTRIBUTE_VALUE)


def perception_gain_for(current_value: int) -> int:
    if isinstance(current_value, bool) or not isinstance(current_value, int):
        raise ValueError("Perception must be an integer.")
    if not 0 <= current_value <= MAX_ATTRIBUTE_VALUE:
        raise ValueError("Perception must be between 0 and 100.")
    return int(current_value < MAX_ATTRIBUTE_VALUE)


def perception_detects(perception_value: int, detection_threshold: int) -> bool:
    if isinstance(perception_value, bool) or not isinstance(perception_value, int):
        raise ValueError("Perception must be an integer.")
    if not 0 <= perception_value <= MAX_ATTRIBUTE_VALUE:
        raise ValueError("Perception must be between 0 and 100.")
    if isinstance(detection_threshold, bool) or not isinstance(detection_threshold, int):
        raise ValueError("Detection threshold must be an integer.")
    if not 0 <= detection_threshold <= MAX_ATTRIBUTE_VALUE:
        raise ValueError("Detection threshold must be between 0 and 100.")
    return perception_value >= detection_threshold
