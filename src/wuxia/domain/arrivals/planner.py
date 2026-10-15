"""Deterministic arrival scheduling from the existing NPC trade/diplomacy cycle and treaties."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from wuxia.domain.agents.models import RelationshipType
from wuxia.domain.arrivals.models import (
    ARRIVAL_NAMESPACE,
    ARRIVAL_STAGES,
    LEAD_DAYS,
    STAY_DAYS,
    TRAIT_AXES,
    Arrival,
    ArrivalKind,
)
from wuxia.domain.diplomacy.treaties import TreatySpec, TreatyStatus
from wuxia.domain.generation.prng import DeterministicPRNG
from wuxia.domain.sect.npc_cycles import NpcDecisionKind, derive_npc_daily_decision
from wuxia.domain.sect.rival_sects import RivalSect

PLANNER_VERSION = 1
# Longest time between a decision and the end of the visit.
IN_FLIGHT_HORIZON = LEAD_DAYS[1] + max(high for _, high in STAY_DAYS.values())

_KIND_ORDER = tuple(ArrivalKind)
_TREATY_BOND = frozenset({ArrivalKind.MERCHANT, ArrivalKind.ENVOY, ArrivalKind.FOREIGN_DISCIPLE})


@dataclass(frozen=True)
class ArrivalContext:
    """Everything the planner may read. Treaties are those active for the planned days."""

    sect_id: uuid.UUID
    host_agent_ids: tuple[uuid.UUID, ...]
    rival_sects: tuple[RivalSect, ...] = ()
    treaties: tuple[TreatySpec, ...] = ()


@dataclass(frozen=True)
class _Candidate:
    kind: ArrivalKind
    origin: uuid.UUID | None
    treaty_id: uuid.UUID | None

    @property
    def sort_key(self) -> tuple[int, str]:
        return _KIND_ORDER.index(self.kind), str(self.origin or "")


def _active_treaties_by_origin(ctx: ArrivalContext) -> dict[uuid.UUID, TreatySpec]:
    known = {rival.id for rival in ctx.rival_sects}
    found: dict[uuid.UUID, TreatySpec] = {}
    for treaty in sorted(ctx.treaties, key=lambda t: str(t.id)):
        if treaty.status is not TreatyStatus.ACTIVE:
            continue
        if ctx.sect_id == treaty.initiator_sect_id:
            other = treaty.target_sect_id
        elif ctx.sect_id == treaty.target_sect_id:
            other = treaty.initiator_sect_id
        else:
            continue
        if other in known:
            found.setdefault(other, treaty)
    return found


class ArrivalPlanner:
    """At most one arrival is decided per day, so any day's plan depends only on that day."""

    def plan_day(self, ctx: ArrivalContext, day: int) -> tuple[Arrival, ...]:
        hosts = tuple(sorted(set(ctx.host_agent_ids), key=str))
        if not hosts:
            return ()
        root = DeterministicPRNG.from_seed("arrivals", PLANNER_VERSION, ctx.sect_id, day)
        rivals = sorted(ctx.rival_sects, key=lambda r: str(r.id))
        treaties = _active_treaties_by_origin(ctx)
        candidates: list[_Candidate] = []

        if root.fork("visitor").next_int(0, 11) == 0:
            candidates.append(_Candidate(ArrivalKind.VISITOR, None, None))
        if root.fork("traveler").next_int(0, 15) == 0:
            candidates.append(_Candidate(ArrivalKind.TRAVELER, None, None))
        for rival in rivals:
            decision = derive_npc_daily_decision(rival_sect=rival, simulation_day=day).decision_kind
            treaty = treaties.get(rival.id)
            treaty_id = treaty.id if treaty else None
            if (
                decision is NpcDecisionKind.TRADE
                and root.fork("merchant", rival.id).next_int(0, 11) == 0
            ):
                candidates.append(_Candidate(ArrivalKind.MERCHANT, rival.id, treaty_id))
            if (
                decision is NpcDecisionKind.DIPLOMACY
                and root.fork("envoy", rival.id).next_int(0, 11) == 0
            ):
                candidates.append(_Candidate(ArrivalKind.ENVOY, rival.id, treaty_id))
            if treaty and root.fork("disciple", rival.id).next_int(0, 29) == 0:
                candidates.append(_Candidate(ArrivalKind.FOREIGN_DISCIPLE, rival.id, treaty.id))

        if not candidates:
            return ()
        chosen = root.fork("pick").choose(sorted(candidates, key=lambda c: c.sort_key))
        return (self._detail(ctx, day, chosen, hosts, root.fork("details", chosen.kind.value)),)

    def schedule(self, ctx: ArrivalContext, first_day: int, last_day: int) -> tuple[Arrival, ...]:
        """Arrivals decided on days first_day..last_day, in decision order."""
        return tuple(a for day in range(first_day, last_day + 1) for a in self.plan_day(ctx, day))

    def in_flight_on(self, ctx: ArrivalContext, day: int) -> tuple[Arrival, ...]:
        """Arrivals decided by `day` that have not yet departed according to the schedule."""
        window = self.schedule(ctx, day - IN_FLIGHT_HORIZON, day)
        return tuple(a for a in window if a.departure_day >= day)

    @staticmethod
    def _detail(
        ctx: ArrivalContext,
        day: int,
        candidate: _Candidate,
        hosts: Sequence[uuid.UUID],
        rng: DeterministicPRNG,
    ) -> Arrival:
        kind = candidate.kind
        stay_low, stay_high = STAY_DAYS[kind]
        bonded = candidate.treaty_id is not None and kind in _TREATY_BOND
        return Arrival(
            id=uuid.uuid5(ARRIVAL_NAMESPACE, f"arrival:{ctx.sect_id}:{day}"),
            sect_id=ctx.sect_id,
            kind=kind,
            decided_on=day,
            arrival_day=day + rng.next_int(*LEAD_DAYS),
            stay_days=rng.next_int(stay_low, stay_high),
            host_agent_id=rng.choose(hosts),
            origin_sect_id=candidate.origin,
            treaty_id=candidate.treaty_id,
            stage=rng.choose(ARRIVAL_STAGES[kind]),
            loyalty=rng.next_int(30, 90) / 100,
            qi_affinity=rng.next_int(70, 130) / 100,
            traits=tuple((axis, rng.next_int(-100, 100) / 100) for axis in TRAIT_AXES),
            initial_relationship=(RelationshipType.FRIEND if bonded else RelationshipType.NEUTRAL),
        )
