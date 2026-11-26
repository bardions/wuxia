from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, date, datetime, timedelta

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.founding_review_evidence import EvidenceValidator
from wuxia.application.founding_situation_contract import (
    EvidenceCandidateV1,
    FoundingSituationResponse,
    FoundingSituationRoot,
    RecordReviewLifecyclePayload,
    ReviewBlockerCode,
)
from wuxia.application.story_issue_projection import StoryIssueProjectionService
from wuxia.core.exceptions import (
    DomainError,
    RequestIdempotencyConflictError,
    SectNotFoundError,
)
from wuxia.domain.event_sourcing.events import (
    EventMetadata,
    RecordReviewAbandonedEvent,
    RecordReviewBlockedEvent,
    RecordReviewCompletedEvent,
)
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


def founding_response_facts(
    response: FoundingSituationResponse,
    *,
    claimant_name: str,
) -> dict[str, str]:
    if response.response_kind == "record_both_accounts":
        return {
            "record_status": "disputed_accounts_preserved",
            "consequence": ("Both accounts are preserved as disputed; neither claim is confirmed."),
            "what_changed": (
                "The shared record now keeps the current entry and the disciple's "
                "correction side by side."
            ),
            "why_it_matters": "The record distinguishes an attributed claim from a verified "
            "detail.",
            "what_happens_next": "The circle carries the disputed record forward without a "
            "truth finding.",
        }
    if response.response_kind == "defer_for_review":
        return {
            "record_status": "correction_pending_review",
            "consequence": (
                "The entry remains unchanged and the correction stays pending review; it "
                "is not rejected."
            ),
            "what_changed": (
                f"{claimant_name}'s correction is left open "
                f"for review without being entered as fact."
            ),
            "why_it_matters": (
                "The account remains incomplete while its disputed detail stays visible as "
                "unresolved."
            ),
            "what_happens_next": (
                "The player can close the review by preserving the disagreement without "
                "choosing a winner."
            ),
        }
    if response.response_kind == "complete_review":
        return {
            "record_status": "review_completed",
            "consequence": (
                "The review process is complete; the recorded disagreement remains unresolved."
            ),
            "what_changed": "The review process ended without changing either account into "
            "verified fact.",
            "why_it_matters": "Process completion is distinct from resolving the factual "
            "disagreement.",
            "what_happens_next": "The record remains contested unless a separate disposition is "
            "recorded.",
        }
    if response.response_kind == "abandon_review":
        return {
            "record_status": "review_abandoned",
            "consequence": "The review was explicitly abandoned; neither account is confirmed.",
            "what_changed": "The review process ended without resolving the factual disagreement.",
            "why_it_matters": "Abandoning review does not establish which account is correct.",
            "what_happens_next": "The record remains open as an unresolved question.",
        }
    return {
        "record_status": "disputed_accounts_preserved",
        "consequence": ("Both accounts are preserved as disputed; neither claim is confirmed."),
        "what_changed": (
            "The circle closes the Story Issue while keeping the factual disagreement unresolved."
        ),
        "why_it_matters": "Preserving the dispute does not mean a review operation completed.",
        "what_happens_next": (
            "The founding record retains both accounts without declaring which sequence occurred."
        ),
    }


