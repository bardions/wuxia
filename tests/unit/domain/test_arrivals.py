"""Arrivals: deterministic scheduling, lifecycle, and materialization into standard agents."""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import json
import random
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from wuxia.application.arrival_presentation import TITLE_ROLE, present_arrival
from wuxia.application.arrival_service import persist_arrival
from wuxia.domain.agents.models import (
    Agent,
    CultivationStage,
    RelationshipType,
)
from wuxia.domain.agents.relationship_rules import FRIEND_THRESHOLD
from wuxia.domain.arrivals import (
    Arrival,
    ArrivalContext,
    ArrivalKind,
    ArrivalMaterializer,
    ArrivalPlanner,
    ArrivalPresentation,
    ArrivalState,
    can_transition,
)
from wuxia.domain.arrivals.models import (
    ALLOWED_TRANSITIONS,
    ARRIVAL_EVENT_TYPE,
    JOINABLE_KINDS,
    LEAD_DAYS,
    STAY_DAYS,
)
from wuxia.domain.arrivals.planner import IN_FLIGHT_HORIZON
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.diplomacy.treaties import TreatyKind, TreatySpec, TreatyStatus
from wuxia.domain.events.models import EventType
from wuxia.domain.sect.models import SectTier
from wuxia.domain.sect.npc_cycles import NpcDecisionKind, derive_npc_daily_decision
from wuxia.domain.sect.rival_sects import RivalSect

SRC_ROOT = Path(__file__).resolve().parents[3] / "src" / "wuxia"
SECT = uuid.UUID(int=1)
HOSTS = (uuid.UUID(int=2), uuid.UUID(int=3), uuid.UUID(int=4))
NOW = datetime(2026, 1, 1, tzinfo=UTC)
GOLDEN_SCHEDULE_DIGEST = "034361e96dd5fb8cab8410276a6e592bba210f360859c3db8fe2d5968419b776"


def _rival(i: int) -> RivalSect:
    return RivalSect(
        id=uuid.UUID(int=100 + i),
        name=f"Rival {i}",
        tier=SectTier.MORTAL,
        doctrine="doctrine",
        aggression=0.2 + 0.15 * i,
        cunning=0.3 + 0.1 * i,
        commerce=0.7 - 0.1 * i,
        martial_pressure=0.4,
        qi_reserve=3000.0 + 1000 * i,
        preferred_locale="en-US",
        created_at=NOW,
    )


RIVALS = tuple(_rival(i) for i in range(4))


def _treaty(rival: RivalSect, status: TreatyStatus = TreatyStatus.ACTIVE) -> TreatySpec:
    return TreatySpec(
        id=uuid.UUID(int=500 + (rival.id.int % 100)),
        kind=TreatyKind.TRADE_AGREEMENT,
        initiator_sect_id=SECT,
        target_sect_id=rival.id,
        status=status,
        proposed_at=NOW,
        signed_at=NOW,
        expires_at=NOW + timedelta(days=90),
        duration_days=90,
    )


def _ctx(**overrides) -> ArrivalContext:
    base = dict(
        sect_id=SECT,
        host_agent_ids=HOSTS,
        rival_sects=RIVALS,
        treaties=(_treaty(RIVALS[0]), _treaty(RIVALS[1])),
    )
    return ArrivalContext(**{**base, **overrides})


def _digest(arrivals) -> str:
    rows = [json.dumps(dataclasses.asdict(a), sort_keys=True, default=str) for a in arrivals]
    return hashlib.sha256("\n".join(rows).encode()).hexdigest()


PLANNER = ArrivalPlanner()
YEAR = PLANNER.schedule(_ctx(), 1, 365)


# --- vocabulary and lifecycle ------------------------------------------------------------------


def test_supported_kinds_and_states_are_exactly_the_specified_ones() -> None:
    assert [k.value for k in ArrivalKind] == [
        "visitor",
        "traveler",
        "merchant",
        "envoy",
        "foreign_disciple",
    ]
    assert [s.value for s in ArrivalState] == [
        "scheduled",
        "arrived",
        "staying",
        "joined",
        "departed",
    ]


def test_transition_table_only_moves_forward() -> None:
    assert can_transition(ArrivalState.SCHEDULED, ArrivalState.ARRIVED)
    assert can_transition(ArrivalState.STAYING, ArrivalState.JOINED)
    assert can_transition(ArrivalState.STAYING, ArrivalState.DEPARTED)
    assert not can_transition(ArrivalState.SCHEDULED, ArrivalState.STAYING)
    assert not can_transition(ArrivalState.JOINED, ArrivalState.DEPARTED)
    assert not can_transition(ArrivalState.DEPARTED, ArrivalState.ARRIVED)
    assert ALLOWED_TRANSITIONS[ArrivalState.JOINED] == frozenset()
    assert ALLOWED_TRANSITIONS[ArrivalState.DEPARTED] == frozenset()


