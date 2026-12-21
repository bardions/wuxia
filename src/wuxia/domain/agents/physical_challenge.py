"""Server-authored physical training; no skill XP, Endurance, or random outcomes."""

from dataclasses import dataclass

ATTRIBUTE_STRENGTH = "strength"
PHYSICAL_CHALLENGE_RULESET = "physical_weighted_form_v3"


@dataclass(frozen=True)
class PhysicalChallenge:
    id: str
    name: str
    required_force: int
    base_force: int = 50


PHYSICAL_CHALLENGES = (
    PhysicalChallenge("weighted_form_foundation", "Weighted form: foundation", 50),
    PhysicalChallenge("weighted_form_advanced", "Weighted form: advanced", 60),
)


def resolve_physical_challenge(challenge: PhysicalChallenge, strength: int) -> dict[str, object]:
    if type(strength) is not int or not 0 <= strength <= 100:
        raise ValueError("Strength must be an integer from 0 to 100.")
    if challenge not in PHYSICAL_CHALLENGES:
        raise ValueError("Unsupported physical challenge.")
    achieved_force = challenge.base_force + strength // 2
    return {
        "base_force": challenge.base_force,
        "required_force": challenge.required_force,
        "achieved_force": achieved_force,
        "strength_effect": achieved_force - challenge.base_force,
        "outcome": "success" if achieved_force >= challenge.required_force else "failure",
    }


def strength_gain(strength: int, *, success: bool, growth_qualified: bool = True) -> int:
    if type(strength) is not int or not 0 <= strength <= 100:
        raise ValueError("Strength must be an integer from 0 to 100.")
    return int(success and growth_qualified and strength < 100)
