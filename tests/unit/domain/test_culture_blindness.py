"""Culture blindness: swapping every presentation field must not move the canonical event stream.

Canonical state (values, relationships, events, goals, skills' numbers) is held fixed while the
presentation layer (names, aliases, portrait specs, voices, display strings) is replaced by
each shipped culture pack and by adversarial profiles. The simulation is replayed through the
real domain functions and the resulting streams must be identical.
"""

from __future__ import annotations

import ast
import dataclasses
import enum
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import anyio
import pytest

from wuxia.domain.agents import decision as decision_module
from wuxia.domain.agents.actions import ActionResult
from wuxia.domain.agents.memory_hooks import build_relationship_memory_hooks
from wuxia.domain.agents.models import (
    Agent,
    AgentSkill,
    CultivationStage,
    Goal,
    GoalType,
    Memory,
    MemoryType,
    Relationship,
    RelationshipType,
    SkillCategory,
    Trait,
)
from wuxia.domain.agents.perception import (
    AgentSnapshot,
    Perception,
    SectSnapshot,
    Stimulus,
    StimulusType,
)
from wuxia.domain.agents.relationship_interactions import (
    RelationshipInteractionKind,
    build_story_hook,
    get_interaction_rule,
)
from wuxia.domain.agents.relationship_triggers import process_event
from wuxia.domain.agents.simulation import AgentSimulator
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.events.models import Event, EventParticipant, EventParticipantRole, EventType
from wuxia.domain.events.story_chain_rules import build_story_chain_steps
from wuxia.domain.generation.prng import DeterministicPRNG
from wuxia.domain.sect.models import SectTier

SRC_ROOT = Path(__file__).resolve().parents[3] / "src" / "wuxia"
NAMESPACE = uuid.UUID("5c1d3a52-6f0e-4c1b-9d7e-0b6f6f0d9c11")
EPOCH = datetime(2026, 1, 1, tzinfo=UTC)
CULTURES = ("wuxia", "nordic", "scholar", "great_river")
ROUNDS = 3
SEEDS = tuple(range(60))
TRAIT_NAMES = ("aggression", "ambition", "loyalty", "caution", "diligence")
STIMULI = tuple(StimulusType)
INTERACTION_EVENTS = (
    EventType.CONFLICT,
    EventType.BETRAYAL,
    EventType.TRAINING,
    EventType.RITUAL,
    EventType.DEATH,
    EventType.DISCOVERY,
)
ROLES = tuple(EventParticipantRole)


def _uid(*parts: object) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, ":".join(str(p) for p in parts))


# --- canonical scenario: everything the simulation is allowed to depend on -----------------


@dataclass(frozen=True)
class SkillCanon:
    skill_id: uuid.UUID
    category: SkillCategory
    level: int
    xp: int


@dataclass(frozen=True)
class MemoryCanon:
    memory_type: MemoryType
    importance: float
    emotional_weight: float
    age_hours: int


@dataclass(frozen=True)
class ActorCanon:
    agent_id: uuid.UUID
    stage: CultivationStage
    loyalty: float
    qi_affinity: float
    traits: tuple[tuple[str, float], ...]
    goals: tuple[tuple[GoalType, float], ...]
    skills: tuple[SkillCanon, ...]
    memories: tuple[MemoryCanon, ...]
    relationships: tuple[tuple[int, RelationshipType], ...]
    stimuli: tuple[tuple[tuple[StimulusType, int | None, float], ...], ...]


@dataclass(frozen=True)
class Interaction:
    kind: RelationshipInteractionKind
    event_type: EventType
    severity: float
    participants: tuple[tuple[int, EventParticipantRole], ...]


@dataclass(frozen=True)
class Canon:
    sect_id: uuid.UUID
    actors: tuple[ActorCanon, ...]
    script: tuple[tuple[Interaction, ...], ...]