class FoundingSituationService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._projection = StoryIssueProjectionService(session)

    async def record_response(
        self,
        *,
        actor_id: uuid.UUID,
        sect_id: uuid.UUID,
        response: FoundingSituationResponse,
        idempotency_key: str,
        evidence_candidate: EvidenceCandidateV1 | None = None,
    ) -> dict[str, object]:
        if not idempotency_key.strip() or len(idempotency_key) > 160:
            raise DomainError("Idempotency-Key must contain 1-160 characters.")
        request = {
            "actor_id": str(actor_id),
            "sect_id": str(sect_id),
            **response.model_dump(mode="json", exclude_none=True),
        }
        request_hash = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
        event_id = uuid.uuid5(sect_id, f"founding-situation-response-v1:{idempotency_key}")
        occurred_at = datetime.now(tz=UTC)

        async with self._session.begin_nested():
            sect = await self._session.scalar(
                select(SectORM).where(SectORM.id == sect_id).with_for_update()
            )
            if sect is None:
                raise SectNotFoundError(f"Sect {sect_id} does not exist.")
            if sect.player_id != actor_id:
                raise DomainError("Founding response must be recorded for the player-owned sect.")

            existing = await self._session.get(EventORM, event_id)
            if existing is not None:
                if (
                    existing.sect_id != sect_id
                    or (existing.context or {}).get("request_hash") != request_hash
                ):
                    raise RequestIdempotencyConflictError(
                        "Idempotency key was reused with a different founding response."
                    )
                return dict((existing.context or {}).get("response_payload") or {})

            root = await self._session.scalar(
                select(EventORM).where(
                    EventORM.id == response.root_event_id,
                    EventORM.sect_id == sect_id,
                )
            )
            if root is None:
                raise DomainError("Founding response root is unavailable in this sect.")
            simulation_date = await self._current_simulation_date(
                sect_id=sect_id,
                root_event=root,
            )
            if response.response_kind in {"complete_review", "abandon_review"}:
                terminal_event = await self._find_terminal_review_event(
                    sect_id=sect_id,
                    root_event_id=root.id,
                )
                if terminal_event is not None:
                    raise DomainError("A terminal review lifecycle already exists for this root.")
            if (
                root.event_type != EventType.RITUAL
                or (root.context or {}).get("system") != "founding_era"
            ):
                raise DomainError("Founding response requires an eligible founding scene.")
            try:
                situation = FoundingSituationRoot.model_validate(
                    (root.context or {}).get("founding_situation")
                )
            except ValidationError as error:
                raise DomainError(
                    "Founding response root does not declare a valid situation."
                ) from error
            if response.situation_key != situation.situation_key:
                raise DomainError("Founding response does not match the opening situation.")
            if evidence_candidate is not None and response.response_kind != "complete_review":
                raise DomainError("Evidence candidates are accepted only during review completion.")

            people = (
                await self._session.scalars(
                    select(AgentORM).where(
                        AgentORM.sect_id == sect_id,
                        AgentORM.id.in_([situation.claimant_agent_id, situation.elder_agent_id]),
                    )
                )
            ).all()
            people_by_id = {person.id: person for person in people}
            if set(people_by_id) != {situation.claimant_agent_id, situation.elder_agent_id}:
                raise DomainError("Founding situation people must remain owned by the same sect.")
            root_participants = set(
                (
                    await self._session.scalars(
                        select(EventParticipantORM.agent_id).where(
                            EventParticipantORM.event_id == root.id,
                            EventParticipantORM.agent_id.in_(
                                [situation.claimant_agent_id, situation.elder_agent_id]
                            ),
                        )
                    )
                ).all()
            )
            if root_participants != {
                situation.claimant_agent_id,
                situation.elder_agent_id,
            }:
                raise DomainError(
                    "Founding situation people must be participants in the opening event."
                )

            facts = founding_response_facts(
                response,
                claimant_name=people_by_id[situation.claimant_agent_id].name,
            )
            chapter = 2 if response.response_kind == "complete_review" else 1
            response_payload: dict[str, object] = {
                "sect_id": sect_id,
                "player_id": actor_id,
                "action": "founding_response",
                "cost": 0.0,
                "momentum_before": round(float(sect.momentum_current), 4),
                "momentum_after": round(float(sect.momentum_current), 4),
                "qi_current": round(float(sect.qi_current), 4),
                "momentum_current": round(float(sect.momentum_current), 4),
                "occurred_at": occurred_at,
                "event_id": event_id,
                "target_agent_id": situation.claimant_agent_id,
                "acting_agent_id": None,
                "response_kind": response.response_kind,
                "status": "resolved",
                "timing_era": "immediate",
                "expected_return_at": occurred_at,
                "completed_at": occurred_at,
                "consequence": facts["consequence"],
                "what_changed": facts["what_changed"],
                "who_changed": people_by_id[situation.claimant_agent_id].name,
                "why_it_matters": facts["why_it_matters"],
                "what_happens_next": facts["what_happens_next"],
                "relationship_event_id": None,
                "relationship_consequence": None,
            }
            persisted_response = response_payload.copy()
            for key in ("sect_id", "player_id", "event_id", "target_agent_id"):
                persisted_response[key] = str(persisted_response[key])
            for key in ("occurred_at", "expected_return_at", "completed_at"):
                persisted_response[key] = occurred_at.isoformat()

            lifecycle_event_type = {
                "complete_review": EventType.RECORD_REVIEW_COMPLETED,
                "abandon_review": EventType.RECORD_REVIEW_ABANDONED,
            }.get(response.response_kind)
            event_context: dict[str, object] = {
                "system": "founding_era",
                "chapter": chapter,
                "action": "founding_response",
                "resolution_mode": "immediate",
                "source_event_id": str(root.id),
                "founding_situation_root_event_id": str(root.id),
                "founding_situation_response": response.model_dump(mode="json", exclude_none=True),
                "record_status": facts["record_status"],
                "simulation_date": simulation_date.isoformat(),
                "issue_disposition": response.review_disposition,
                "consequence": facts["consequence"],
                "what_changed": facts["what_changed"],
                "who_changed": people_by_id[situation.claimant_agent_id].name,
                "why_it_matters": facts["why_it_matters"],
                "what_happens_next": facts["what_happens_next"],
                "request_hash": request_hash,
                "response_payload": persisted_response,
            }
            if lifecycle_event_type is not None:
                prior_request = await self._find_review_request(
                    sect_id=sect_id,
                    root_event_id=root.id,
                )
                deferred_response_event_id = await self._deferred_response_id(
                    sect_id=sect_id,
                    root_event_id=root.id,
                )
                validated_evidence = None
                if evidence_candidate is not None:
                    validated_evidence = await EvidenceValidator(self._session).validate_candidate(
                        evidence_candidate,
                        sect_id=sect_id,
                        root_event_id=root.id,
                        deferred_response_event_id=deferred_response_event_id,
                        request_event_id=prior_request.id if prior_request else None,
                        completion_event_id=event_id,
                        simulation_date=simulation_date,
                    )
                lifecycle_payload = RecordReviewLifecyclePayload(
                    event_type=lifecycle_event_type,
                    root_event_id=root.id,
                    deferred_response_event_id=deferred_response_event_id,
                    request_event_id=prior_request.id if prior_request else None,
                    situation_key=situation.situation_key,
                    policy_version=situation.follow_up_policy_version or 1,
                    simulation_date=simulation_date,
                    claimant_agent_id=situation.claimant_agent_id,
                    elder_agent_id=situation.elder_agent_id,
                    validated_evidence=validated_evidence,
                )
                lifecycle_payload_data = lifecycle_payload.model_dump(mode="json")
                event_context["record_review_lifecycle"] = lifecycle_payload_data
            event = EventORM(
                id=event_id,
                sect_id=sect_id,
                event_type=lifecycle_event_type or EventType.CONFLICT,
                severity=0.25,
                context=event_context,
                occurred_at=occurred_at.astimezone(UTC).replace(tzinfo=None),
                simulation_date=simulation_date,
            )
            self._session.add(event)
            await self._session.flush()
            if lifecycle_event_type is not None:
                await self._append_lifecycle_world_event(
                    event_id=event_id,
                    actor_id=actor_id,
                    sect_id=sect_id,
                    occurred_at=occurred_at,
                    simulation_date=simulation_date,
                    event_type=lifecycle_event_type,
                    payload=lifecycle_payload_data,
                    causation_id=(
                        prior_request.id
                        if prior_request is not None
                        else deferred_response_event_id
                    ),
                )
                if validated_evidence is not None and not await EvidenceValidator(
                    self._session
                ).verify_certificate(validated_evidence):
                    raise DomainError(
                        "Validated evidence no longer matches canonical completion sources."
                    )
            self._session.add_all(
                [
                    EventParticipantORM(
                        event_id=event_id,
                        agent_id=situation.claimant_agent_id,
                        role=EventParticipantRole.INITIATOR,
                    ),
                    EventParticipantORM(
                        event_id=event_id,
                        agent_id=situation.elder_agent_id,
                        role=EventParticipantRole.WITNESS,
                    ),
                ]
            )
            await self._session.flush()
            await self._projection.apply_founding_situation_response(
                root_event_id=root.id,
                event_id=event_id,
                sect_id=sect_id,
                occurred_at=occurred_at,
                simulation_date=simulation_date,
                response=response,
            )
            await self._append_next_scene(
                sect_id=sect_id,
                root_event_id=root.id,
                response_event_id=event_id,
                situation=situation,
                people_by_id=people_by_id,
                response=response,
                occurred_at=occurred_at,
                simulation_date=simulation_date,
            )

        return response_payload

    async def _current_simulation_date(
        self,
        *,
        sect_id: uuid.UUID,
        root_event: EventORM,
    ) -> date:
        latest_date = await self._session.scalar(
            select(DailySimulationRunORM.simulation_date)
            .where(
                DailySimulationRunORM.sect_id == sect_id,
                DailySimulationRunORM.committed_at.is_not(None),
            )
            .order_by(DailySimulationRunORM.simulation_date.desc())
            .limit(1)
        )
        simulation_date = latest_date or root_event.simulation_date
        if simulation_date is None:
            raise DomainError("Founding response requires canonical simulation-date provenance.")
        return simulation_date

    async def record_review_blocked(
        self,
        *,
        sect_id: uuid.UUID,
        request_event_id: uuid.UUID,
        blocker_code: ReviewBlockerCode,
        simulation_date: date,
        occurred_at: datetime,
    ) -> uuid.UUID:
        async with self._session.begin_nested():
            await self._session.scalar(
                select(SectORM.id).where(SectORM.id == sect_id).with_for_update()
            )
            request = await self._session.scalar(
                select(EventORM).where(
                    EventORM.id == request_event_id,
                    EventORM.sect_id == sect_id,
                    EventORM.event_type == EventType.RECORD_REVIEW_REQUESTED,
                )
            )
            if request is None:
                raise DomainError("Blocked review requires a same-sect canonical request event.")
            request_payload = RecordReviewLifecyclePayload.model_validate(
                (request.context or {}).get("record_review_lifecycle")
            )
            latest_simulation_date = await self._session.scalar(
                select(DailySimulationRunORM.simulation_date)
                .where(
                    DailySimulationRunORM.sect_id == sect_id,
                    DailySimulationRunORM.committed_at.is_not(None),
                )
                .order_by(DailySimulationRunORM.simulation_date.desc())
                .limit(1)
            )
            if latest_simulation_date != simulation_date:
                raise DomainError(
                    "Blocked review date must match the latest committed simulation run."
                )
            event_id = uuid.uuid5(request_event_id, "record-review-blocked-v1")
            existing = await self._session.get(EventORM, event_id)
            blocked_payload = RecordReviewLifecyclePayload(
                event_type=EventType.RECORD_REVIEW_BLOCKED,
                root_event_id=request_payload.root_event_id,
                deferred_response_event_id=request_payload.deferred_response_event_id,
                request_event_id=request_event_id,
                situation_key=request_payload.situation_key,
                policy_version=request_payload.policy_version,
                simulation_date=simulation_date,
                claimant_agent_id=request_payload.claimant_agent_id,
                elder_agent_id=request_payload.elder_agent_id,
                blocker_code=blocker_code,
            )
            serialized_payload = blocked_payload.model_dump(mode="json")
            if existing is not None:
                if (existing.context or {}).get("record_review_lifecycle") != serialized_payload:
                    raise RequestIdempotencyConflictError(
                        "Blocked review event identity was reused with different content."
                    )
                return event_id
            terminal_event = await self._find_terminal_review_event(
                sect_id=sect_id,
                root_event_id=request_payload.root_event_id,
            )
            if terminal_event is not None:
                raise DomainError("A terminal review lifecycle already exists for this root.")

            context = {
                "system": "founding_record_review_v1",
                "outcome": EventType.RECORD_REVIEW_BLOCKED.value,
                "source_event_id": str(request_event_id),
                "record_review_lifecycle": serialized_payload,
            }
            event = EventORM(
                id=event_id,
                sect_id=sect_id,
                event_type=EventType.RECORD_REVIEW_BLOCKED,
                severity=request.severity,
                context=context,
                occurred_at=occurred_at.astimezone(UTC).replace(tzinfo=None),
                simulation_date=simulation_date,
            )
            self._session.add(event)
            await self._session.flush()
            participants = (
                await self._session.scalars(
                    select(EventParticipantORM).where(
                        EventParticipantORM.event_id == request_event_id
                    )
                )
            ).all()
            if len(participants) != 2:
                raise DomainError("Blocked review request has invalid participant provenance.")
            self._session.add_all(
                [
                    EventParticipantORM(
                        event_id=event_id,
                        agent_id=participant.agent_id,
                        role=participant.role,
                    )
                    for participant in participants
                ]
            )
            await self._session.flush()
            await self._append_lifecycle_world_event(
                event_id=event_id,
                actor_id=request_payload.claimant_agent_id,
                sect_id=sect_id,
                occurred_at=occurred_at,
                simulation_date=simulation_date,
                event_type=EventType.RECORD_REVIEW_BLOCKED,
                payload=serialized_payload,
                causation_id=request_event_id,
            )
        return event_id

    async def _find_review_request(
        self,
        *,
        sect_id: uuid.UUID,
        root_event_id: uuid.UUID,
    ) -> EventORM | None:
        rows = (
            await self._session.scalars(
                select(EventORM).where(
                    EventORM.sect_id == sect_id,
                    EventORM.event_type == EventType.RECORD_REVIEW_REQUESTED,
                )
            )
        ).all()
        return next(
            (
                row
                for row in rows
                if (row.context or {}).get("record_review_lifecycle", {}).get("root_event_id")
                == str(root_event_id)
            ),
            None,
        )

    async def _find_terminal_review_event(
        self,
        *,
        sect_id: uuid.UUID,
        root_event_id: uuid.UUID,
    ) -> EventORM | None:
        return (
            await self._session.scalars(
                select(EventORM).where(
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
        ).first()

    async def _deferred_response_id(
        self,
        *,
        sect_id: uuid.UUID,
        root_event_id: uuid.UUID,
    ) -> uuid.UUID:
        rows = (
            await self._session.scalars(
                select(EventORM).where(
                    EventORM.sect_id == sect_id,
                    EventORM.context["founding_situation_root_event_id"].as_string()
                    == str(root_event_id),
                )
            )
        ).all()
        for row in rows:
            response = (row.context or {}).get("founding_situation_response") or {}
            if response.get("response_kind") == "defer_for_review":
                return row.id
        raise DomainError("Review lifecycle transition requires a committed deferred response.")

    async def _append_lifecycle_world_event(
        self,
        *,
        event_id: uuid.UUID,
        actor_id: uuid.UUID,
        sect_id: uuid.UUID,
        occurred_at: datetime,
        simulation_date: date,
        event_type: EventType,
        payload: dict[str, object],
        causation_id: uuid.UUID | None = None,
    ) -> None:
        event_class = {
            EventType.RECORD_REVIEW_COMPLETED: RecordReviewCompletedEvent,
            EventType.RECORD_REVIEW_BLOCKED: RecordReviewBlockedEvent,
            EventType.RECORD_REVIEW_ABANDONED: RecordReviewAbandonedEvent,
        }[event_type]
        world_event = event_class(
            meta=EventMetadata(
                event_id=event_id,
                stream_id=sect_id,
                actor_id=actor_id,
                sect_id=sect_id,
                occurred_at=occurred_at,
                simulation_date=simulation_date,
                causation_id=causation_id,
            ),
            payload=payload,
        )
        await PostgresEventStore(lambda: self._session).append_many_in_session(
            self._session,
            [world_event],
        )
        self._session.add(
            EventOutboxORM(
                id=uuid.uuid5(event_id, "outbox"),
                event_id=event_id,
                kind=world_event.kind.value,
                idempotency_key=f"founding-review:{event_id}",
                payload=payload,
                metadata_json={
                    "source": "founding_record_review_v1",
                    "simulation_date": simulation_date.isoformat(),
                },
                status="published",
                created_at=occurred_at,
                published_at=occurred_at,
            )
        )
        await self._session.flush()

    async def _append_next_scene(
        self,
        *,
        sect_id: uuid.UUID,
        root_event_id: uuid.UUID,
        response_event_id: uuid.UUID,
        situation: FoundingSituationRoot,
        people_by_id: dict[uuid.UUID, AgentORM],
        response: FoundingSituationResponse,
        occurred_at: datetime,
        simulation_date: date,
    ) -> None:
        claimant = people_by_id[situation.claimant_agent_id]
        elder = people_by_id[situation.elder_agent_id]
        if response.response_kind == "defer_for_review":
            chapter = 2
            review_response_options = [
                {
                    "kind": "complete_review",
                    "label": "Complete the review",
                    "description": (
                        "End the review process without verifying either account or closing "
                        "the dispute."
                    ),
                },
                {
                    "kind": "dispute_preserved",
                    "label": "Preserve the dispute and close this thread",
                    "description": (
                        "Keep both accounts unresolved; this does not mean the review process "
                        "completed."
                    ),
                },
                {
                    "kind": "abandon_review",
                    "label": "Abandon the review",
                    "description": (
                        "Explicitly end the review process without deciding which account is "
                        "correct."
                    ),
                },
            ]
            context: dict[str, object] = {
                "system": "founding_era",
                "chapter": chapter,
                "resolution_mode": "founding_scene",
                "scene": (
                    f"The courtyard entry remains unchanged while {claimant.name}'s "
                    "correction waits for review. Neither account has been confirmed."
                ),
                "tension": "The record is still incomplete, and the disagreement remains open.",
                "next_question": "Will the circle close its review while preserving the "
                "disagreement?",
                "response_options": review_response_options,
                "founding_situation_response_options": review_response_options,
                "founding_situation_legacy_response_options": [
                    {
                        "kind": "stay_with_them",
                        "label": "Drill Fundamental Stance",
                        "description": "Practice the shared form together.",
                    },
                    {
                        "kind": "ask_what_they_saw",
                        "label": "Seek Elder's Insight",
                        "description": "Ask the elder to demonstrate the form.",
                    },
                    {
                        "kind": "invite_them_to_speak",
                        "label": "Open Courtyard Discussion",
                        "description": "Let the circle discuss the practice together.",
                    },
                ],
                "founding_situation_root_event_id": str(root_event_id),
                "founding_situation_review": {
                    "schema_version": 1,
                    "situation_key": situation.situation_key,
                    "claimant_agent_id": str(situation.claimant_agent_id),
                    "elder_agent_id": str(situation.elder_agent_id),
                },
            }
        elif response.response_kind == "record_both_accounts":
            chapter = 2
            context = {
                "system": "founding_era",
                "chapter": chapter,
                "resolution_mode": "founding_scene",
                "scene": (
                    f"The shared record now preserves {claimant.name}'s correction "
                    f"beside {elder.name}'s entry as disputed. Neither is confirmed."
                ),
                "tension": "The circle can continue without treating an unresolved claim as fact.",
                "next_question": "What will the circle practice together before the gate opens?",
                "response_options": [
                    {
                        "kind": "stay_with_them",
                        "label": "Drill Fundamental Stance",
                        "description": "Practice the shared form together.",
                    },
                    {
                        "kind": "ask_what_they_saw",
                        "label": "Seek Elder's Insight",
                        "description": "Ask the elder to demonstrate the form.",
                    },
                    {
                        "kind": "invite_them_to_speak",
                        "label": "Open Courtyard Discussion",
                        "description": "Let the circle discuss the practice together.",
                    },
                ],
            }
        else:
            chapter = 3
            context = {
                "system": "founding_era",
                "chapter": chapter,
                "resolution_mode": "founding_scene",
                "scene": (
                    "At dusk, the disciples gather to decide how they will spend their first "
                    "evening together."
                ),
                "tension": (
                    "The circle has preserved its disagreement and can now turn to the next "
                    "shared task."
                ),
                "next_question": "How will the circle spend its first evening cultivation session?",
                "response_options": [
                    {
                        "kind": "stay_with_them",
                        "label": "Courtyard Breath Meditation",
                        "description": "Lead the disciples in calm, synchronized breathing.",
                    },
                    {
                        "kind": "ask_what_they_saw",
                        "label": "Perimeter Awareness Patrol",
                        "description": "Send disciple pairs to observe the mountain ridge.",
                    },
                    {
                        "kind": "invite_them_to_speak",
                        "label": "Decipher Ancient Tablet",
                        "description": "Gather to interpret the courtyard tablet.",
                    },
                ],
            }

        context["source_event_id"] = str(response_event_id)
        context["founding_situation_root_event_id"] = str(root_event_id)
        scene = EventORM(
            sect_id=sect_id,
            event_type=EventType.RITUAL,
            severity=0.2,
            context=context,
            occurred_at=(occurred_at + timedelta(microseconds=1))
            .astimezone(UTC)
            .replace(tzinfo=None),
            simulation_date=simulation_date,
        )
        self._session.add(scene)
        await self._session.flush()
        self._session.add_all(
            [
                EventParticipantORM(
                    event_id=scene.id,
                    agent_id=situation.claimant_agent_id,
                    role=EventParticipantRole.TARGET,
                ),
                EventParticipantORM(
                    event_id=scene.id,
                    agent_id=situation.elder_agent_id,
                    role=EventParticipantRole.WITNESS,
                ),
            ]
        )
        await self._session.flush()
