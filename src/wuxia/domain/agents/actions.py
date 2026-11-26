"""
Action layer — what an agent can do and the result of doing it.

Actions are intent objects produced by decide().
They are consumed by IActionSink which records them as Events.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

# ---------------------------------------------------------------------------
# What an agent can choose to do
# ---------------------------------------------------------------------------


class ActionType(StrEnum):
    # Self-directed
    MEDITATE = "meditate"  # generate Qi for the sect
    TRAIN = "train"  # gain skill experience
    SEEK_BREAKTHROUGH = "seek_breakthrough"  # attempt next cultivation stage

    # Social
    FORGE_ALLIANCE = "forge_alliance"  # raise affinity with a target agent
    REQUEST_RECORD_REVIEW = "request_record_review"  # ask an elder to review a deferred record
    CHALLENGE = "challenge"  # initiate conflict with a rival
    MENTOR = "mentor"  # teach a skill to a disciple
    BETRAY = "betray"  # break an alliance for gain

    # Sect
    UPGRADE_BUILDING = "upgrade_building"  # spend sect Qi to level a building
    PATROL = "patrol"  # reduce threat level in sect

    # Fallback
    REST = "rest"  # no meaningful action this tick


# ---------------------------------------------------------------------------
# Action — the agent's chosen intent
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Action:
    """
    Pure intent object.  No I/O.
    The infrastructure layer (IActionSink) converts this to a persisted Event.
    """

    id: uuid.UUID
    agent_id: uuid.UUID
    sect_id: uuid.UUID
    action_type: ActionType
    target_id: uuid.UUID | None  # target agent / building / skill
    parameters: dict[str, Any]  # action-specific payload (e.g. qi_amount)
    decided_at: datetime
    score: float  # the score that made this action win


# ---------------------------------------------------------------------------
# Action result — returned by IActionSink after persistence
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ActionResult:
    """
    Outcome of executing an action.
    Returned by IActionSink.emit(); fed back into the simulation log.
    """

    action_id: uuid.UUID
    event_id: uuid.UUID  # the Event record that was created
    success: bool
    qi_delta: float = 0.0  # net Qi change caused by this action
    notes: str = ""


# ---------------------------------------------------------------------------
# Action factories — create well-formed Action instances
# ---------------------------------------------------------------------------


def _action(
    agent_id: uuid.UUID,
    sect_id: uuid.UUID,
    action_type: ActionType,
    score: float,
    *,
    target_id: uuid.UUID | None = None,
    parameters: dict[str, Any] | None = None,
) -> Action:
    return Action(
        id=uuid.uuid4(),
        agent_id=agent_id,
        sect_id=sect_id,
        action_type=action_type,
        target_id=target_id,
        parameters=parameters or {},
        decided_at=datetime.now(UTC),
        score=score,
    )


def meditate(agent_id: uuid.UUID, sect_id: uuid.UUID, score: float) -> Action:
    return _action(agent_id, sect_id, ActionType.MEDITATE, score)


def train(agent_id: uuid.UUID, sect_id: uuid.UUID, skill_id: uuid.UUID, score: float) -> Action:
    return _action(
        agent_id,
        sect_id,
        ActionType.TRAIN,
        score,
        target_id=skill_id,
        parameters={"skill_id": str(skill_id)},
    )


def seek_breakthrough(agent_id: uuid.UUID, sect_id: uuid.UUID, score: float) -> Action:
    return _action(agent_id, sect_id, ActionType.SEEK_BREAKTHROUGH, score)


def forge_alliance(
    agent_id: uuid.UUID, sect_id: uuid.UUID, target_id: uuid.UUID, score: float
) -> Action:
    return _action(agent_id, sect_id, ActionType.FORGE_ALLIANCE, score, target_id=target_id)


def request_record_review(
    agent_id: uuid.UUID,
    sect_id: uuid.UUID,
    elder_id: uuid.UUID,
    root_event_id: uuid.UUID,
    defer_response_event_id: uuid.UUID,
    score: float,
) -> Action:
    return _action(
        agent_id,
        sect_id,
        ActionType.REQUEST_RECORD_REVIEW,
        score,
        target_id=elder_id,
        parameters={
            "root_event_id": str(root_event_id),
            "defer_response_event_id": str(defer_response_event_id),
        },
    )


def challenge(
    agent_id: uuid.UUID, sect_id: uuid.UUID, target_id: uuid.UUID, score: float
) -> Action:
    return _action(agent_id, sect_id, ActionType.CHALLENGE, score, target_id=target_id)


def rest(agent_id: uuid.UUID, sect_id: uuid.UUID) -> Action:
    return _action(agent_id, sect_id, ActionType.REST, score=0.0)