def make_canon(seed: int) -> Canon:
    rng = DeterministicPRNG.from_seed("culture_blindness", 1, seed)
    sect_id = _uid("sect", seed)
    count = rng.next_int(3, 6)
    ids = [_uid("agent", seed, i) for i in range(count)]
    stages = tuple(CultivationStage)
    actors = []
    for i in range(count):
        actor_rng = rng.fork("actor", i)
        traits = tuple(
            (name, actor_rng.next_int(-100, 100) / 100)
            for name in TRAIT_NAMES
            if actor_rng.next_int(0, 1)
        )
        goals = tuple(
            (actor_rng.choose(tuple(GoalType)), actor_rng.next_int(0, 100) / 100)
            for _ in range(actor_rng.next_int(0, 2))
        )
        skills = tuple(
            SkillCanon(
                skill_id=_uid("skill", seed, i, j),
                category=actor_rng.choose(tuple(SkillCategory)),
                level=actor_rng.next_int(1, 5),
                xp=actor_rng.next_int(0, 3),  # narrow range forces ties
            )
            for j in range(actor_rng.next_int(0, 3))
        )
        memories = tuple(
            MemoryCanon(
                memory_type=actor_rng.choose(tuple(MemoryType)),
                importance=actor_rng.next_int(10, 100) / 100,
                emotional_weight=actor_rng.next_int(-100, 100) / 100,
                age_hours=actor_rng.next_int(0, 400),
            )
            for _ in range(actor_rng.next_int(0, 3))
        )
        others = [j for j in range(count) if j != i]
        relationships = tuple(
            (
                j,
                actor_rng.choose(
                    (
                        RelationshipType.NEUTRAL,
                        RelationshipType.FRIEND,
                        RelationshipType.RIVAL,
                        RelationshipType.ENEMY,
                        RelationshipType.TRUSTED_COMPANION,
                    )
                ),
            )
            for j in others
            if actor_rng.next_int(0, 2)
        )
        stimuli = tuple(
            tuple(
                (
                    actor_rng.choose(STIMULI),
                    actor_rng.choose([None, *others]),
                    actor_rng.next_int(10, 100) / 100,
                )
                for _ in range(actor_rng.next_int(0, 4))
            )
            for _ in range(ROUNDS)
        )
        actors.append(
            ActorCanon(
                agent_id=ids[i],
                stage=actor_rng.choose(stages),
                loyalty=actor_rng.next_int(0, 100) / 100,
                qi_affinity=actor_rng.next_int(50, 200) / 100,
                traits=traits,
                goals=goals,
                skills=skills,
                memories=memories,
                relationships=relationships,
                stimuli=stimuli,
            )
        )

    script = []
    for r in range(ROUNDS):
        round_rng = rng.fork("script", r)
        interactions = []
        for _ in range(round_rng.next_int(1, 3)):
            members = round_rng.shuffle(range(count))[: round_rng.next_int(2, min(3, count))]
            interactions.append(
                Interaction(
                    kind=round_rng.choose(tuple(RelationshipInteractionKind)),
                    event_type=round_rng.choose(INTERACTION_EVENTS),
                    severity=round_rng.next_int(10, 100) / 100,
                    participants=tuple(
                        (m, ROLES[k] if k < len(ROLES) else EventParticipantRole.WITNESS)
                        for k, m in enumerate(members)
                    ),
                )
            )
        script.append(tuple(interactions))
    return Canon(sect_id=sect_id, actors=tuple(actors), script=tuple(script))


# --- presentation: everything the simulation must never read -------------------------------


@dataclass(frozen=True)
class ActorPresentation:
    name: str
    aliases: tuple[str, ...]
    portrait: tuple[tuple[str, str], ...]
    voice: tuple[tuple[str, str], ...]
    skill_names: tuple[str, ...]
    memory_summary: str


@dataclass(frozen=True)
class Presentation:
    label: str
    sect_name: str
    actors: tuple[ActorPresentation, ...]


def _pack_presentation(key: str, seed: int, count: int) -> Presentation:
    pack = builtin_registry().latest(key)
    rng = DeterministicPRNG.from_seed("presentation", key, seed)
    given = rng.shuffle(pack.names.given)
    portrait_rng = rng.fork("portrait")
    voice = (
        ("form", pack.voice_card.form),
        ("summary", pack.voice_card.summary),
        ("lexicon", " ".join(pack.voice_card.lexicon)),
        ("calendar", pack.voice_card.calendar),
    )
    actors = []
    for i in range(count):
        lineage = rng.choose(pack.names.lineage) if pack.names.lineage else ""
        actors.append(
            ActorPresentation(
                name=f"{given[i]} {lineage}".strip(),
                aliases=tuple(pack.names.epithets) + (pack.display_name,),
                portrait=tuple(
                    (layer, portrait_rng.choose(options)) for layer, options in pack.portrait.layers
                ),
                voice=voice,
                skill_names=tuple(f"{key}-art-{i}-{j}" for j in range(3)),
                memory_summary=pack.lore_snippets[0].text if pack.lore_snippets else key,
            )
        )
    return Presentation(key, pack.display_name, tuple(actors))