@pytest.mark.parametrize("kind", list(ArrivalKind))
def test_every_kind_walks_the_lifecycle_in_order(kind: ArrivalKind) -> None:
    arrival = next(a for a in YEAR if a.kind is kind)
    states = [arrival.state_on(day) for day in range(arrival.decided_on, arrival.departure_day + 2)]
    assert states[0] is ArrivalState.SCHEDULED
    assert states[-1] is ArrivalState.DEPARTED
    assert states.count(ArrivalState.ARRIVED) == 1
    for before, after in zip(states, states[1:], strict=False):
        assert (
            before is after
            or can_transition(before, after)
            or (before is ArrivalState.SCHEDULED and after is ArrivalState.ARRIVED)
        )
    assert ArrivalState.JOINED not in states


def test_joining_is_only_for_joinable_kinds_and_only_while_staying() -> None:
    disciple = next(a for a in YEAR if a.kind is ArrivalKind.FOREIGN_DISCIPLE)
    join_day = disciple.arrival_day + 2
    assert disciple.state_on(join_day - 1, joined_on=join_day) is ArrivalState.STAYING
    assert disciple.state_on(join_day, joined_on=join_day) is ArrivalState.JOINED
    assert disciple.state_on(join_day + 50, joined_on=join_day) is ArrivalState.JOINED
    with pytest.raises(ValueError):
        disciple.state_on(join_day, joined_on=disciple.arrival_day)
    with pytest.raises(ValueError):
        disciple.state_on(join_day, joined_on=disciple.departure_day + 1)
    for kind in set(ArrivalKind) - JOINABLE_KINDS:
        arrival = next(a for a in YEAR if a.kind is kind)
        with pytest.raises(ValueError):
            arrival.state_on(arrival.arrival_day + 1, joined_on=arrival.arrival_day + 1)


# --- deterministic scheduling ------------------------------------------------------------------


def test_same_inputs_give_identical_schedules() -> None:
    assert PLANNER.schedule(_ctx(), 1, 365) == YEAR
    assert ArrivalPlanner().schedule(_ctx(), 1, 365) == YEAR


def test_input_ordering_does_not_change_the_schedule() -> None:
    rng = random.Random(7)
    for _ in range(5):
        hosts = list(HOSTS)
        rivals = list(RIVALS)
        treaties = [_treaty(RIVALS[0]), _treaty(RIVALS[1])]
        for items in (hosts, rivals, treaties):
            rng.shuffle(items)
        shuffled = _ctx(
            host_agent_ids=tuple(hosts), rival_sects=tuple(rivals), treaties=tuple(treaties)
        )
        assert PLANNER.schedule(shuffled, 1, 365) == YEAR


def test_a_day_depends_only_on_that_day_so_windows_compose() -> None:
    assert PLANNER.schedule(_ctx(), 1, 120) + PLANNER.schedule(_ctx(), 121, 365) == YEAR
    for day in (1, 17, 90, 200, 365):
        assert PLANNER.plan_day(_ctx(), day) == tuple(a for a in YEAR if a.decided_on == day)


def test_in_flight_matches_the_full_schedule_from_any_starting_point() -> None:
    for day in (5, 40, 180, 365):
        expected = tuple(a for a in YEAR if a.decided_on <= day <= a.departure_day)
        assert PLANNER.in_flight_on(_ctx(), day) == expected


def test_different_sects_get_different_schedules() -> None:
    other = _ctx(sect_id=uuid.UUID(int=99))
    assert _digest(PLANNER.schedule(other, 1, 365)) != _digest(YEAR)


def test_golden_schedule_fingerprint_is_stable() -> None:
    assert _digest(YEAR) == GOLDEN_SCHEDULE_DIGEST, "schedule changed: bump PLANNER_VERSION"


def test_at_most_one_arrival_is_decided_per_day_with_unique_ids() -> None:
    days = [a.decided_on for a in YEAR]
    assert len(days) == len(set(days))
    assert len({a.id for a in YEAR}) == len(YEAR) == len({a.agent_id for a in YEAR})
    assert 0.15 < len(YEAR) / 365 < 0.45


def test_every_kind_is_scheduled_over_a_year() -> None:
    assert {a.kind for a in YEAR} == set(ArrivalKind)


