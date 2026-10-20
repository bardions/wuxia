"""Production relationship interaction rules and story opportunity generation."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import StrEnum

from wuxia.domain.agents.models import RelationshipType
from wuxia.domain.events.models import EventType


class RelationshipInteractionKind(StrEnum):
    FORGE_ALLIANCE = "forge_alliance"
    SHARED_TRAINING = "shared_training"
    SPARRING_DUEL = "sparring_duel"
    SHARED_VICTORY = "shared_victory"
    PUBLIC_PRAISE = "public_praise"
    RESOURCE_DISPUTE = "resource_dispute"
    BROKEN_PROMISE = "broken_promise"
    HUMILIATION = "humiliation"
    LIFE_DEBT = "life_debt"
    SECRET_BETRAYAL = "secret_betrayal"


@dataclass(frozen=True)
class InteractionRule:
    source_delta: int
    target_delta: int
    event_type: EventType
    narrative_frame: str


@dataclass(frozen=True)
class RelationshipStoryOpportunity:
    source_agent_id: uuid.UUID
    target_agent_id: uuid.UUID
    old_type: RelationshipType
    new_type: RelationshipType
    score_before: int
    score_after: int
    delta: int
    hook: str


_INTERACTION_RULES: dict[RelationshipInteractionKind, InteractionRule] = {
    RelationshipInteractionKind.FORGE_ALLIANCE: InteractionRule(
        source_delta=12,
        target_delta=10,
        event_type=EventType.ALLIANCE,
        narrative_frame="trust deliberately offered and returned",
    ),
    RelationshipInteractionKind.SHARED_TRAINING: InteractionRule(
        source_delta=8,
        target_delta=8,
        event_type=EventType.TRAINING,
        narrative_frame="mutual growth under pressure",
    ),
    RelationshipInteractionKind.SPARRING_DUEL: InteractionRule(
        source_delta=-4,
        target_delta=-4,
        event_type=EventType.COMPETITION,
        narrative_frame="ego and respect tested in the ring",
    ),
    RelationshipInteractionKind.SHARED_VICTORY: InteractionRule(
        source_delta=12,
        target_delta=10,
        event_type=EventType.ALLIANCE,
        narrative_frame="victory forged on coordinated action",
    ),
    RelationshipInteractionKind.PUBLIC_PRAISE: InteractionRule(
        source_delta=6,
        target_delta=9,
        event_type=EventType.DIPLOMACY,
        narrative_frame="status shift through public recognition",
    ),
    RelationshipInteractionKind.RESOURCE_DISPUTE: InteractionRule(
        source_delta=-9,
        target_delta=-9,
        event_type=EventType.CONFLICT,
        narrative_frame="scarcity pressure and competing priorities",
    ),
    RelationshipInteractionKind.BROKEN_PROMISE: InteractionRule(
        source_delta=-14,
        target_delta=-18,
        event_type=EventType.BETRAYAL,
        narrative_frame="trust fracture after failed oath",
    ),
    RelationshipInteractionKind.HUMILIATION: InteractionRule(
        source_delta=-10,
        target_delta=-20,
        event_type=EventType.CONFLICT,
        narrative_frame="face lost before peers",
    ),
    RelationshipInteractionKind.LIFE_DEBT: InteractionRule(
        source_delta=18,
        target_delta=22,
        event_type=EventType.DISCOVERY,
        narrative_frame="indebted loyalty after a rescue",
    ),
    RelationshipInteractionKind.SECRET_BETRAYAL: InteractionRule(
        source_delta=-12,
        target_delta=-28,
        event_type=EventType.BETRAYAL,
        narrative_frame="hidden knife and delayed fallout",
    ),
}


def get_interaction_rule(kind: RelationshipInteractionKind) -> InteractionRule:
    return _INTERACTION_RULES[kind]


def build_story_hook(
    *,
    kind: RelationshipInteractionKind,
    old_type: RelationshipType,
    new_type: RelationshipType,
    score_before: int,
    score_after: int,
) -> str:
    if old_type != new_type:
        return f"bond shifted from {old_type.value} to {new_type.value}"
    if score_after >= 80:
        return "oath-worthy trust now invites joint destiny arcs"
    if score_after <= -80:
        return "blood-feud intensity now invites vendetta arcs"
    if score_before <= -20 < score_after:
        return "possible reconciliation arc opened"
    if score_before >= 20 > score_after:
        return "fracture arc opened after goodwill collapse"
    frame = _INTERACTION_RULES[kind].narrative_frame
    return f"{frame[:1].upper()}{frame[1:]}."
