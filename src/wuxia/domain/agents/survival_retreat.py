"""Bounded, source-authored SafeRetreat rules; no random or preparation producer."""

ATTRIBUTE_SURVIVAL = "survival"
SURVIVAL_RETREAT_RULESET_VERSION = "survival_safe_retreat_v1"


def bounded_value(value: object) -> int:
    if type(value) is not int or not 0 <= value <= 100:
        raise ValueError("SafeRetreat inputs must be integers from 0 to 100.")
    return value


def safe_retreat(survival: int, difficulty: int) -> bool:
    return bounded_value(survival) - bounded_value(difficulty) >= 0


def survival_gain(current_value: int, *, success: bool, previously_succeeded: bool) -> int:
    value = bounded_value(current_value)
    return int(success and not previously_succeeded and value < 100)


def eligible_responder(responder_id: str, roster: list[str], owned_ids: set[str]) -> bool:
    return responder_id in roster and responder_id in owned_ids


def retreat_input_snapshot(roster: list[str], survival_values: dict[str, int]) -> dict[str, object]:
    return {
        "enabled": True,
        "ruleset_version": SURVIVAL_RETREAT_RULESET_VERSION,
        "roster": sorted(roster),
        "preparation": 0,
        "preparation_provenance": "missing_producer",
        "participants": [
            {
                "agent_id": agent_id,
                "survival_value": bounded_value(survival_values.get(agent_id, 0)),
                "survival_state": "recorded" if agent_id in survival_values else "missing",
            }
            for agent_id in sorted(roster)
        ],
    }