def test_timing_and_attributes_stay_inside_their_ranges() -> None:
    for a in YEAR:
        assert LEAD_DAYS[0] <= a.arrival_day - a.decided_on <= LEAD_DAYS[1]
        low, high = STAY_DAYS[a.kind]
        assert low <= a.stay_days <= high
        assert a.host_agent_id in HOSTS
        assert 0.0 <= a.loyalty <= 1.0 and 0.5 <= a.qi_affinity <= 1.5
        assert all(-1.0 <= value <= 1.0 for _, value in a.traits)
        assert a.departure_day - a.decided_on <= IN_FLIGHT_HORIZON


def test_merchants_follow_the_npc_trade_cycle_and_envoys_the_diplomacy_cycle() -> None:
    by_id = {r.id: r for r in RIVALS}
    kinds = {
        ArrivalKind.MERCHANT: NpcDecisionKind.TRADE,
        ArrivalKind.ENVOY: NpcDecisionKind.DIPLOMACY,
    }
    seen = set()
    for a in YEAR:
        if a.kind in kinds:
            rival = by_id[a.origin_sect_id]
            decision = derive_npc_daily_decision(rival_sect=rival, simulation_day=a.decided_on)
            assert decision.decision_kind is kinds[a.kind]
            seen.add(a.kind)
        else:
            assert a.kind in {ArrivalKind.VISITOR, ArrivalKind.TRAVELER} or a.origin_sect_id
    assert seen == set(kinds)


def test_foreign_disciples_come_only_from_active_treaty_partners() -> None:
    partners = {RIVALS[0].id, RIVALS[1].id}
    disciples = [a for a in YEAR if a.kind is ArrivalKind.FOREIGN_DISCIPLE]
    assert disciples
    assert all(a.origin_sect_id in partners and a.treaty_id for a in disciples)
    inactive = _ctx(treaties=(_treaty(RIVALS[0], TreatyStatus.BREACHED),))
    assert not [
        a for a in PLANNER.schedule(inactive, 1, 365) if a.kind is ArrivalKind.FOREIGN_DISCIPLE
    ]
    stranger = _ctx(treaties=(_treaty(_rival(77)),))
    assert not [
        a for a in PLANNER.schedule(stranger, 1, 365) if a.kind is ArrivalKind.FOREIGN_DISCIPLE
    ]


def test_treaty_partners_arrive_as_friends_everyone_else_as_neutral() -> None:
    for a in YEAR:
        bonded = a.treaty_id is not None and a.kind is not ArrivalKind.VISITOR
        expected = RelationshipType.FRIEND if bonded else RelationshipType.NEUTRAL
        assert a.initial_relationship is expected
    assert any(a.initial_relationship is RelationshipType.FRIEND for a in YEAR)


def test_without_rivals_or_hosts_only_the_expected_arrivals_appear() -> None:
    alone = PLANNER.schedule(_ctx(rival_sects=(), treaties=()), 1, 365)
    assert alone and {a.kind for a in alone} == {ArrivalKind.VISITOR, ArrivalKind.TRAVELER}
    assert all(a.origin_sect_id is None for a in alone)
    assert PLANNER.schedule(_ctx(host_agent_ids=()), 1, 365) == ()


def test_planner_is_blind_to_culture_and_presentation() -> None:
    assert not [
        field
        for cls in (ArrivalContext, Arrival)
        for field in (f.name for f in dataclasses.fields(cls))
        if any(word in field for word in ("culture", "pack", "name", "title", "voice", "locale"))
    ]


def test_arrivals_carry_no_economy() -> None:
    banned = {
        "price",
        "cost",
        "currency",
        "gold",
        "coin",
        "silver",
        "goods",
        "wealth",
        "qi",
        "momentum",
    }
    assert not {f.name for f in dataclasses.fields(Arrival)} & banned
    tree_imports = set()
    for path in (SRC_ROOT / "domain" / "arrivals").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module:
                tree_imports.add(node.module)
    assert not {m for m in tree_imports if "momentum" in m or ".qi" in m or "economy" in m}


def test_arrival_domain_imports_no_presentation_code_except_the_prng() -> None:
    for path in (SRC_ROOT / "domain" / "arrivals").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            module = node.module if isinstance(node, ast.ImportFrom) else None
            if module and module.startswith(("wuxia.domain.culture", "wuxia.domain.generation")):
                assert module == "wuxia.domain.generation.prng", path.name


# --- materialization into standard agents ------------------------------------------------------


def _host(arrival: Arrival) -> Agent:
    return Agent(
        id=arrival.host_agent_id,
        sect_id=arrival.sect_id,
        name="Host",
        cultivation_stage=CultivationStage.CORE_FORMATION,
        created_at=NOW,
    )


