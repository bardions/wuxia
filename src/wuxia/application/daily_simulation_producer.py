"""Deterministic agent actions for one sect-day simulation run."""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.founding_situation_contract import (
    FoundingSituationRoot,
    RecordReviewLifecyclePayload,
)
from wuxia.application.memory_service import MemoryMaterializationService
from wuxia.application.relationship_service import RelationshipService
from wuxia.application.story_issue_projection import StoryIssueProjectionService
from wuxia.core.config import settings
from wuxia.domain.agents.actions import ActionType
from wuxia.domain.agents.decision import decide
from wuxia.domain.agents.evaluation import evaluate
from wuxia.domain.agents.memory_hooks import (
    MemoryCategory,
    MemoryHook,
    build_record_review_memory_hooks,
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
from wuxia.domain.agents.perception import Perception, SectSnapshot, Stimulus, StimulusType
from wuxia.domain.agents.relationship_interactions import RelationshipInteractionKind
from wuxia.domain.event_sourcing.events import (
    DailyAgentActionEvent,
    EventKind,
    EventMetadata,
    RecordReviewRequestedEvent,
)
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.story_prioritization import StoryThreadStatus
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.memories import MemoryORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.story_issues import StoryIssueThreadORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


@dataclass(frozen=True)
class DailyProductionResult:
    actions: int
    events: int


@dataclass(frozen=True)
class _PendingRecordReview:
    root_event_id: uuid.UUID
    deferred_response_event_id: uuid.UUID
    claimant_agent_id: uuid.UUID
    elder_agent_id: uuid.UUID
    situation_key: str
    policy_version: int


class DailySimulationProducer:
    """Seed missing goals and execute supported, replay-safe daily actions."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._relationships = RelationshipService(session)
        self._story_issues = StoryIssueProjectionService(session)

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
                WorldEventORM.simulation_date > simulation_date,
            )
            .limit(1)
        )
        if earlier_run is not None or later_event is not None:
            raise ValueError("Daily production must execute in chronological sect-day order")
        pending_reviews = await self._pending_record_reviews(
            sect_id=sect_id,
            simulation_date=simulation_date,
            agent_ids={agent.id for agent in agents},
        )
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
            pending_review = pending_reviews.get(row.id)
            memory_rows = (
                await self._session.scalars(
                    select(MemoryORM)
                    .join(
                        EventORM,
                        EventORM.id == func.coalesce(MemoryORM.source_event_id, MemoryORM.event_id),
                    )
                    .where(
                        MemoryORM.agent_id == row.id,
                        EventORM.sect_id == sect_id,
                        EventORM.simulation_date.is_not(None),
                        EventORM.simulation_date <= simulation_date,
                    )
                    .order_by(
                        EventORM.simulation_date.desc(),
                        EventORM.stream_version.desc().nulls_last(),
                        EventORM.id.desc(),
                        MemoryORM.id.desc(),
                    )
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
                stimuli=(
                    (
                        Stimulus(
                            StimulusType.FOUNDING_RECORD_REVIEW_PENDING,
                            pending_review.root_event_id,
                            1.0,
                            target_id=pending_review.elder_agent_id,
                            related_event_id=pending_review.deferred_response_event_id,
                        ),
                    )
                    if pending_review is not None
                    else ()
                ),
                tick_at=occurred_at,
            )
            available_actions = {
                ActionType.MEDITATE,
                ActionType.FORGE_ALLIANCE,
                ActionType.REST,
            }
            priority_actions: tuple[ActionType, ...] = ()
            if pending_review is not None:
                available_actions.add(ActionType.REQUEST_RECORD_REVIEW)
                priority_actions = (ActionType.REQUEST_RECORD_REVIEW,)
            decision = decide(
                agent,
                evaluate(agent, perception),
                noise=0,
                now=occurred_at,
                available_actions=frozenset(available_actions),
                priority_actions=priority_actions,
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
            if decision.action.action_type == ActionType.REQUEST_RECORD_REVIEW:
                if pending_review is None:
                    raise ValueError("Review action requires an eligible founding review.")
                lifecycle = RecordReviewLifecyclePayload(
                    event_type=EventType.RECORD_REVIEW_REQUESTED,
                    root_event_id=pending_review.root_event_id,
                    deferred_response_event_id=pending_review.deferred_response_event_id,
                    situation_key=pending_review.situation_key,
                    policy_version=pending_review.policy_version,
                    simulation_date=simulation_date,
                    claimant_agent_id=pending_review.claimant_agent_id,
                    elder_agent_id=pending_review.elder_agent_id,
                )
                context.update(
                    {
                        "system": "founding_record_review_v1",
                        "outcome": EventType.RECORD_REVIEW_REQUESTED.value,
                        "record_review_lifecycle": lifecycle.model_dump(mode="json"),
                    }
                )
                event = EventORM(
                    id=event_id,
                    sect_id=sect_id,
                    event_type=EventType.RECORD_REVIEW_REQUESTED,
                    severity=0.25,
                    occurred_at=occurred_at,
                    simulation_date=simulation_date,
                    context=context,
                )
                self._session.add(event)
                await self._session.flush()
                self._session.add_all(
                    [
                        EventParticipantORM(
                            event_id=event_id,
                            agent_id=agent.id,
                            role=EventParticipantRole.INITIATOR,
                        ),
                        EventParticipantORM(
                            event_id=event_id,
                            agent_id=pending_review.elder_agent_id,
                            role=EventParticipantRole.TARGET,
                        ),
                    ]
                )
                self._session.add(
                    EventOutboxORM(
                        id=_stable_id(event_id, "outbox"),
                        event_id=event_id,
                        kind=EventKind.RECORD_REVIEW_REQUESTED.value,
                        idempotency_key=f"daily-agent:{event_id}",
                        payload={"event_id": str(event_id), "sect_id": str(sect_id), **context},
                        metadata_json={
                            "source": "daily_simulation_v1",
                            "simulation_date": simulation_date.isoformat(),
                        },
                        status="published",
                        created_at=occurred_at,
                        published_at=occurred_at,
                    )
                )
                await MemoryMaterializationService(self._session).upsert_hooks(
                    build_record_review_memory_hooks(
                        event_id=event_id,
                        claimant_agent_id=agent.id,
                        elder_agent_id=pending_review.elder_agent_id,
                        occurred_at=occurred_at,
                    )
                )
                await self._session.flush()
            elif decision.action.action_type == ActionType.FORGE_ALLIANCE:
                if decision.action.target_id is None:
                    raise ValueError("Alliance action requires a target agent.")
                interaction = await self._relationships.apply_interaction(
                    sect_id=sect_id,
                    source_agent_id=agent.id,
                    target_agent_id=decision.action.target_id,
                    interaction_kind=RelationshipInteractionKind.FORGE_ALLIANCE,
                    occurred_at=occurred_at,
                    simulation_date=simulation_date,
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
                    simulation_date=simulation_date,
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
            if recorded is None:
                raise RuntimeError("Daily agent action did not persist its canonical event.")
            event_class = (
                RecordReviewRequestedEvent
                if decision.action.action_type == ActionType.REQUEST_RECORD_REVIEW
                else DailyAgentActionEvent
            )
            await PostgresEventStore(lambda: self._session).append_many_in_session(
                self._session,
                [
                    event_class(
                        meta=EventMetadata(
                            event_id=event_id,
                            stream_id=sect_id,
                            actor_id=agent.id,
                            sect_id=sect_id,
                            occurred_at=occurred_at,
                            simulation_date=simulation_date,
                            correlation_id=action_id,
                            causation_id=(
                                pending_review.deferred_response_event_id
                                if decision.action.action_type == ActionType.REQUEST_RECORD_REVIEW
                                and pending_review is not None
                                else None
                            ),
                        ),
                        payload={
                            "event_type": recorded.event_type.value,
                            "context": recorded.context,
                        },
                    )
                ],
            )
            if decision.action.action_type == ActionType.REQUEST_RECORD_REVIEW:
                if pending_review is None:
                    raise ValueError("Review action requires an eligible founding review.")
                await self._story_issues.apply_founding_record_review_request(
                    root_event_id=pending_review.root_event_id,
                    deferred_response_event_id=pending_review.deferred_response_event_id,
                    request_event_id=event_id,
                    sect_id=sect_id,
                    simulation_date=simulation_date,
                    occurred_at=occurred_at,
                )
            actions += 1
            events += 1
            await self._session.flush()
        return DailyProductionResult(actions=actions, events=events)

    async def _pending_record_reviews(
        self,
        *,
        sect_id: uuid.UUID,
        simulation_date: date,
        agent_ids: set[uuid.UUID],
    ) -> dict[uuid.UUID, _PendingRecordReview]:
        if not settings.story_issues_enabled:
            return {}
        founding_events = list(
            (
                await self._session.scalars(
                    select(EventORM)
                    .where(
                        EventORM.sect_id == sect_id,
                        EventORM.context["system"].as_string() == "founding_era",
                    )
                    .order_by(
                        EventORM.simulation_date.asc().nulls_last(),
                        EventORM.stream_version.asc().nulls_last(),
                        EventORM.id.asc(),
                    )
                )
            ).all()
        )
        roots: dict[uuid.UUID, FoundingSituationRoot] = {}
        for event in founding_events:
            if event.event_type != EventType.RITUAL or "founding_situation" not in (
                event.context or {}
            ):
                continue
            try:
                roots[event.id] = FoundingSituationRoot.model_validate(
                    event.context["founding_situation"]
                )
            except ValidationError:
                continue
        deferred = [
            event
            for event in founding_events
            if (event.context or {}).get("founding_situation_response", {}).get("response_kind")
            == "defer_for_review"
        ]
        if not roots or not deferred:
            return {}
        unresolved_threads = list(
            (
                await self._session.scalars(
                    select(StoryIssueThreadORM).where(
                        StoryIssueThreadORM.sect_id == sect_id,
                        StoryIssueThreadORM.root_event_id.in_(roots),
                        StoryIssueThreadORM.status.in_(
                            [
                                StoryThreadStatus.OPEN.value,
                                StoryThreadStatus.ACTIVE.value,
                                StoryThreadStatus.ESCALATING.value,
                                StoryThreadStatus.DORMANT.value,
                            ]
                        ),
                    )
                )
            ).all()
        )
        threads_by_root = {thread.root_event_id: thread for thread in unresolved_threads}
        lifecycle_events = list(
            (
                await self._session.scalars(
                    select(EventORM).where(
                        EventORM.sect_id == sect_id,
                        EventORM.event_type.in_(
                            [
                                EventType.RECORD_REVIEW_REQUESTED,
                                EventType.RECORD_REVIEW_COMPLETED,
                                EventType.RECORD_REVIEW_BLOCKED,
                                EventType.RECORD_REVIEW_ABANDONED,
                            ]
                        ),
                    )
                )
            ).all()
        )
        roots_with_lifecycle = {
            uuid.UUID(str(payload["root_event_id"]))
            for event in lifecycle_events
            if isinstance(payload := (event.context or {}).get("record_review_lifecycle"), dict)
            and payload.get("root_event_id")
        }
        participant_rows = list(
            (
                await self._session.execute(
                    select(EventParticipantORM.event_id, EventParticipantORM.agent_id).where(
                        EventParticipantORM.event_id.in_(roots),
                        EventParticipantORM.agent_id.in_(agent_ids),
                    )
                )
            ).all()
        )
        participants_by_root: dict[uuid.UUID, set[uuid.UUID]] = {}
        for event_id, agent_id in participant_rows:
            participants_by_root.setdefault(event_id, set()).add(agent_id)

        result: dict[uuid.UUID, _PendingRecordReview] = {}
        for response_event in deferred:
            response_context = response_event.context or {}
            try:
                root_event_id = uuid.UUID(str(response_context["founding_situation_root_event_id"]))
            except (KeyError, TypeError, ValueError):
                continue
            root = roots.get(root_event_id)
            thread = threads_by_root.get(root_event_id)
            if (
                root is None
                or thread is None
                or root_event_id in roots_with_lifecycle
                or root.follow_up_policy != "claimant_requests_review_once"
                or root.follow_up_policy_version != 1
                or simulation_date <= thread.last_advanced_simulation_date
                or root.claimant_agent_id not in agent_ids
                or root.elder_agent_id not in agent_ids
                or participants_by_root.get(root_event_id)
                != {root.claimant_agent_id, root.elder_agent_id}
                or response_context.get("founding_situation_response", {}).get("situation_key")
                != root.situation_key
            ):
                continue
            result.setdefault(
                root.claimant_agent_id,
                _PendingRecordReview(
                    root_event_id=root_event_id,
                    deferred_response_event_id=response_event.id,
                    claimant_agent_id=root.claimant_agent_id,
                    elder_agent_id=root.elder_agent_id,
                    situation_key=root.situation_key,
                    policy_version=root.follow_up_policy_version,
                ),
            )
        return result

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
            }.get(role or "", GoalType.LEARN_SKILL)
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
        if isinstance(trait, dict):
            role = trait.get("role")
            if isinstance(role, str):
                return role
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
