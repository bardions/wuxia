"""Deterministic story-chain generation rules.

Transforms one triggering event into scheduled follow-up beats so events
influence future events instead of remaining isolated.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

from wuxia.domain.events.models import EventType
from wuxia.domain.sect.models import SectSpecialization


class StoryChainStepKind(StrEnum):
    RESENTMENT = "resentment"
    CHALLENGE = "challenge"
    SABOTAGE = "sabotage"


@dataclass(frozen=True)
class StoryChainStep:
    chain_id: uuid.UUID
    root_event_id: uuid.UUID
    sect_id: uuid.UUID
    initiator_agent_id: uuid.UUID
    target_agent_id: uuid.UUID
    step_kind: StoryChainStepKind
    event_type: EventType
    summary: str
    severity: float
    scheduled_for: datetime
    payload: dict[str, object]


def build_story_chain_steps(
    *,
    root_event_id: uuid.UUID,
    sect_id: uuid.UUID,
    interaction_kind: str,
    opportunities: list[dict[str, object]],
    occurred_at: datetime,
    specialization: SectSpecialization | str | None = None,
) -> list[StoryChainStep]:
    """Build follow-up beats from negative relationship outcomes.

    Chain model:
      - day +1 resentment
      - day +5 challenge
      - day +15 sabotage
    """
    base_time = _utc(occurred_at)
    steps: list[StoryChainStep] = []
    specialization_key = _normalize_specialization(specialization)

    for item in opportunities:
        if not isinstance(item, dict):
            continue
        delta = _as_int(item.get("delta"))
        if delta > -8:
            continue

        loser = _parse_uuid(item.get("source_agent_id"))
        winner = _parse_uuid(item.get("target_agent_id"))
        if loser is None or winner is None or loser == winner:
            continue

        chain_id = _chain_id(
            root_event_id=root_event_id,
            initiator_agent_id=loser,
            target_agent_id=winner,
        )

        summary_note = _specialization_summary_note(specialization_key)
        steps.extend(
            [
                StoryChainStep(
                    chain_id=chain_id,
                    root_event_id=root_event_id,
                    sect_id=sect_id,
                    initiator_agent_id=loser,
                    target_agent_id=winner,
                    step_kind=StoryChainStepKind.RESENTMENT,
                    event_type=EventType.DISCOVERY,
                    summary=(
                        f"Resentment builds after {interaction_kind.replace('_', ' ')}"
                        f"{summary_note}"
                    ),
                    severity=0.35,
                    scheduled_for=base_time + timedelta(days=1),
                    payload={"days_after": 1, "interaction_kind": interaction_kind, "delta": delta},
                ),
                StoryChainStep(
                    chain_id=chain_id,
                    root_event_id=root_event_id,
                    sect_id=sect_id,
                    initiator_agent_id=loser,
                    target_agent_id=winner,
                    step_kind=StoryChainStepKind.CHALLENGE,
                    event_type=EventType.CONFLICT,
                    summary=(
                        "Challenge issued to settle the grudge from "
                        f"{interaction_kind.replace('_', ' ')}{summary_note}"
                    ),
                    severity=min(1.0, 0.55 + (abs(delta) / 100.0)),
                    scheduled_for=base_time + timedelta(days=5),
                    payload={"days_after": 5, "interaction_kind": interaction_kind, "delta": delta},
                ),
                StoryChainStep(
                    chain_id=chain_id,
                    root_event_id=root_event_id,
                    sect_id=sect_id,
                    initiator_agent_id=loser,
                    target_agent_id=winner,
                    step_kind=StoryChainStepKind.SABOTAGE,
                    event_type=EventType.ESPIONAGE,
                    summary=(
                        "Sabotage attempt traces back to unresolved defeat in "
                        f"{interaction_kind.replace('_', ' ')}{summary_note}"
                    ),
                    severity=min(1.0, 0.7 + (abs(delta) / 120.0)),
                    scheduled_for=base_time + timedelta(days=15),
                    payload={
                        "days_after": 15,
                        "interaction_kind": interaction_kind,
                        "delta": delta,
                    },
                ),
            ]
        )

    return steps


def _chain_id(
    *,
    root_event_id: uuid.UUID,
    initiator_agent_id: uuid.UUID,
    target_agent_id: uuid.UUID,
) -> uuid.UUID:
    key = f"{root_event_id}:{initiator_agent_id}:{target_agent_id}"
    return uuid.uuid5(uuid.NAMESPACE_URL, key)


def _parse_uuid(value: object) -> uuid.UUID | None:
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def _as_int(value: object) -> int:
    if not isinstance(value, (int, float, str)):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _normalize_specialization(
    specialization: SectSpecialization | str | None,
) -> SectSpecialization | None:
    if specialization is None:
        return None
    if isinstance(specialization, SectSpecialization):
        return specialization
    try:
        return SectSpecialization(specialization)
    except ValueError:
        return None


def _specialization_summary_note(specialization: SectSpecialization | None) -> str:
    if specialization == SectSpecialization.SHADOW:
        return " in a shadow pressure cycle"
    if specialization == SectSpecialization.MARTIAL:
        return " under martial pressure"
    if specialization == SectSpecialization.DIPLOMATIC:
        return " in a diplomatic posture"
    if specialization == SectSpecialization.SCHOLAR:
        return " through scholarly reasoning"
    return ""


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
