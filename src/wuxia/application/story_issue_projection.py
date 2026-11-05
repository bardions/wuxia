from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Iterable

from sqlalchemy import case, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.founding_situation_contract import (
    RecordReviewLifecyclePayload,
    FoundingSituationResponse,
    FoundingSituationRoot,
)
from wuxia.application.story_issue_contract import StoryIssueDeclaration
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.domain.events.story_chain_rules import StoryChainStep, StoryChainStepKind
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.story_prioritization import (
    CanonicalThreadEvent,
    StoryThread,
    StoryThreadStatus,
    StoryThreadTransition,
    apply_thread_event,
    relationship_tension_thread_id,
)
from wuxia.infrastructure.database.orm.story_issues import (
    StoryIssueParticipantORM,
    StoryIssueThreadEventORM,
    StoryIssueThreadORM,
)
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM


class StoryIssueProjectionService:
    """Materialize Story Threads from committed canonical relationship events."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def open_relationship_tensions(
        self,
        *,
        sect_id: uuid.UUID,
        root_event_id: uuid.UUID,
        occurred_at: datetime,
        event_severity: float,
        steps: Iterable[StoryChainStep],
    ) -> None:
        seen_threads: set[uuid.UUID] = set()
        simulation_date = await self.simulation_date_for_event(sect_id, root_event_id)
        for step in steps:
            delta = abs(_int_value(step.payload.get("delta")))
            participant_ids = (step.initiator_agent_id, step.target_agent_id)
            existing_thread_id = await self._find_relationship_thread(
                sect_id=sect_id,
                participant_ids=participant_ids,
            )
            thread_id = existing_thread_id or relationship_tension_thread_id(
                sect_id=sect_id,
                participant_ids=participant_ids,
                opening_event_id=root_event_id,
            )
            if thread_id in seen_threads:
                continue
            seen_threads.add(thread_id)
            event = CanonicalThreadEvent(
                event_id=root_event_id,
                sect_id=sect_id,
                thread_id=thread_id,
                simulation_date=simulation_date,
                transition=(
                    StoryThreadTransition.ADVANCE
                    if existing_thread_id is not None
                    else StoryThreadTransition.OPEN
                ),
                participant_ids=participant_ids,
                unresolved_consequence_event_id=root_event_id,
            )
            await self._apply(
                event,
                occurred_at=occurred_at,
                event_severity=event_severity,
                relationship_impact=delta,
                human_stakes=1,
            )

    async def apply_chain_event(
        self,
        *,
        root_event_id: uuid.UUID,
        event_id: uuid.UUID,
        sect_id: uuid.UUID,
        occurred_at: datetime,
        transition: StoryThreadTransition,
        participant_ids: Iterable[uuid.UUID],
        event_severity: float,
        relationship_impact: int,
    ) -> None:
        thread_id = await self._session.scalar(
            select(StoryIssueThreadEventORM.thread_id)
            .join(
                StoryIssueThreadORM,
                StoryIssueThreadORM.id == StoryIssueThreadEventORM.thread_id,
            )
            .where(
                StoryIssueThreadEventORM.event_id == root_event_id,
                StoryIssueThreadORM.sect_id == sect_id,
                StoryIssueThreadORM.status.in_(
                    [
                        StoryThreadStatus.OPEN.value,
                        StoryThreadStatus.ACTIVE.value,
                        StoryThreadStatus.ESCALATING.value,
                    ]
                ),
            )
            .limit(1)
        )
        if thread_id is None:
            return
        simulation_date = await self.simulation_date_for_event(sect_id, event_id)
        await self._apply(
            CanonicalThreadEvent(
                event_id=event_id,
                sect_id=sect_id,
                thread_id=thread_id,
                simulation_date=simulation_date,
                transition=transition,
                participant_ids=tuple(participant_ids),
            ),
            occurred_at=occurred_at,
            event_severity=event_severity,
            relationship_impact=relationship_impact,
            human_stakes=1,
        )

    async def apply_founding_situation_response(
        self,
        *,
        root_event_id: uuid.UUID,
        event_id: uuid.UUID,
        sect_id: uuid.UUID,
        occurred_at: datetime,
        response: FoundingSituationResponse,
    ) -> uuid.UUID:
        root = await self._session.scalar(
            select(EventORM).where(
                EventORM.id == root_event_id,
                EventORM.sect_id == sect_id,
            )
        )
        if (
            root is None
            or root.event_type != EventType.RITUAL
            or (root.context or {}).get("system") != "founding_era"
        ):
            raise ValueError("Founding responses require the exact same-sect founding root.")
        declaration = FoundingSituationRoot.model_validate(
            (root.context or {}).get("founding_situation")
        )
        if response.root_event_id != root_event_id or response.situation_key != declaration.situation_key:
            raise ValueError("Founding response does not match the opening situation.")

        participant_ids = tuple(
            (
                await self._session.scalars(
                    select(EventParticipantORM.agent_id)
                    .join(AgentORM, AgentORM.id == EventParticipantORM.agent_id)
                    .where(
                        EventParticipantORM.event_id == root_event_id,
                        EventParticipantORM.agent_id.in_(
                            [declaration.claimant_agent_id, declaration.elder_agent_id]
                        ),
                        AgentORM.sect_id == sect_id,
                    )
                )
            ).all()
        )
        if set(participant_ids) != {declaration.claimant_agent_id, declaration.elder_agent_id}:
            raise ValueError("Founding situation people must be participants in the opening event.")

        thread_id = uuid.uuid5(
            sect_id,
            f"founding-situation-v1:{root_event_id}:{declaration.situation_key}",
        )
        await self._session.scalar(
            select(SectORM.id).where(SectORM.id == sect_id).with_for_update()
        )
        thread = await self._session.scalar(
            select(StoryIssueThreadORM)
            .where(
                StoryIssueThreadORM.id == thread_id,
                StoryIssueThreadORM.sect_id == sect_id,
            )
            .with_for_update()
        )
        if thread is not None and thread.root_event_id != root_event_id:
            raise ValueError("Founding situation thread is attached to a different root.")
        unresolved_statuses = {
            StoryThreadStatus.OPEN.value,
            StoryThreadStatus.ACTIVE.value,
            StoryThreadStatus.ESCALATING.value,
            StoryThreadStatus.DORMANT.value,
        }
        requires_open_thread = response.response_kind in {
            "complete_review",
            "dispute_preserved",
            "abandon_review",
        }
        if thread is None and requires_open_thread:
            raise ValueError("Only an unresolved founding review can be completed.")
        if thread is not None:
            if thread.status not in unresolved_statuses:
                raise ValueError("A terminal founding review cannot accept another response.")
            if response.response_kind not in {
                "complete_review",
                "dispute_preserved",
                "abandon_review",
            }:
                raise ValueError("An open founding review accepts only a review disposition.")

        simulation_date = await self.simulation_date_for_event(sect_id, event_id)
        if thread is None:
            await self._apply(
                CanonicalThreadEvent(
                    event_id=root_event_id,
                    sect_id=sect_id,
                    thread_id=thread_id,
                    simulation_date=simulation_date,
                    transition=StoryThreadTransition.OPEN,
                    participant_ids=(declaration.claimant_agent_id, declaration.elder_agent_id),
                    unresolved_question=declaration.unresolved_question,
                ),
                occurred_at=_aware_utc(root.occurred_at),
                event_severity=root.severity,
                relationship_impact=0,
                human_stakes=2,
            )

        transition = (
            StoryThreadTransition.RESOLVE
            if response.response_kind in {"record_both_accounts", "dispute_preserved"}
            or response.review_disposition == "dispute_preserved"
            else StoryThreadTransition.ADVANCE
        )
        await self._apply(
            CanonicalThreadEvent(
                event_id=event_id,
                sect_id=sect_id,
                thread_id=thread_id,
                simulation_date=simulation_date,
                transition=transition,
                participant_ids=(declaration.claimant_agent_id, declaration.elder_agent_id),
            ),
            occurred_at=occurred_at,
            event_severity=0.25,
            relationship_impact=0,
            human_stakes=2,
        )
        return thread_id

    async def apply_founding_record_review_request(
        self,
        *,
        root_event_id: uuid.UUID,
        deferred_response_event_id: uuid.UUID,
        request_event_id: uuid.UUID,
        sect_id: uuid.UUID,
        simulation_date: date,
        occurred_at: datetime,
    ) -> None:
        await self._session.scalar(
            select(SectORM.id).where(SectORM.id == sect_id).with_for_update()
        )
        root = await self._session.scalar(
            select(EventORM).where(EventORM.id == root_event_id, EventORM.sect_id == sect_id)
        )
        response = await self._session.scalar(
            select(EventORM).where(
                EventORM.id == deferred_response_event_id,
                EventORM.sect_id == sect_id,
            )
        )
        request = await self._session.scalar(
            select(EventORM).where(
                EventORM.id == request_event_id,
                EventORM.sect_id == sect_id,
                EventORM.event_type == EventType.RECORD_REVIEW_REQUESTED,
            )
        )
        if root is None or response is None or request is None:
            raise ValueError("Founding review sources must belong to the same sect.")
        if root.event_type != EventType.RITUAL or (root.context or {}).get("system") != "founding_era":
            raise ValueError("Record review request requires the canonical founding root.")
        declaration = FoundingSituationRoot.model_validate(
            (root.context or {}).get("founding_situation")
        )
        if (
            declaration.follow_up_policy != "claimant_requests_review_once"
            or declaration.follow_up_policy_version != 1
        ):
            raise ValueError("Founding root does not opt into this review policy.")
        response_context = response.context or {}
        if (
            response_context.get("founding_situation_root_event_id") != str(root_event_id)
            or (response_context.get("founding_situation_response") or {}).get("response_kind")
            != "defer_for_review"
        ):
            raise ValueError("Record review request requires the exact deferred response.")
        lifecycle = RecordReviewLifecyclePayload.model_validate(
            (request.context or {}).get("record_review_lifecycle")
        )
        if (
            lifecycle.event_type != EventType.RECORD_REVIEW_REQUESTED
            or lifecycle.root_event_id != root_event_id
            or lifecycle.deferred_response_event_id != deferred_response_event_id
            or lifecycle.request_event_id is not None
            or lifecycle.simulation_date != simulation_date
            or request.simulation_date != simulation_date
            or deferred_response.simulation_date is None
            or deferred_response.simulation_date > simulation_date
            or lifecycle.claimant_agent_id != declaration.claimant_agent_id
            or lifecycle.elder_agent_id != declaration.elder_agent_id
        ):
            raise ValueError("Record review event payload does not match its canonical sources.")

        participant_roles = dict(
            (
                await self._session.execute(
                    select(EventParticipantORM.agent_id, EventParticipantORM.role).where(
                        EventParticipantORM.event_id == request_event_id
                    )
                )
            ).all()
        )
        if participant_roles != {
            declaration.claimant_agent_id: EventParticipantRole.INITIATOR,
            declaration.elder_agent_id: EventParticipantRole.TARGET,
        }:
            raise ValueError("Record review participants must match the declared claimant and elder.")
        owned_people = set(
            (
                await self._session.scalars(
                    select(AgentORM.id).where(
                        AgentORM.sect_id == sect_id,
                        AgentORM.id.in_(
                            [declaration.claimant_agent_id, declaration.elder_agent_id]
                        ),
                    )
                )
            ).all()
        )
        if owned_people != {declaration.claimant_agent_id, declaration.elder_agent_id}:
            raise ValueError("Record review participants must remain owned by the same sect.")

        thread_id = uuid.uuid5(
            sect_id,
            f"founding-situation-v1:{root_event_id}:{declaration.situation_key}",
        )
        thread = await self._session.scalar(
            select(StoryIssueThreadORM)
            .where(StoryIssueThreadORM.id == thread_id, StoryIssueThreadORM.sect_id == sect_id)
            .with_for_update()
        )
        if thread is None or thread.root_event_id != root_event_id:
            raise ValueError("Record review request requires the matching Story Issue thread.")
        prior_projection = await self._session.get(
            StoryIssueThreadEventORM,
            {"thread_id": thread_id, "event_id": request_event_id},
        )
        if prior_projection is not None:
            return
        if thread.status not in {
            StoryThreadStatus.OPEN.value,
            StoryThreadStatus.ACTIVE.value,
            StoryThreadStatus.ESCALATING.value,
            StoryThreadStatus.DORMANT.value,
        }:
            raise ValueError("A terminal Story Issue cannot accept a review request.")
        if thread.last_advanced_simulation_date >= simulation_date:
            raise ValueError("Record review request must occur on a later simulation date.")

        prior_request = await self._session.scalar(
            select(EventORM.id).where(
                EventORM.sect_id == sect_id,
                EventORM.event_type == EventType.RECORD_REVIEW_REQUESTED,
                EventORM.context["record_review_lifecycle"]["root_event_id"].as_string()
                == str(root_event_id),
                EventORM.id != request_event_id,
            )
        )
        if prior_request is not None:
            raise ValueError("Only one canonical review request is allowed per founding root.")

        prior_terminal = await self._session.scalar(
            select(EventORM.id).where(
                EventORM.sect_id == sect_id,
                EventORM.event_type.in_(
                    [
                        EventType.RECORD_REVIEW_COMPLETED,
                        EventType.RECORD_REVIEW_BLOCKED,
                        EventType.RECORD_REVIEW_ABANDONED,
                    ]
                ),
                EventORM.context["record_review_lifecycle"]["root_event_id"].as_string()
                == str(root_event_id),
            )
        )
        if prior_terminal is not None:
            raise ValueError("A terminal review lifecycle cannot accept a new request.")

        await self._apply(
            CanonicalThreadEvent(
                event_id=request_event_id,
                sect_id=sect_id,
                thread_id=thread_id,
                simulation_date=simulation_date,
                transition=StoryThreadTransition.ADVANCE,
                participant_ids=(
                    declaration.claimant_agent_id,
                    declaration.elder_agent_id,
                ),
            ),
            occurred_at=occurred_at,
            event_severity=request.severity,
            relationship_impact=0,
            human_stakes=2,
        )

    async def apply_explicit_transition(
        self,
        *,
        thread_id: uuid.UUID,
        event_id: uuid.UUID,
        sect_id: uuid.UUID,
        transition: StoryThreadTransition,
        unresolved_question: str | None = None,
        unresolved_consequence_event_id: uuid.UUID | None = None,
        supersedes_thread_id: uuid.UUID | None = None,
    ) -> None:
        source_event = await self._session.scalar(
            select(EventORM).where(
                EventORM.id == event_id,
                EventORM.sect_id == sect_id,
            )
        )
        if source_event is None:
            raise ValueError("Story Thread transitions require a same-sect canonical event.")
        declaration = StoryIssueDeclaration.model_validate(
            (source_event.context or {}).get("story_issue")
        )
        if (
            declaration.thread_id != thread_id
            or declaration.transition != transition
            or declaration.unresolved_question != unresolved_question
            or declaration.unresolved_consequence_event_id != unresolved_consequence_event_id
            or declaration.supersedes_thread_id != supersedes_thread_id
        ):
            raise ValueError("Requested transition does not match the canonical declaration.")
        if unresolved_consequence_event_id is not None and unresolved_consequence_event_id != event_id:
            raise ValueError("An opening consequence must reference its canonical source event.")
        await self._session.scalar(
            select(SectORM.id).where(SectORM.id == sect_id).with_for_update()
        )
        if declaration.target_root_event_id is not None:
            target = await self._session.scalar(
                select(StoryIssueThreadORM).where(
                    StoryIssueThreadORM.id == thread_id,
                    StoryIssueThreadORM.sect_id == sect_id,
                ).with_for_update()
            )
            if target is None or target.root_event_id != declaration.target_root_event_id:
                raise ValueError("Closure must cite the target thread's original canonical root.")
        if declaration.source_family == "expedition_discovery":
            context = source_event.context or {}
            artifacts = context.get("artifacts_acquired")
            if (
                source_event.event_type != EventType.EXPEDITION
                or context.get("source") != "expedition_resolution"
                or context.get("success") is not True
                or not isinstance(artifacts, list)
                or not artifacts
            ):
                raise ValueError("Discovery issues require successful canonical artifact recovery.")
            try:
                for artifact in artifacts:
                    uuid.UUID(artifact["artifact_id"])
                leader_id = uuid.UUID(context["leader_agent_id"])
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                raise ValueError("Artifact recovery requires explicit artifact and leader IDs.") from error
            initiator = await self._session.scalar(
                select(EventParticipantORM.agent_id)
                .join(AgentORM, AgentORM.id == EventParticipantORM.agent_id)
                .where(
                    EventParticipantORM.event_id == event_id,
                    EventParticipantORM.agent_id == leader_id,
                    EventParticipantORM.role == EventParticipantRole.INITIATOR,
                    AgentORM.sect_id == sect_id,
                )
            )
            if initiator is None:
                raise ValueError("Artifact recovery requires a persisted same-sect initiator.")
        replay = await self._session.get(
            StoryIssueThreadEventORM, {"thread_id": thread_id, "event_id": event_id}
        )
        if replay is not None:
            if replay.transition != transition.value or replay.simulation_date != declaration.simulation_date:
                raise ValueError("Conflicting canonical Story Thread replay.")
            return
        if transition == StoryThreadTransition.SUPERSEDE:
            replacement_exists = await self._session.scalar(
                select(StoryIssueThreadORM.id).where(
                    StoryIssueThreadORM.id == supersedes_thread_id,
                    StoryIssueThreadORM.sect_id == sect_id,
                    StoryIssueThreadORM.status.in_(["open", "active", "escalating"]),
                )
            )
            if replacement_exists is None:
                raise ValueError("A superseding thread must be active in the same sect.")
        simulation_date = declaration.simulation_date
        participant_ids = tuple(
            (
                await self._session.scalars(
                    select(EventParticipantORM.agent_id)
                    .join(AgentORM, AgentORM.id == EventParticipantORM.agent_id)
                    .where(
                        EventParticipantORM.event_id == event_id,
                        AgentORM.sect_id == sect_id,
                    )
                    .order_by(EventParticipantORM.agent_id)
                    .limit(500)
                )
            ).all()
        )
        await self._apply(
            CanonicalThreadEvent(
                event_id=event_id,
                sect_id=sect_id,
                thread_id=thread_id,
                simulation_date=simulation_date,
                transition=transition,
                participant_ids=participant_ids,
                unresolved_question=unresolved_question,
                unresolved_consequence_event_id=unresolved_consequence_event_id,
                supersedes_thread_id=supersedes_thread_id,
            ),
            occurred_at=_aware_utc(source_event.occurred_at),
            event_severity=source_event.severity,
            relationship_impact=0,
            human_stakes=1,
        )

    async def simulation_date_for_event(self, sect_id: uuid.UUID, event_id: uuid.UUID) -> date:
        simulation_date = await self._session.scalar(
            select(EventORM.simulation_date).where(
                EventORM.id == event_id,
                EventORM.sect_id == sect_id,
            )
        )
        if simulation_date is None:
            raise ValueError("Story Issue transitions require canonical event simulation_date.")
        return simulation_date

    async def latest_committed_simulation_date(self, sect_id: uuid.UUID) -> date:
        simulation_date = await self._session.scalar(
            select(func.max(DailySimulationRunORM.simulation_date)).where(
                DailySimulationRunORM.sect_id == sect_id,
                DailySimulationRunORM.committed_at.is_not(None),
            )
        )
        if simulation_date is None:
            raise ValueError("Operation requires a committed sect simulation date.")
        return simulation_date

    async def mark_dormant(
        self,
        *,
        sect_id: uuid.UUID,
        as_of_simulation_date: date,
        dormant_after_simulation_days: int = 3,
    ) -> None:
        if dormant_after_simulation_days < 1:
            raise ValueError("Dormancy must use at least one completed simulation date.")
        completed_run_count = (
            select(func.count(DailySimulationRunORM.id))
            .where(
                DailySimulationRunORM.sect_id == StoryIssueThreadORM.sect_id,
                DailySimulationRunORM.committed_at.is_not(None),
                DailySimulationRunORM.simulation_date
                > StoryIssueThreadORM.last_advanced_simulation_date,
                DailySimulationRunORM.simulation_date <= as_of_simulation_date,
            )
            .correlate(StoryIssueThreadORM)
            .scalar_subquery()
        )
        await self._session.execute(
            update(StoryIssueThreadORM)
            .where(
                StoryIssueThreadORM.sect_id == sect_id,
                StoryIssueThreadORM.status.in_(
                    [
                        StoryThreadStatus.OPEN.value,
                        StoryThreadStatus.ACTIVE.value,
                        StoryThreadStatus.ESCALATING.value,
                    ]
                ),
                completed_run_count >= dormant_after_simulation_days,
            )
            .values(status=StoryThreadStatus.DORMANT.value, updated_at=datetime.now(tz=UTC))
        )

    async def _apply(
        self,
        event: CanonicalThreadEvent,
        *,
        occurred_at: datetime,
        event_severity: float,
        relationship_impact: int,
        human_stakes: int,
    ) -> None:
        existing_event = await self._session.get(
            StoryIssueThreadEventORM,
            {"thread_id": event.thread_id, "event_id": event.event_id},
        )
        if existing_event is not None:
            return

        row = await self._session.scalar(
            select(StoryIssueThreadORM)
            .where(
                StoryIssueThreadORM.id == event.thread_id,
                StoryIssueThreadORM.sect_id == event.sect_id,
            )
            .with_for_update()
        )
        domain_thread = await self._to_domain(row) if row is not None else None
        updated = apply_thread_event(domain_thread, event)
        timestamp = _aware_utc(occurred_at)

        if row is None:
            row = StoryIssueThreadORM(
                id=updated.thread_id,
                sect_id=updated.sect_id,
                status=updated.status.value,
                root_event_id=updated.root_event_id,
                latest_event_id=event.event_id,
                unresolved_question=updated.unresolved_question,
                unresolved_consequence_event_id=updated.unresolved_consequence_event_id,
                opened_simulation_date=updated.opened_simulation_date,
                last_advanced_simulation_date=updated.last_advanced_simulation_date,
                superseded_by_thread_id=updated.superseded_by_thread_id,
                human_stakes=human_stakes,
                consequence_visibility=round(max(0.0, event_severity) * 100),
                relationship_impact=relationship_impact,
                continuity=0,
                novelty=1,
                updated_at=datetime.now(tz=UTC),
            )
            self._session.add(row)
        else:
            row.status = updated.status.value
            row.latest_event_id = event.event_id
            row.unresolved_question = updated.unresolved_question
            row.unresolved_consequence_event_id = updated.unresolved_consequence_event_id
            row.last_advanced_simulation_date = updated.last_advanced_simulation_date
            row.superseded_by_thread_id = updated.superseded_by_thread_id
            row.human_stakes = max(row.human_stakes, human_stakes)
            row.consequence_visibility = max(
                row.consequence_visibility,
                round(max(0.0, event_severity) * 100),
            )
            row.relationship_impact = max(row.relationship_impact, relationship_impact)
            row.continuity += 1
            row.novelty = 0
            row.updated_at = datetime.now(tz=UTC)

        await self._session.flush()

        self._session.add(
            StoryIssueThreadEventORM(
                thread_id=event.thread_id,
                event_id=event.event_id,
                transition=event.transition.value,
                simulation_date=event.simulation_date,
                occurred_at=timestamp,
            )
        )
        await self._session.flush()

        for agent_id in updated.participant_ids:
            participant = await self._session.get(
                StoryIssueParticipantORM,
                {"thread_id": event.thread_id, "agent_id": agent_id},
            )
            if participant is None:
                self._session.add(
                    StoryIssueParticipantORM(
                        thread_id=event.thread_id,
                        agent_id=agent_id,
                        last_event_id=event.event_id,
                        last_occurred_at=timestamp,
                        priority=round(max(0.0, event_severity) * 100),
                    )
                )
            elif timestamp >= _aware_utc(participant.last_occurred_at):
                participant.last_event_id = event.event_id
                participant.last_occurred_at = timestamp
                participant.priority = max(
                    participant.priority,
                    round(max(0.0, event_severity) * 100),
                )

    async def _find_relationship_thread(
        self,
        *,
        sect_id: uuid.UUID,
        participant_ids: tuple[uuid.UUID, uuid.UUID],
    ) -> uuid.UUID | None:
        await self._session.scalar(
            select(SectORM.id)
            .where(SectORM.id == sect_id)
            .with_for_update()
        )
        return await self._session.scalar(
            select(StoryIssueThreadORM.id)
            .join(
                StoryIssueParticipantORM,
                StoryIssueParticipantORM.thread_id == StoryIssueThreadORM.id,
            )
            .where(
                StoryIssueThreadORM.sect_id == sect_id,
                StoryIssueThreadORM.status.in_(
                    [
                        StoryThreadStatus.OPEN.value,
                        StoryThreadStatus.ACTIVE.value,
                        StoryThreadStatus.ESCALATING.value,
                        StoryThreadStatus.DORMANT.value,
                    ]
                ),
                StoryIssueParticipantORM.agent_id.in_(participant_ids),
            )
            .group_by(StoryIssueThreadORM.id)
            .having(func.count(func.distinct(StoryIssueParticipantORM.agent_id)) == 2)
            .order_by(
                case(
                    (StoryIssueThreadORM.status == StoryThreadStatus.ACTIVE.value, 0),
                    (StoryIssueThreadORM.status == StoryThreadStatus.ESCALATING.value, 1),
                    (StoryIssueThreadORM.status == StoryThreadStatus.OPEN.value, 2),
                    else_=3,
                ),
                StoryIssueThreadORM.last_advanced_simulation_date.desc(),
                StoryIssueThreadORM.root_event_id,
            )
            .limit(1)
        )

    async def _to_domain(self, row: StoryIssueThreadORM) -> StoryThread:
        participant_ids = tuple(
            (
                await self._session.scalars(
                    select(StoryIssueParticipantORM.agent_id)
                    .where(StoryIssueParticipantORM.thread_id == row.id)
                    .order_by(StoryIssueParticipantORM.agent_id)
                    .limit(500)
                )
            ).all()
        )
        source_event_ids = tuple(dict.fromkeys((row.root_event_id, row.latest_event_id)))
        return StoryThread(
            thread_id=row.id,
            sect_id=row.sect_id,
            status=StoryThreadStatus(row.status),
            root_event_id=row.root_event_id,
            source_event_ids=source_event_ids,
            participant_ids=participant_ids,
            unresolved_question=row.unresolved_question,
            unresolved_consequence_event_id=row.unresolved_consequence_event_id,
            opened_simulation_date=row.opened_simulation_date,
            last_advanced_simulation_date=row.last_advanced_simulation_date,
            superseded_by_thread_id=row.superseded_by_thread_id,
        )


def _aware_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _int_value(value: object) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0