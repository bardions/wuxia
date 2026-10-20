"""Deterministic agent actions for one sect-day simulation run."""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.memory_service import MemoryMaterializationService
from wuxia.application.relationship_service import RelationshipService
from wuxia.domain.agents.actions import ActionType
from wuxia.domain.agents.decision import decide
from wuxia.domain.agents.evaluation import evaluate
from wuxia.domain.agents.memory_hooks import (
    MemoryCategory,
    MemoryHook,
    build_relationship_memory_hooks,
)
from wuxia.domain.agents.models import (
    Agent,
    CultivationStage,
    Goal,
    GoalCategory,
    GoalType,
    Memory,
    MemoryType,
    Relationship,
    RelationshipType,
    Trait,
)
from wuxia.domain.agents.perception import Perception, SectSnapshot
from wuxia.domain.agents.relationship_interactions import RelationshipInteractionKind
from wuxia.domain.event_sourcing.events import DailyAgentActionEvent, EventMetadata
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.memories import MemoryORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


@dataclass(frozen=True)
class DailyProductionResult:
    actions: int
    events: int


class DailySimulationProducer:
    """Seed missing goals and execute supported, replay-safe daily actions."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._relationships = RelationshipService(session)

    async def produce(
        self,
        *,
        sect_id: uuid.UUID,
        simulation_date: date,
        deterministic_seed: int = 0,
    ) -> DailyProductionResult:
        sect = await self._session.scalar(
            select(SectORM).where(SectORM.id == sect_id).with_for_update()
        )
        if sect is None:
            raise ValueError("Daily simulation requires an existing sect")
        agents = list(
            (
                await self._session.scalars(
                    select(AgentORM)
                    .where(
                        AgentORM.sect_id == sect_id,
                        AgentORM.created_at
                        < datetime.combine(
                            simulation_date,
                            time.max,
                            tzinfo=UTC,
                        ),
                    )
                    .order_by(AgentORM.created_at.asc(), AgentORM.id.asc())
                )
            ).all()
        )
        action_ids = {
            row.id: _stable_id("daily-agent-action", sect_id, simulation_date, row.id)
            for row in agents
        }
        event_ids = {
            agent_id: _stable_id("daily-agent-event", sect_id, simulation_date, action_id)
            for agent_id, action_id in action_ids.items()
        }
        existing_ids = set(
            (
                await self._session.scalars(
                    select(EventORM.id).where(EventORM.id.in_(event_ids.values()))
                )
            ).all()
        )
        if len(existing_ids) == len(agents):
            return DailyProductionResult(actions=0, events=0)
        earlier_run = await self._session.scalar(
            select(DailySimulationRunORM.id)
            .where(
                DailySimulationRunORM.sect_id == sect_id,
                DailySimulationRunORM.simulation_date < simulation_date,
                DailySimulationRunORM.committed_at.is_(None),
            )
            .limit(1)
        )
        later_event = await self._session.scalar(
            select(WorldEventORM.event_id)
            .where(
                WorldEventORM.sect_id == sect_id,
                WorldEventORM.kind == "daily.agent.action",
                WorldEventORM.occurred_at > datetime.combine(simulation_date, time.max, tzinfo=UTC),
            )
            .limit(1)
        )
        if earlier_run is not None or later_event is not None:
            raise ValueError("Daily production must execute in chronological sect-day order")
        goals_changed = self._ensure_founding_goals(agents)
        if goals_changed:
            await self._session.flush()

        actions = events = 0
        for index, row in enumerate(agents):
            occurred_at = datetime.combine(simulation_date, time.max, tzinfo=UTC) - timedelta(
                microseconds=len(agents) - index,
            )
            action_id, event_id = action_ids[row.id], event_ids[row.id]
            if event_id in existing_ids:
                continue
            known_rows = (
                await self._session.scalars(
                    select(RelationshipORM).where(RelationshipORM.source_agent_id == row.id)
                )
            ).all()
            known = {relationship.target_agent_id: relationship for relationship in known_rows}
            target_rows = sorted(
                (target for target in agents if target.id != row.id),
                key=lambda target: _stable_id(deterministic_seed, row.id, target.id).hex,
            )
            relationships = [
                Relationship(
                    id=known[target.id].id if target.id in known else _stable_id(row.id, target.id),
                    target_agent_id=target.id,
                    relationship_type=known[target.id].relationship_type
                    if target.id in known
                    else RelationshipType.NEUTRAL,
                    score=known[target.id].score if target.id in known else 0,
                    previous_type=known[target.id].previous_type if target.id in known else None,
                    last_event_id=known[target.id].last_event_id if target.id in known else None,
                    updated_at=occurred_at,
                )
                for target in target_rows
            ]
            agent = _domain_agent(row, goals=_domain_goals(row), relationships=relationships)
            memory_rows = (
                await self._session.scalars(
                    select(MemoryORM)
                    .where(
                        MemoryORM.agent_id == row.id,
                        MemoryORM.timestamp < occurred_at.replace(tzinfo=None),
                    )
                    .order_by(MemoryORM.timestamp.desc(), MemoryORM.id.desc())
                    .limit(64)
                )
            ).all()
            for memory in reversed(memory_rows):
                agent.remember(
                    Memory(
                        id=memory.id,
                        memory_type=memory.memory_type,
                        summary=memory.summary,
                        importance=memory.importance,
                        emotional_weight=memory.emotional_weight,
                        created_at=_utc(memory.timestamp),
                        event_id=memory.source_event_id or memory.event_id,
                        expires_at=_utc(memory.expires_at) if memory.expires_at else None,
                        replay_count=memory.replay_count,
                        last_recalled_at=_utc(memory.last_recalled_at)
                        if memory.last_recalled_at
                        else None,
                    )
                )
            perception = Perception(
                agent_id=agent.id,
                sect=SectSnapshot(
                    sect_id=sect_id,
                    name=sect.name,
                    tier=sect.tier,
                    qi_current=0,
                    qi_lifetime_total=0,
                    active_buildings=frozenset(),
                ),
                visible_agents=(),
                recent_events=(),
                stimuli=(),
                tick_at=occurred_at,
            )
            decision = decide(
                agent,
                evaluate(agent, perception),
                noise=0,
                now=occurred_at,
                available_actions=frozenset(
                    {
                        ActionType.MEDITATE,
                        ActionType.FORGE_ALLIANCE,
                        ActionType.REST,
                    }
                ),
            )
            context = {
                "producer": "daily_simulation_v1",
                "agent_action_id": str(action_id),
                "action": decision.action.action_type.value,
                "agent_id": str(agent.id),
                "deterministic_seed": deterministic_seed,
                "simulation_date": simulation_date.isoformat(),
                "goal_ids": [str(goal.id) for goal in agent.active_goals()],
                "memory_event_ids": sorted(
                    {str(memory.event_id) for memory in agent.memories if memory.event_id}
                ),
                "decision_scores": {
                    kind.value: score for kind, score in decision.all_scores.items()
                },
            }
            if decision.action.action_type == ActionType.FORGE_ALLIANCE:
                interaction = await self._relationships.apply_interaction(
                    sect_id=sect_id,
                    source_agent_id=agent.id,
                    target_agent_id=decision.action.target_id,
                    interaction_kind=RelationshipInteractionKind.FORGE_ALLIANCE,
                    occurred_at=occurred_at,
                    event_id=event_id,
                    action_id=action_id,
                    action_context=context,
                )
                await MemoryMaterializationService(self._session).upsert_hooks(
                    build_relationship_memory_hooks(
                        event_id=event_id,
                        interaction_kind=RelationshipInteractionKind.FORGE_ALLIANCE.value,
                        opportunities=[
                            {
                                "source_agent_id": str(item.source_agent_id),
                                "target_agent_id": str(item.target_agent_id),
                                "delta": item.delta,
                                "story_hook": item.hook,
                            }
                            for item in interaction.opportunities
                        ],
                        occurred_at=occurred_at,
                        agent_names={member.id: member.name for member in agents},
                    )
                )
            else:
                event = EventORM(
                    id=event_id,
                    sect_id=sect_id,
                    event_type=EventType.RITUAL,
                    severity=0.1,
                    occurred_at=occurred_at,
                    context={
                        **context,
                        "system": "daily_agent",
                        "outcome": "practice"
                        if decision.action.action_type == ActionType.MEDITATE
                        else "rest",
                    },
                )
                self._session.add(event)
                await self._session.flush()
                self._session.add(
                    EventParticipantORM(
                        event_id=event_id,
                        agent_id=agent.id,
                        role=EventParticipantRole.INITIATOR,
                    )
                )
                self._session.add(
                    EventOutboxORM(
                        id=_stable_id(event_id, "outbox"),
                        event_id=event_id,
                        kind="daily.agent.recorded",
                        idempotency_key=f"daily-agent:{event_id}",
                        payload={"event_id": str(event_id), "sect_id": str(sect_id), **context},
                        metadata_json={"source": "daily_simulation_v1"},
                        status="published",
                        created_at=occurred_at,
                        published_at=occurred_at,
                    )
                )
                if decision.action.action_type == ActionType.MEDITATE:
                    await MemoryMaterializationService(self._session).upsert_hooks(
                        [
                            MemoryHook(
                                agent_id=agent.id,
                                summary="Practised meditation.",
                                source_event_id=event_id,
                                importance=0.25,
                                emotional_weight=0.2,
                                timestamp=occurred_at,
                                memory_type=MemoryType.TRAINING,
                                category=MemoryCategory.TRAINING,
                            )
                        ]
                    )
            recorded = await self._session.get(EventORM, event_id)
            await PostgresEventStore(lambda: self._session).append_many_in_session(
                self._session,
                [
                    DailyAgentActionEvent(
                        meta=EventMetadata(
                            event_id=event_id,
                            stream_id=sect_id,
                            actor_id=agent.id,
                            sect_id=sect_id,
                            occurred_at=occurred_at,
                            correlation_id=action_id,
                        ),
                        payload={
                            "event_type": recorded.event_type.value,
                            "context": recorded.context,
                        },
                    )
                ],
            )
            actions += 1
            events += 1
            await self._session.flush()
        return DailyProductionResult(actions=actions, events=events)

    def _ensure_founding_goals(self, agents: list[AgentORM]) -> bool:
        changed = False
        for row in agents:
            goals = list(row.goals or [])
            if goals:
                continue
            role = _founding_role(row)
            goal_type = {
                "sect_master": GoalType.LEAD_SECT,
                "founding_elder": GoalType.BUILD_ALLIANCE,
            }.get(role, GoalType.LEARN_SKILL)
            category = {
                GoalType.LEAD_SECT: GoalCategory.STATUS,
                GoalType.BUILD_ALLIANCE: GoalCategory.STATUS,
                GoalType.LEARN_SKILL: GoalCategory.PERSONAL_GROWTH,
            }[goal_type]
            goal = Goal(
                id=_stable_id("founding-goal", row.sect_id, row.id, goal_type.value),
                goal_type=goal_type,
                priority=0.7,
                goal_category=category,
                created_at=row.created_at,
            )
            row.goals = [_goal_to_json(goal)]
            changed = True
        return changed


def _founding_role(row: AgentORM) -> str | None:
    for trait in row.traits or []:
        if isinstance(trait, dict) and isinstance(trait.get("role"), str):
            return trait["role"]
    return None


def _goal_to_json(goal: Goal) -> dict[str, object]:
    return {
        "id": str(goal.id),
        "goal_type": goal.goal_type.value,
        "priority": goal.priority,
        "target_id": str(goal.target_id) if goal.target_id else None,
        "progress": goal.progress,
        "completed": goal.completed,
        "goal_category": goal.goal_category.value if goal.goal_category else None,
        "created_at": goal.created_at.isoformat() if goal.created_at else None,
    }


def _domain_goals(row: AgentORM) -> list[Goal]:
    goals: list[Goal] = []
    for raw in row.goals or []:
        if not isinstance(raw, dict):
            continue
        try:
            goal_type = GoalType(str(raw["goal_type"]))
            category_value = raw.get("goal_category")
            category = GoalCategory(str(category_value)) if category_value else None
            goal_id = uuid.UUID(str(raw["id"]))
        except (KeyError, TypeError, ValueError):
            continue
        goals.append(
            Goal(
                id=goal_id,
                goal_type=goal_type,
                priority=float(raw.get("priority", 0.5)),
                target_id=uuid.UUID(str(raw["target_id"])) if raw.get("target_id") else None,
                progress=float(raw.get("progress", 0.0)),
                completed=bool(raw.get("completed", False)),
                goal_category=category,
            )
        )
    return goals


def _domain_agent(
    row: AgentORM,
    *,
    goals: list[Goal],
    relationships: list[Relationship],
) -> Agent:
    traits = []
    for raw in row.traits or []:
        if not isinstance(raw, dict):
            continue
        name, value = raw.get("name"), raw.get("value")
        if isinstance(name, str) and isinstance(value, (int, float)):
            traits.append(Trait(name=name, value=float(value)))
    return Agent(
        id=row.id,
        sect_id=row.sect_id,
        name=row.name,
        cultivation_stage=CultivationStage(row.cultivation_stage),
        qi_affinity=row.qi_affinity,
        loyalty=row.loyalty,
        traits=traits,
        goals=goals,
        relationships=relationships,
        created_at=row.created_at,
    )


def _stable_id(*parts: object) -> uuid.UUID:
    value = ":".join(str(part) for part in parts)
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return uuid.uuid5(uuid.NAMESPACE_URL, digest)


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
