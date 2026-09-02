"""
Relationship rules — score thresholds, type derivation, evolution constants.

This module is the single source of truth for:
  - What score range maps to what RelationshipType
  - When explicit roles (MENTOR/DISCIPLE) are preserved vs dissolved
  - Score bounds and clamping

No I/O. No randomness. Pure functions only.
"""
from wuxia.domain.agents.models import RelationshipType

# ---------------------------------------------------------------------------
# Score thresholds
# ---------------------------------------------------------------------------
#
#  ENEMY          [-100, -60]
#  RIVAL          [ -59, -20]
#  NEUTRAL        [ -19, +19]
#  FRIEND         [ +20, +59]
#  TRUSTED_COMPANION [ +60, +100]
#
#  MENTOR / DISCIPLE are explicit roles. They override threshold derivation
#  until score drops below EXPLICIT_ROLE_DISSOLVE_THRESHOLD.
# ---------------------------------------------------------------------------

SCORE_MIN: int = -100
SCORE_MAX: int = +100

ENEMY_THRESHOLD:             int = -60
RIVAL_THRESHOLD:             int = -20
FRIEND_THRESHOLD:            int = +20
TRUSTED_COMPANION_THRESHOLD: int = +60

# Below this score, MENTOR/DISCIPLE bonds break and degrade to RIVAL/ENEMY
EXPLICIT_ROLE_DISSOLVE_THRESHOLD: int = -40

# Score change large enough to be narratively significant (triggers a story)
STORY_WORTHY_DELTA: int = 20


# ---------------------------------------------------------------------------
# Core function
# ---------------------------------------------------------------------------

def derive_type(score: int, current_type: RelationshipType) -> RelationshipType:
    """
    Derive the appropriate RelationshipType from a numeric score.

    MENTOR and DISCIPLE are explicit roles — they persist unless the score
    falls below EXPLICIT_ROLE_DISSOLVE_THRESHOLD, at which point betrayal
    or resentment has broken the bond.
    """
    explicit_roles = (RelationshipType.MENTOR, RelationshipType.DISCIPLE)

    if current_type in explicit_roles:
        if score >= EXPLICIT_ROLE_DISSOLVE_THRESHOLD:
            return current_type   # bond survives
        # Bond broken — degrade to RIVAL or ENEMY
        return RelationshipType.RIVAL if score > ENEMY_THRESHOLD else RelationshipType.ENEMY

    if score <= ENEMY_THRESHOLD:
        return RelationshipType.ENEMY
    if score <= RIVAL_THRESHOLD:
        return RelationshipType.RIVAL
    if score < FRIEND_THRESHOLD:
        return RelationshipType.NEUTRAL
    if score < TRUSTED_COMPANION_THRESHOLD:
        return RelationshipType.FRIEND
    return RelationshipType.TRUSTED_COMPANION


def score_for_type(relationship_type: RelationshipType) -> int:
    """Return the canonical starting score for a given type."""
    return {
        RelationshipType.ENEMY:             SCORE_MIN,
        RelationshipType.RIVAL:             (ENEMY_THRESHOLD + RIVAL_THRESHOLD) // 2,
        RelationshipType.NEUTRAL:           0,
        RelationshipType.FRIEND:            (FRIEND_THRESHOLD + TRUSTED_COMPANION_THRESHOLD) // 2,
        RelationshipType.TRUSTED_COMPANION: TRUSTED_COMPANION_THRESHOLD,
        RelationshipType.MENTOR:            TRUSTED_COMPANION_THRESHOLD,
        RelationshipType.DISCIPLE:          FRIEND_THRESHOLD,
    }[relationship_type]


def is_story_worthy_delta(delta: int) -> bool:
    """True if a score change is large enough to deserve a narrative."""
    return abs(delta) >= STORY_WORTHY_DELTA


def describe_transition(
    old_type: RelationshipType, new_type: RelationshipType
) -> str:
    """Human-readable description of a relationship type transition."""
    _DESCRIPTIONS: dict[tuple[RelationshipType, RelationshipType], str] = {
        (RelationshipType.NEUTRAL,  RelationshipType.FRIEND):            "began a friendship",
        (RelationshipType.NEUTRAL,  RelationshipType.RIVAL):             "became rivals",
        (RelationshipType.FRIEND,   RelationshipType.TRUSTED_COMPANION): "forged an unbreakable bond",
        (RelationshipType.FRIEND,   RelationshipType.RIVAL):             "fell out bitterly",
        (RelationshipType.FRIEND,   RelationshipType.ENEMY):             "became sworn enemies",
        (RelationshipType.RIVAL,    RelationshipType.ENEMY):             "descended into hatred",
        (RelationshipType.RIVAL,    RelationshipType.NEUTRAL):           "buried their differences",
        (RelationshipType.ENEMY,    RelationshipType.RIVAL):             "reached an uneasy truce",
        (RelationshipType.MENTOR,   RelationshipType.ENEMY):             "suffered a catastrophic betrayal",
        (RelationshipType.MENTOR,   RelationshipType.RIVAL):             "had a painful falling-out",
        (RelationshipType.DISCIPLE, RelationshipType.ENEMY):             "turned against their master",
        (RelationshipType.TRUSTED_COMPANION, RelationshipType.RIVAL):   "were torn apart",
        (RelationshipType.TRUSTED_COMPANION, RelationshipType.ENEMY):   "became the bitterest of enemies",
    }
    return _DESCRIPTIONS.get(
        (old_type, new_type),
        f"their bond shifted from {old_type} to {new_type}",
    )