def _adversarial(label: str, count: int, canon: Canon) -> Presentation:
    """Strings built to expose leaks: enum look-alikes, other agents' ids, orderings, extremes."""
    ascending = label == "ascending"
    enum_names = ("challenge", "rival", "enemy", "rest", "meditate", "conflict", "0", "")
    actors = []
    for i in range(count):
        rank = i if ascending else count - 1 - i
        if label == "lookalike":
            name = enum_names[i % len(enum_names)]
        elif label == "id_confusion":
            name = str(canon.actors[(i + 1) % count].agent_id)
        elif label == "extreme":
            name = ("𐍈" if i % 2 else "ﷺ") * (200 + i)
        else:
            name = f"{chr(ord('a') + rank)}{rank:03d}"
        actors.append(
            ActorPresentation(
                name=name,
                aliases=(name.upper(), name[::-1]),
                portrait=(("layer", name),),
                voice=(("form", name), ("lexicon", enum_names[(i + 3) % len(enum_names)])),
                skill_names=tuple(
                    f"{chr(ord('a') + (rank if ascending else 25 - rank))}{j}" for j in range(3)
                ),
                memory_summary=name,
            )
        )
    return Presentation(label, label, tuple(actors))


ADVERSARIAL = ("ascending", "descending", "lookalike", "id_confusion", "extreme")


def presentations_for(canon: Canon, seed: int) -> list[Presentation]:
    count = len(canon.actors)
    return [
        *(_pack_presentation(key, seed, count) for key in CULTURES),
        *(_adversarial(label, count, canon) for label in ADVERSARIAL),
    ]


# --- simulation harness: the real domain code, driven deterministically ---------------------


class _Sink:
    def __init__(self) -> None:
        self.round = 0

    async def emit(self, action: Any) -> ActionResult:
        return ActionResult(
            action_id=action.id,
            event_id=_uid("action-event", self.round, action.agent_id),
            success=True,
        )


class _Source:
    def __init__(self, canon: Canon, agents: dict[uuid.UUID, Agent]) -> None:
        self.canon = canon
        self.agents = agents
        self.round = 0
        self.presentation: Presentation | None = None

    async def build_perception(self, agent_id: str, sect_id: str) -> Perception:
        assert self.presentation is not None
        index = next(i for i, a in enumerate(self.canon.actors) if str(a.agent_id) == agent_id)
        actor = self.canon.actors[index]
        ids = [a.agent_id for a in self.canon.actors]
        me = self.agents[actor.agent_id]
        visible = tuple(
            AgentSnapshot(
                agent_id=other.agent_id,
                name=self.presentation.actors[j].name,
                cultivation_stage=other.stage,
                relationship_type=(
                    rel.relationship_type if (rel := me.relationship_with(other.agent_id)) else None
                ),
                affinity=float(rel.score) if rel else 0.0,
            )
            for j, other in enumerate(self.canon.actors)
            if j != index
        )
        stimuli = tuple(
            Stimulus(stimulus_type=t, source_id=None if s is None else ids[s], intensity=v)
            for t, s, v in actor.stimuli[self.round]
        )
        return Perception(
            agent_id=actor.agent_id,
            sect=SectSnapshot(
                sect_id=self.canon.sect_id,
                name=self.presentation.sect_name,
                tier=SectTier.MORTAL,
                qi_current=500.0,
                qi_lifetime_total=5000.0,
                active_buildings=frozenset(),
            ),
            visible_agents=visible,
            recent_events=(),
            stimuli=stimuli,
            tick_at=EPOCH + timedelta(hours=self.round * 24),
        )


