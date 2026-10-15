"""Turns an arrival into a standard Agent wired in through the existing relationship rules."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from wuxia.domain.agents.identity import CharacterIdentity
from wuxia.domain.agents.models import Agent, Trait
from wuxia.domain.agents.relationship_rules import FRIEND_THRESHOLD
from wuxia.domain.agents.relationship_triggers import (
    RelationshipTransition,
    assign_mentor,
    initialise_relationship,
    process_event,
)
from wuxia.domain.arrivals.models import (
    ARRIVAL_EVENT_TYPE,
    ARRIVAL_NAMESPACE,
    ARRIVAL_SEVERITY,
    HOST_ROLE,
    JOINABLE_KINDS,
    Arrival,
    ArrivalKind,
    ArrivalState,
)
from wuxia.domain.events.models import Event, EventParticipant, EventParticipantRole, EventType

_DEPARTURE_SEVERITY = 0.2
_JOIN_SEVERITY = 0.5


@dataclass(frozen=True)
class ArrivalPresentation:
    """Display data supplied by the presentation layer; never read by simulation rules."""

    name: str
    title: str | None = None
    culture_pack: dict[str, str] | None = None
    identity: CharacterIdentity | None = None


@dataclass(frozen=True)
class MaterializedArrival:
    arrival: Arrival
    agent: Agent
    host: Agent
    event: Event
    transitions: tuple[RelationshipTransition, ...]
    metadata: dict[str, Any]  # stored as the agent row's first trait document


@dataclass(frozen=True)
class ArrivalOutcome:
    state: ArrivalState
    event: Event


def _event(
    arrival: Arrival,
    state: ArrivalState,
    event_type: EventType,
    severity: float,
    participants: list[tuple[uuid.UUID, EventParticipantRole]],
    now: datetime,
) -> Event:
    event_id = uuid.uuid5(ARRIVAL_NAMESPACE, f"event:{arrival.id}:{state.value}")
    return Event(
        id=event_id,
        sect_id=arrival.sect_id,
        event_type=event_type,
        severity=severity,
        context={
            "system": "arrival",
            "arrival_id": str(arrival.id),
            "kind": arrival.kind.value,
            "state": state.value,
            "origin_sect_id": None
            if arrival.origin_sect_id is None
            else str(arrival.origin_sect_id),
            "treaty_id": None if arrival.treaty_id is None else str(arrival.treaty_id),
            "host_agent_id": str(arrival.host_agent_id),
        },
        occurred_at=now,
        participants=[
            EventParticipant(event_id=event_id, agent_id=agent_id, role=role)
            for agent_id, role in participants
        ],
    )


class ArrivalMaterializer:
    def materialize(
        self, arrival: Arrival, presentation: ArrivalPresentation, host: Agent, *, now: datetime
    ) -> MaterializedArrival:
        if host.id != arrival.host_agent_id or host.sect_id != arrival.sect_id:
            raise ValueError("arrival must be materialized against its own host in its own sect")

        identity = presentation.identity or CharacterIdentity.from_legacy_name(
            presentation.name, title=presentation.title
        )
        agent = Agent(
            id=arrival.agent_id,
            sect_id=arrival.sect_id,
            name=identity.formal,
            cultivation_stage=arrival.stage,
            qi_affinity=arrival.qi_affinity,
            loyalty=arrival.loyalty,
            traits=[Trait(name, value) for name, value in arrival.traits],
            created_at=now,
            identity=identity,
        )
        initialise_relationship(agent, host.id, arrival.initial_relationship, now)
        initialise_relationship(host, agent.id, arrival.initial_relationship, now)

        event = _event(
            arrival,
            ArrivalState.ARRIVED,
            ARRIVAL_EVENT_TYPE[arrival.kind],
            ARRIVAL_SEVERITY[arrival.kind],
            [(agent.id, EventParticipantRole.INITIATOR), (host.id, HOST_ROLE[arrival.kind])],
            now,
        )
        transitions = process_event(event, [agent, host])

        metadata: dict[str, Any] = {
            "role": arrival.kind.value,
            "personality": {axis: value for axis, value in arrival.traits},
            "arrival": {
                "id": str(arrival.id),
                "kind": arrival.kind.value,
                "state": ArrivalState.ARRIVED.value,
                "arrival_day": arrival.arrival_day,
                "departure_day": arrival.departure_day,
                "host_agent_id": str(host.id),
                "origin_sect_id": event.context["origin_sect_id"],
                "treaty_id": event.context["treaty_id"],
            },
        }
        if presentation.title:
            metadata["title"] = presentation.title
        if presentation.culture_pack:
            metadata["culture_pack"] = dict(presentation.culture_pack)
        return MaterializedArrival(arrival, agent, host, event, tuple(transitions), metadata)

    def resolve_departure(
        self, arrival: Arrival, agent: Agent, host: Agent, *, now: datetime
    ) -> ArrivalOutcome:
        """At the end of the stay: join if the bond is mutual friendship, otherwise leave."""
        mine, theirs = agent.relationship_with(host.id), host.relationship_with(agent.id)
        joins = (
            arrival.kind in JOINABLE_KINDS
            and mine is not None
            and theirs is not None
            and min(mine.score, theirs.score) >= FRIEND_THRESHOLD
        )
        if not joins:
            event = _event(
                arrival,
                ArrivalState.DEPARTED,
                ARRIVAL_EVENT_TYPE[arrival.kind],
                _DEPARTURE_SEVERITY,
                [
                    (agent.id, EventParticipantRole.INITIATOR),
                    (host.id, EventParticipantRole.WITNESS),
                ],
                now,
            )
            return ArrivalOutcome(ArrivalState.DEPARTED, event)

        event = _event(
            arrival,
            ArrivalState.JOINED,
            EventType.ALLIANCE,
            _JOIN_SEVERITY,
            [(agent.id, EventParticipantRole.INITIATOR), (host.id, EventParticipantRole.WITNESS)],
            now,
        )
        if arrival.kind is ArrivalKind.FOREIGN_DISCIPLE:
            assign_mentor(host, agent, event.id)
        return ArrivalOutcome(ArrivalState.JOINED, event)