def _materialize(arrival: Arrival, name: str = "Ari"):
    host = _host(arrival)
    return ArrivalMaterializer().materialize(
        arrival, ArrivalPresentation(name), host, now=NOW
    ), host


@pytest.mark.parametrize("kind", list(ArrivalKind))
def test_every_arrival_becomes_a_standard_agent(kind: ArrivalKind) -> None:
    arrival = next(a for a in YEAR if a.kind is kind)
    arrived, host = _materialize(arrival)
    agent = arrived.agent
    assert type(agent) is Agent
    assert (agent.id, agent.sect_id) == (arrival.agent_id, arrival.sect_id)
    assert agent.cultivation_stage is arrival.stage
    assert agent.loyalty == arrival.loyalty and agent.qi_affinity == arrival.qi_affinity
    assert {t.name: t.value for t in agent.traits} == dict(arrival.traits)
    assert agent.relationship_with(host.id) is not None
    assert host.relationship_with(agent.id) is not None
    assert arrived.metadata["role"] == kind.value
    assert arrived.metadata["arrival"]["state"] == "arrived"


@pytest.mark.parametrize("kind", list(ArrivalKind))
def test_arrival_events_use_the_existing_taxonomy(kind: ArrivalKind) -> None:
    arrival = next(a for a in YEAR if a.kind is kind)
    event = _materialize(arrival)[0].event
    assert event.event_type is ARRIVAL_EVENT_TYPE[kind]
    assert event.event_type in {EventType.TRADE, EventType.DIPLOMACY, EventType.DISCOVERY}
    assert {p.agent_id for p in event.participants} == {arrival.agent_id, arrival.host_agent_id}
    assert event.context["system"] == "arrival"
    assert ARRIVAL_EVENT_TYPE[ArrivalKind.MERCHANT] is EventType.TRADE
    assert ARRIVAL_EVENT_TYPE[ArrivalKind.ENVOY] is EventType.DIPLOMACY


def test_relationships_move_only_by_the_existing_rules() -> None:
    visitor = next(a for a in YEAR if a.kind is ArrivalKind.VISITOR)
    arrived, host = _materialize(visitor)
    assert arrived.agent.relationship_with(host.id).score == 8  # DISCOVERY initiator delta
    assert host.relationship_with(arrived.agent.id).score == 5  # DISCOVERY witness delta
    merchant = next(a for a in YEAR if a.kind is ArrivalKind.MERCHANT)
    arrived, host = _materialize(merchant)
    start = {RelationshipType.NEUTRAL: 0, RelationshipType.FRIEND: 40}[
        merchant.initial_relationship
    ]
    assert arrived.agent.relationship_with(host.id).score == start  # trade has no delta rule


def test_materialization_is_replay_safe_and_name_independent() -> None:
    arrival = next(a for a in YEAR if a.kind is ArrivalKind.ENVOY)
    runs = [_materialize(arrival, name)[0] for name in ("Ari", "Bjorn", "李明")]
    assert len({r.event.id for r in runs}) == 1
    assert len({json.dumps(r.event.context, sort_keys=True) for r in runs}) == 1
    assert len({r.agent.id for r in runs}) == 1
    assert len({str(r.metadata["arrival"]) for r in runs}) == 1
    assert len({r.agent.name for r in runs}) == 3
    assert all("Ari" not in str(r.event.context) for r in runs)


def test_materialization_rejects_the_wrong_host_or_sect() -> None:
    arrival = YEAR[0]
    stranger = dataclasses.replace(_host(arrival), id=uuid.UUID(int=999))
    with pytest.raises(ValueError):
        ArrivalMaterializer().materialize(arrival, ArrivalPresentation("X"), stranger, now=NOW)
    elsewhere = dataclasses.replace(_host(arrival), sect_id=uuid.UUID(int=998))
    with pytest.raises(ValueError):
        ArrivalMaterializer().materialize(arrival, ArrivalPresentation("X"), elsewhere, now=NOW)


def _befriend(agent: Agent, host: Agent, score: int) -> None:
    agent.relationship_with(host.id).score = score
    host.relationship_with(agent.id).score = score


def test_a_foreign_disciple_who_befriends_the_host_joins_and_is_mentored() -> None:
    arrival = next(a for a in YEAR if a.kind is ArrivalKind.FOREIGN_DISCIPLE)
    arrived, host = _materialize(arrival)
    _befriend(arrived.agent, host, FRIEND_THRESHOLD + 5)
    outcome = ArrivalMaterializer().resolve_departure(arrival, arrived.agent, host, now=NOW)
    assert outcome.state is ArrivalState.JOINED
    assert outcome.event.event_type is EventType.ALLIANCE
    assert host.relationship_with(arrived.agent.id).relationship_type is RelationshipType.MENTOR
    assert arrived.agent.relationship_with(host.id).relationship_type is RelationshipType.DISCIPLE