def _build_agents(canon: Canon) -> dict[uuid.UUID, Agent]:
    ids = [a.agent_id for a in canon.actors]
    agents: dict[uuid.UUID, Agent] = {}
    for i, a in enumerate(canon.actors):
        agent = Agent(
            id=a.agent_id,
            sect_id=canon.sect_id,
            name="",
            cultivation_stage=a.stage,
            qi_affinity=a.qi_affinity,
            loyalty=a.loyalty,
            traits=[Trait(name, value) for name, value in a.traits],
            goals=[
                Goal(id=_uid("goal", i, k), goal_type=t, priority=p, created_at=EPOCH)
                for k, (t, p) in enumerate(a.goals)
            ],
            skills=[
                AgentSkill(
                    id=_uid("agent-skill", i, k),
                    skill_id=s.skill_id,
                    skill_name="",
                    category=s.category,
                    level=s.level,
                    xp=s.xp,
                    acquired_at=EPOCH,
                )
                for k, s in enumerate(a.skills)
            ],
            memories=[
                Memory(
                    id=_uid("memory", i, k),
                    memory_type=m.memory_type,
                    summary="",
                    importance=m.importance,
                    emotional_weight=m.emotional_weight,
                    created_at=EPOCH - timedelta(hours=m.age_hours),
                )
                for k, m in enumerate(a.memories)
            ],
            created_at=EPOCH,
        )
        for j, rel_type in a.relationships:
            agent.set_relationship(
                Relationship(
                    id=_uid("relationship", i, j),
                    target_agent_id=ids[j],
                    relationship_type=rel_type,
                    score=_score_for(rel_type),
                    previous_type=None,
                    last_event_id=None,
                    updated_at=EPOCH,
                )
            )
        agents[a.agent_id] = agent
    return agents


def _score_for(rel_type: RelationshipType) -> int:
    from wuxia.domain.agents.relationship_rules import score_for_type

    return score_for_type(rel_type)


def _apply_presentation(agents: dict[uuid.UUID, Agent], canon: Canon, pres: Presentation) -> None:
    """Rewrite every display field in place, as a mid-run culture swap would."""
    for i, actor in enumerate(canon.actors):
        agent, shown = agents[actor.agent_id], pres.actors[i]
        agent.name = shown.name
        for k, skill in enumerate(agent.skills):
            skill.skill_name = shown.skill_names[k % len(shown.skill_names)]
        for memory in agent.memories[: len(actor.memories)]:
            memory.summary = shown.memory_summary


def _plain(value: Any) -> Any:
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: _plain(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, enum.Enum):
        return value.value
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {
            str(_plain(k)): _plain(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))
        }
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted((_plain(v) for v in value), key=str)
    return value


def simulate(canon: Canon, presentations: list[Presentation]) -> list[dict[str, Any]]:
    """Run the rounds; presentation i % len is applied at the start of round i."""
    agents = _build_agents(canon)
    source = _Source(canon, agents)
    sink = _Sink()
    simulator = AgentSimulator(source, sink, noise=0.0)  # type: ignore[arg-type]
    stream: list[dict[str, Any]] = []

    for r in range(ROUNDS):
        pres = presentations[r % len(presentations)]
        _apply_presentation(agents, canon, pres)
        source.round = sink.round = r
        source.presentation = pres

        for actor in sorted(canon.actors, key=lambda a: str(a.agent_id)):
            result = anyio.run(simulator.tick, agents[actor.agent_id])
            action = result.decision.action
            stream.append(
                {
                    "kind": "decision",
                    "round": r,
                    "agent": str(actor.agent_id),
                    "action": action.action_type.value,
                    "target": None if action.target_id is None else str(action.target_id),
                    "parameters": _plain(action.parameters),
                    "score": action.score,
                    "all_scores": _plain(result.decision.all_scores),
                    "threat": result.evaluation.threat_level,
                    "opportunity": result.evaluation.opportunity_level,
                    "scored": _plain(result.evaluation.scored_stimuli),
                    "emitted": {k: v for k, v in _plain(result.result).items() if k != "action_id"},
                }
            )

        for n, interaction in enumerate(canon.script[r]):
            stream.extend(_apply_interaction(canon, agents, r, n, interaction))

    stream.append(
        {
            "kind": "final_state",
            "agents": {
                str(aid): {
                    "stage": agent.cultivation_stage.value,
                    "relationships": sorted(
                        [
                            str(rel.target_agent_id),
                            rel.relationship_type.value,
                            rel.score,
                            None if rel.previous_type is None else rel.previous_type.value,
                        ]
                        for rel in agent.relationships
                    ),
                    "memories": sorted(
                        [m.memory_type.value, m.importance, m.emotional_weight, m.replay_count]
                        for m in agent.memories
                    ),
                }
                for aid, agent in sorted(agents.items(), key=lambda kv: str(kv[0]))
            },
        }
    )
    return stream


