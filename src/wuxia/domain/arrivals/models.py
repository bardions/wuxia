"""Arrivals: people who come to a sect from outside. Culture-blind; composed from existing systems.

An arrival is scheduled deterministically from the existing NPC trade/diplomacy decision cycle and
active treaties, then becomes a standard `Agent` wired in through the existing relationship rules.
Nothing here carries goods, prices or currency.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import StrEnum

from wuxia.domain.agents.models import CultivationStage, RelationshipType
from wuxia.domain.events.models import EventParticipantRole, EventType

ARRIVAL_NAMESPACE = uuid.UUID("a7c1f2de-3b5a-4e0c-9d64-12b8c6f0e5a1")


class ArrivalKind(StrEnum):
    VISITOR = "visitor"
    TRAVELER = "traveler"
    MERCHANT = "merchant"
    ENVOY = "envoy"
    FOREIGN_DISCIPLE = "foreign_disciple"


class ArrivalState(StrEnum):
    SCHEDULED = "scheduled"
    ARRIVED = "arrived"
    STAYING = "staying"
    JOINED = "joined"
    DEPARTED = "departed"


ALLOWED_TRANSITIONS: dict[ArrivalState, frozenset[ArrivalState]] = {
    ArrivalState.SCHEDULED: frozenset({ArrivalState.ARRIVED}),
    ArrivalState.ARRIVED: frozenset({ArrivalState.STAYING, ArrivalState.DEPARTED}),
    ArrivalState.STAYING: frozenset({ArrivalState.JOINED, ArrivalState.DEPARTED}),
    ArrivalState.JOINED: frozenset(),
    ArrivalState.DEPARTED: frozenset(),
}

# Representatives of another party go home; the rest may stay on if the bond allows it.
JOINABLE_KINDS: frozenset[ArrivalKind] = frozenset(
    {ArrivalKind.VISITOR, ArrivalKind.TRAVELER, ArrivalKind.FOREIGN_DISCIPLE}
)

# Existing event taxonomy only: merchants ride the trade system, envoys the diplomacy system.
ARRIVAL_EVENT_TYPE: dict[ArrivalKind, EventType] = {
    ArrivalKind.VISITOR: EventType.DISCOVERY,
    ArrivalKind.TRAVELER: EventType.DISCOVERY,
    ArrivalKind.MERCHANT: EventType.TRADE,
    ArrivalKind.ENVOY: EventType.DIPLOMACY,
    ArrivalKind.FOREIGN_DISCIPLE: EventType.DIPLOMACY,
}
HOST_ROLE: dict[ArrivalKind, EventParticipantRole] = {
    ArrivalKind.VISITOR: EventParticipantRole.WITNESS,
    ArrivalKind.TRAVELER: EventParticipantRole.WITNESS,
    ArrivalKind.MERCHANT: EventParticipantRole.TARGET,
    ArrivalKind.ENVOY: EventParticipantRole.TARGET,
    ArrivalKind.FOREIGN_DISCIPLE: EventParticipantRole.TARGET,
}
ARRIVAL_SEVERITY: dict[ArrivalKind, float] = {
    ArrivalKind.VISITOR: 0.3,
    ArrivalKind.TRAVELER: 0.3,
    ArrivalKind.MERCHANT: 0.35,
    ArrivalKind.ENVOY: 0.5,
    ArrivalKind.FOREIGN_DISCIPLE: 0.45,
}

LEAD_DAYS: tuple[int, int] = (1, 3)
STAY_DAYS: dict[ArrivalKind, tuple[int, int]] = {
    ArrivalKind.VISITOR: (1, 2),
    ArrivalKind.TRAVELER: (2, 4),
    ArrivalKind.MERCHANT: (2, 3),
    ArrivalKind.ENVOY: (2, 4),
    ArrivalKind.FOREIGN_DISCIPLE: (5, 10),
}
ARRIVAL_STAGES: dict[ArrivalKind, tuple[CultivationStage, ...]] = {
    ArrivalKind.VISITOR: (CultivationStage.QI_CONDENSATION,),
    ArrivalKind.TRAVELER: (CultivationStage.QI_CONDENSATION, CultivationStage.FOUNDATION),
    ArrivalKind.MERCHANT: (CultivationStage.FOUNDATION,),
    ArrivalKind.ENVOY: (CultivationStage.FOUNDATION, CultivationStage.CORE_FORMATION),
    ArrivalKind.FOREIGN_DISCIPLE: (CultivationStage.QI_CONDENSATION, CultivationStage.FOUNDATION),
}
TRAIT_AXES: tuple[str, ...] = ("aggression", "ambition", "loyalty", "caution", "diligence")


def can_transition(current: ArrivalState, target: ArrivalState) -> bool:
    return target in ALLOWED_TRANSITIONS[current]


@dataclass(frozen=True)
class Arrival:
    """Canonical, presentation-free description of one visit. Days are simulation day numbers."""

    id: uuid.UUID
    sect_id: uuid.UUID
    kind: ArrivalKind
    decided_on: int
    arrival_day: int
    stay_days: int
    host_agent_id: uuid.UUID
    origin_sect_id: uuid.UUID | None
    treaty_id: uuid.UUID | None
    stage: CultivationStage
    loyalty: float
    qi_affinity: float
    traits: tuple[tuple[str, float], ...]
    initial_relationship: RelationshipType

    @property
    def agent_id(self) -> uuid.UUID:
        return uuid.uuid5(ARRIVAL_NAMESPACE, f"agent:{self.id}")

    @property
    def departure_day(self) -> int:
        return self.arrival_day + self.stay_days

    def state_on(self, day: int, joined_on: int | None = None) -> ArrivalState:
        """Lifecycle state on `day`; joining is the one outcome the schedule cannot know."""
        if joined_on is not None:
            if self.kind not in JOINABLE_KINDS:
                raise ValueError(f"{self.kind.value} arrivals cannot join")
            if not self.arrival_day < joined_on <= self.departure_day:
                raise ValueError("an arrival can only join while staying or when the stay ends")
            if day >= joined_on:
                return ArrivalState.JOINED
        if day < self.arrival_day:
            return ArrivalState.SCHEDULED
        if day == self.arrival_day:
            return ArrivalState.ARRIVED
        if day < self.departure_day:
            return ArrivalState.STAYING
        return ArrivalState.DEPARTED