def test_a_guest_without_a_mutual_bond_departs() -> None:
    arrival = next(a for a in YEAR if a.kind is ArrivalKind.TRAVELER)
    arrived, host = _materialize(arrival)
    _befriend(arrived.agent, host, FRIEND_THRESHOLD - 1)
    outcome = ArrivalMaterializer().resolve_departure(arrival, arrived.agent, host, now=NOW)
    assert outcome.state is ArrivalState.DEPARTED
    host.relationship_with(arrived.agent.id).score = 100
    arrived.agent.relationship_with(host.id).score = FRIEND_THRESHOLD - 1
    assert (
        ArrivalMaterializer().resolve_departure(arrival, arrived.agent, host, now=NOW).state
        is ArrivalState.DEPARTED
    )


@pytest.mark.parametrize("kind", [ArrivalKind.MERCHANT, ArrivalKind.ENVOY])
def test_representatives_never_join_however_close(kind: ArrivalKind) -> None:
    arrival = next(a for a in YEAR if a.kind is kind)
    arrived, host = _materialize(arrival)
    _befriend(arrived.agent, host, 100)
    outcome = ArrivalMaterializer().resolve_departure(arrival, arrived.agent, host, now=NOW)
    assert outcome.state is ArrivalState.DEPARTED
    assert outcome.event.context["state"] == "departed"


def test_outcome_state_is_reachable_from_staying() -> None:
    assert can_transition(ArrivalState.STAYING, ArrivalState.JOINED)
    assert can_transition(ArrivalState.STAYING, ArrivalState.DEPARTED)


# --- presentation at the edge ------------------------------------------------------------------


@pytest.mark.parametrize("key", ["wuxia", "nordic", "scholar", "great_river"])
def test_presentation_comes_from_the_pack_and_never_changes_the_arrival(key: str) -> None:
    pack = builtin_registry().latest(key)
    for kind in ArrivalKind:
        arrival = next(a for a in YEAR if a.kind is kind)
        shown = present_arrival(arrival, pack)
        assert shown == present_arrival(arrival, pack)
        assert shown.name and shown.title == pack.title_for(TITLE_ROLE[kind])
        assert shown.culture_pack == builtin_registry().pin(key).to_dict()
        assert any(shown.name.startswith(given) for given in pack.names.given)


def test_each_culture_names_the_same_arrival_differently() -> None:
    arrival = YEAR[0]
    names = {
        key: present_arrival(arrival, builtin_registry().latest(key)).name
        for key in ("wuxia", "nordic", "scholar", "great_river")
    }
    assert len(set(names.values())) == 4


def test_title_roles_exist_in_every_pack() -> None:
    for key in ("wuxia", "nordic", "scholar", "great_river"):
        pack = builtin_registry().latest(key)
        for role in TITLE_ROLE.values():
            assert pack.title_for(role)


# --- persistence as an ordinary agent ----------------------------------------------------------


class _Session:
    def __init__(self, existing: set[uuid.UUID] | None = None) -> None:
        self.added: list = []
        self.existing = existing or set()
        self.flushes = 0

    async def get(self, _model, key):
        return object() if key in self.existing else None

    def add(self, row) -> None:
        self.added.append(row)

    async def flush(self) -> None:
        self.flushes += 1


@pytest.mark.asyncio
async def test_persisting_writes_an_ordinary_agent_event_and_both_relationships() -> None:
    arrival = next(a for a in YEAR if a.kind is ArrivalKind.TRAVELER)
    arrived, _ = _materialize(arrival)
    session = _Session()
    assert await persist_arrival(session, arrived) is True  # type: ignore[arg-type]
    names = [type(row).__name__ for row in session.added]
    assert names.count("AgentORM") == 1
    assert names.count("EventORM") == 1
    assert names.count("EventParticipantORM") == 2
    assert names.count("RelationshipORM") == 2
    agent_row = next(r for r in session.added if type(r).__name__ == "AgentORM")
    assert agent_row.id == arrival.agent_id
    assert agent_row.traits == [arrived.metadata]
    assert agent_row.traits[0]["role"] == "traveler"


@pytest.mark.asyncio
async def test_persisting_twice_is_a_no_op() -> None:
    arrival = YEAR[0]
    arrived, _ = _materialize(arrival)
    session = _Session(existing={arrival.agent_id})
    assert await persist_arrival(session, arrived) is False  # type: ignore[arg-type]
    assert session.added == []