def _apply_interaction(
    canon: Canon, agents: dict[uuid.UUID, Agent], r: int, n: int, interaction: Interaction
) -> list[dict[str, Any]]:
    ids = [a.agent_id for a in canon.actors]
    occurred = EPOCH + timedelta(hours=r * 24 + 12)
    event = Event(
        id=_uid("event", canon.sect_id, r, n),
        sect_id=canon.sect_id,
        event_type=interaction.event_type,
        severity=interaction.severity,
        context={"interaction_kind": interaction.kind.value},
        occurred_at=occurred,
        participants=[
            EventParticipant(
                event_id=_uid("event", canon.sect_id, r, n), agent_id=ids[i], role=role
            )
            for i, role in interaction.participants
        ],
    )
    records: list[dict[str, Any]] = [
        {
            "kind": "event",
            "id": str(event.id),
            "event_type": event.event_type.value,
            "severity": event.severity,
            "context": _plain(event.context),
            "participants": [[str(p.agent_id), p.role.value] for p in event.participants],
            "occurred_at": occurred.isoformat(),
        }
    ]
    transitions = process_event(event, [agents[a] for a in ids])
    opportunities = []
    for t in transitions:
        records.append({"kind": "transition", **_plain(t)})
        opportunities.append(
            {
                "source_agent_id": str(t.source_agent_id),
                "target_agent_id": str(t.target_agent_id),
                "delta": t.delta,
                "story_hook": build_story_hook(
                    kind=interaction.kind,
                    old_type=t.old_type,
                    new_type=t.new_type,
                    score_before=t.score_before,
                    score_after=t.score_after,
                ),
            }
        )
    assert get_interaction_rule(interaction.kind) is not None

    hooks = build_relationship_memory_hooks(
        event_id=event.id,
        interaction_kind=interaction.kind.value,
        opportunities=opportunities,
        occurred_at=occurred,
    )
    for k, hook in enumerate(hooks):
        records.append({"kind": "memory_hook", **_plain(hook)})
        agents[hook.agent_id].remember(
            Memory(
                id=_uid("hook-memory", event.id, k),
                memory_type=hook.memory_type,
                summary=hook.summary,
                importance=hook.importance,
                emotional_weight=hook.emotional_weight,
                created_at=hook.timestamp,
                event_id=hook.source_event_id,
            )
        )
    for step in build_story_chain_steps(
        root_event_id=event.id,
        sect_id=canon.sect_id,
        interaction_kind=interaction.kind.value,
        opportunities=opportunities,
        occurred_at=occurred,
    ):
        records.append({"kind": "chain_step", **_plain(step)})
    return records


def first_difference(a: list[dict[str, Any]], b: list[dict[str, Any]]) -> str | None:
    for index, (left, right) in enumerate(zip(a, b, strict=False)):
        if left != right:
            keys = sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))
            return f"record {index} ({left.get('kind')}) differs in {keys}"
    if len(a) != len(b):
        return f"stream length {len(a)} != {len(b)}"
    return None


# --- properties -----------------------------------------------------------------------------


@pytest.mark.parametrize("seed", SEEDS)
def test_canonical_stream_is_identical_under_every_presentation(seed: int) -> None:
    canon = make_canon(seed)
    profiles = presentations_for(canon, seed)
    baseline = simulate(canon, [profiles[0]])
    for profile in profiles[1:]:
        difference = first_difference(baseline, simulate(canon, [profile]))
        assert difference is None, (
            f"seed={seed} {profiles[0].label} vs {profile.label}: {difference}"
        )


@pytest.mark.parametrize("seed", SEEDS[:20])
def test_swapping_presentation_between_rounds_does_not_change_the_stream(seed: int) -> None:
    canon = make_canon(seed)
    profiles = presentations_for(canon, seed)
    baseline = simulate(canon, [profiles[0]])
    rotating = simulate(canon, profiles)
    assert first_difference(baseline, rotating) is None


@pytest.mark.parametrize("seed", SEEDS[:20])
def test_replay_with_identical_inputs_is_identical(seed: int) -> None:
    canon = make_canon(seed)
    profile = presentations_for(canon, seed)[0]
    assert first_difference(simulate(canon, [profile]), simulate(canon, [profile])) is None


@pytest.mark.parametrize("seed", SEEDS[:20])
def test_canonical_change_does_move_the_stream(seed: int) -> None:
    canon = make_canon(seed)
    profile = presentations_for(canon, seed)[0]
    mutated_actor = dataclasses.replace(
        canon.actors[0],
        traits=(("aggression", 1.0), ("ambition", -1.0), ("caution", 1.0)),
        stimuli=tuple(((StimulusType.RIVAL_PRESENT, None, 1.0),) for _ in range(ROUNDS)),
    )
    mutated = dataclasses.replace(canon, actors=(mutated_actor, *canon.actors[1:]))
    if mutated_actor == canon.actors[0]:
        pytest.skip("mutation was a no-op for this seed")
    assert first_difference(simulate(canon, [profile]), simulate(mutated, [profile])) is not None


def test_presentations_really_differ_and_the_scenarios_are_not_vacuous() -> None:
    action_types: set[str] = set()
    kinds: set[str] = set()
    for seed in SEEDS:
        canon = make_canon(seed)
        profiles = presentations_for(canon, seed)
        names = [tuple(a.name for a in p.actors) for p in profiles]
        assert len(set(names)) == len(profiles)
        for first in profiles[: len(CULTURES)]:
            for second in profiles[: len(CULTURES)]:
                if first is not second:
                    assert {a.name for a in first.actors}.isdisjoint(
                        {a.name for a in second.actors}
                    ) or first.label != second.label
        assert len({p.actors[0].voice for p in profiles}) > 1
        assert len({p.actors[0].portrait for p in profiles}) > 1
        for record in simulate(canon, [profiles[0]]):
            kinds.add(record["kind"])
            if record["kind"] == "decision":
                action_types.add(record["action"])
    assert {"decision", "event", "transition", "memory_hook", "chain_step", "final_state"} <= kinds
    assert len(action_types) >= 3


# --- the oracle has teeth ---------------------------------------------------------------------


def test_a_name_dependent_rule_is_detected(monkeypatch: pytest.MonkeyPatch) -> None:
    original = decision_module._score_action

    def leaky(action_type: Any, agent: Agent, evaluation: Any, now: datetime) -> float:
        name_bias = (ord(agent.name[:1] or "a") % 7) / 100
        return original(action_type, agent, evaluation, now) + name_bias

    monkeypatch.setattr(decision_module, "_score_action", leaky)
    detected = 0
    for seed in SEEDS:
        canon = make_canon(seed)
        profiles = {p.label: p for p in presentations_for(canon, seed)}
        low = simulate(canon, [profiles["ascending"]])
        high = simulate(canon, [profiles["descending"]])
        detected += first_difference(low, high) is not None
    assert detected == len(SEEDS)


def test_a_name_in_the_canonical_stream_is_detected() -> None:
    canon = make_canon(0)
    first, second = presentations_for(canon, 0)[:2]
    stream = simulate(canon, [first])
    tainted = [dict(r, leaked_name=first.actors[0].name) for r in stream]
    assert first_difference(stream, tainted) is not None
    assert not any(first.actors[0].name in str(r) for r in stream)
    assert not any(second.sect_name in str(r) for r in stream)


# --- boundary: simulation code cannot import presentation code -----------------------------

PRESENTATION_PACKAGES = ("wuxia.domain.culture", "wuxia.domain.generation")
CULTURE_FREE_MODULES = (
    "wuxia.domain.generation.prng",
    "wuxia.domain.generation.cast_taxonomy",
)
SIMULATION_ROOTS = (
    "domain/agents",
    "domain/events",
    "domain/momentum",
    "domain/sect",
    "domain/cultivation",
    "domain/qi",
    "domain/expeditions",
    "domain/diplomacy",
    "domain/tournaments",
    "domain/activity",
    "domain/archive",
    "domain/event_sourcing",
    "domain/arrivals",
    "domain/traditions",
    "application/simulation_service.py",
    "application/relationship_service.py",
    "application/memory_service.py",
    "application/sect_evolution_service.py",
    "application/rival_sect_service.py",
    "application/worker_plane.py",
)


def _imported_modules(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


def test_simulation_modules_never_import_culture_or_generation() -> None:
    offenders = []
    for root in SIMULATION_ROOTS:
        target = SRC_ROOT / root
        files = [target] if target.suffix == ".py" else sorted(target.rglob("*.py"))
        assert files, f"{root} matched nothing"
        for path in files:
            offenders += [
                f"{path.relative_to(SRC_ROOT)} imports {name}"
                for name in _imported_modules(path)
                if name.startswith(PRESENTATION_PACKAGES) and name not in CULTURE_FREE_MODULES
            ]
    assert offenders == []
