"""Resolve due authored routes and materialize first-traversal growth atomically."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.agents.character_development import (
    ATTRIBUTE_EXPLORATION,
    ATTRIBUTE_PERCEPTION,
    EXPLORATION_ROUTE_RULESET_VERSION,
    PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
    exploration_gain_for,
    perception_detects,
    perception_gain_for,
)
from wuxia.domain.agents.route_detection import active_site_hazard_fact, site_origin_detection_fact
from wuxia.domain.agents.survival_retreat import SURVIVAL_RETREAT_RULESET_VERSION, bounded_value
from wuxia.domain.event_sourcing.events import EventMetadata, ExplorationEvent
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM
from wuxia.infrastructure.database.orm.exploration_routes import (
    AgentRouteFamiliarityORM,
    ExplorationRouteORM,
    RouteDetectionRecordORM,
)
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.survival_retreat import SurvivalExposureORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore

logger = logging.getLogger(__name__)
_MAX_TRAVERSAL_RETRIES = 5


async def resolve_due_route_traversals(
    session: AsyncSession,
    *,
    now: datetime | None = None,
    limit: int = 20,
) -> int:
    if limit <= 0:
        return 0
    resolved_at = now or datetime.now(UTC)
    rows = (
        await session.scalars(
            select(ExpeditionSubmissionORM)
            .where(
                ExpeditionSubmissionORM.status == "submitted",
                ExpeditionSubmissionORM.traversal_status == "pending",
                ExpeditionSubmissionORM.traversal_expected_return_at <= resolved_at,
                ExpeditionSubmissionORM.traversal_dead_lettered_at.is_(None),
                (
                    ExpeditionSubmissionORM.traversal_next_attempt_at.is_(None)
                    | (ExpeditionSubmissionORM.traversal_next_attempt_at <= resolved_at)
                ),
            )
            .order_by(
                ExpeditionSubmissionORM.traversal_expected_return_at,
                ExpeditionSubmissionORM.submitted_at,
                ExpeditionSubmissionORM.id,
            )
            .with_for_update(skip_locked=True)
            .limit(limit)
        )
    ).all()
    event_store = PostgresEventStore(
        lambda: session,
        outbox=EventOutbox(lambda: session),
    )
    resolved = 0
    for submission in rows:
        try:
            async with session.begin_nested():
                await _resolve_one(session, event_store, submission, resolved_at)
                submission.traversal_last_error = None
                submission.traversal_next_attempt_at = None
                await session.flush()
            resolved += 1
        except Exception:
            await session.refresh(submission)
            submission.traversal_retry_count += 1
            submission.traversal_last_error = "ROUTE_TRAVERSAL_RESOLUTION_FAILED"
            submission.traversal_blockers = ["route_traversal_worker_retry"]
            if submission.traversal_retry_count >= _MAX_TRAVERSAL_RETRIES:
                submission.traversal_dead_lettered_at = resolved_at
                submission.traversal_next_attempt_at = None
                submission.traversal_blockers = ["route_traversal_worker_dead_lettered"]
                logger.exception(
                    "route traversal reached its retry limit",
                    extra={"submission_id": str(submission.id)},
                )
            else:
                delay_seconds = 2**submission.traversal_retry_count
                submission.traversal_next_attempt_at = resolved_at + timedelta(
                    seconds=delay_seconds
                )
                logger.exception(
                    "route traversal resolution will retry",
                    extra={
                        "submission_id": str(submission.id),
                        "retry_count": submission.traversal_retry_count,
                    },
                )
            await session.flush()
    return resolved


async def _resolve_one(
    session: AsyncSession,
    event_store: PostgresEventStore,
    submission: ExpeditionSubmissionORM,
    now: datetime,
) -> None:
    if submission.route_id is None or submission.route_snapshot is None:
        raise ValueError("Scheduled route traversal is missing its committed route snapshot.")
    route = await session.scalar(
        select(ExplorationRouteORM)
        .where(ExplorationRouteORM.id == submission.route_id)
        .with_for_update()
    )
    site = await session.scalar(
        select(HistoricalSiteORM)
        .where(HistoricalSiteORM.id == submission.site_id)
        .with_for_update()
    )
    if route is None or site is None:
        raise ValueError("Scheduled route or site disappeared before traversal resolution.")
    snapshot = submission.route_snapshot
    if (
        route.sect_id != submission.sect_id
        or route.site_id != site.id
        or route.route_version != submission.route_version
        or snapshot.get("ruleset_version") != EXPLORATION_ROUTE_RULESET_VERSION
        or snapshot.get("route_id") != str(route.id)
        or snapshot.get("route_version") != route.route_version
        or snapshot.get("base_duration_seconds") != route.base_duration_seconds
    ):
        raise ValueError("Scheduled route profile differs from its immutable snapshot.")

    blockers: list[str] = []
    if not route.traversable:
        blockers.append("route_not_traversable")
    if site.lifecycle_state not in {"declining", "ruined"}:
        blockers.append("site_not_expedition_ready")
    if site.visibility_scope == "private" and site.origin_sect_id != submission.sect_id:
        blockers.append("private_site_ownership_changed")

    member_ids = sorted({uuid.UUID(value) for value in submission.member_agent_ids}, key=str)
    if not member_ids:
        raise ValueError("Scheduled route traversal has no selected participants.")
    agents = (
        await session.scalars(
            select(AgentORM)
            .where(AgentORM.id.in_(member_ids))
            .order_by(AgentORM.id)
            .with_for_update()
        )
    ).all()
    owned_ids = {agent.id for agent in agents if agent.sect_id == submission.sect_id}
    if owned_ids != set(member_ids):
        blockers.append("route_roster_ownership_changed")

    source_event = await session.scalar(
        select(WorldEventORM).where(WorldEventORM.event_id == site.source_event_id)
    )
    if source_event is None:
        raise ValueError("Route site has no canonical source event.")
    if source_event.sect_id != submission.sect_id or site.origin_sect_id not in {
        None,
        submission.sect_id,
    }:
        blockers.append("site_source_cross_sect_provenance_unavailable")
        route_result = {
            "status": "blocked",
            "route_id": str(route.id),
            "route_version": route.route_version,
            "site_id": str(site.id),
            "site_source_event_id": str(site.source_event_id),
            "actual_traverser_ids": [],
            "novel_traverser_ids": [],
            "known_traverser_ids": [],
            "exploration_growth": [],
            "scheduled_duration_seconds": snapshot.get("scheduled_duration_seconds"),
            "saved_duration_seconds": snapshot.get("saved_duration_seconds"),
            "blockers": blockers,
        }
        submission.traversal_status = "blocked"
        submission.traversal_completed_at = None
        submission.traversal_resolved_at = now
        submission.traversal_event_id = None
        submission.traversal_result = route_result
        submission.traversal_blockers = blockers
        return

    completed = not blockers
    actual_traverser_ids = member_ids if completed else []
    familiarity_rows = (
        await session.scalars(
            select(AgentRouteFamiliarityORM.agent_id).where(
                AgentRouteFamiliarityORM.route_id == route.id,
                AgentRouteFamiliarityORM.agent_id.in_(actual_traverser_ids),
            )
        )
    ).all()
    known_ids = set(familiarity_rows)
    novel_ids = [agent_id for agent_id in actual_traverser_ids if agent_id not in known_ids]

    state_rows = (
        await session.scalars(
            select(AgentAttributeStateORM)
            .where(
                AgentAttributeStateORM.agent_id.in_(novel_ids),
                AgentAttributeStateORM.attribute_key == ATTRIBUTE_EXPLORATION,
            )
            .with_for_update()
        )
    ).all()
    states_by_agent = {row.agent_id: row for row in state_rows}
    growth_results: list[dict[str, object]] = []
    growth_mutations: list[tuple[uuid.UUID, int, int, int]] = []
    for agent_id in novel_ids:
        state = states_by_agent.get(agent_id)
        previous_value = state.current_value if state is not None else 0
        gained_value = exploration_gain_for(previous_value)
        if gained_value == 0:
            continue
        new_value = previous_value + gained_value
        growth_results.append(
            {
                "agent_id": str(agent_id),
                "previous_value": previous_value,
                "gained_value": gained_value,
                "new_value": new_value,
            }
        )
        growth_mutations.append((agent_id, previous_value, gained_value, new_value))

    event_id = uuid.uuid5(submission.id, "authored-route-traversal")
    detection_result: dict[str, object] | None = None
    detection_record: RouteDetectionRecordORM | None = None
    perception_growth: dict[str, object] | None = None
    perception_mutation: tuple[AgentAttributeStateORM | None, uuid.UUID, int, int, int] | None = (
        None
    )
    detection_snapshot = getattr(submission, "detection_snapshot", None)
    if detection_snapshot is not None and completed:
        detector_agent_id = getattr(submission, "detector_agent_id", None)
        if (
            not isinstance(detection_snapshot, dict)
            or detector_agent_id is None
            or detector_agent_id not in actual_traverser_ids
            or detector_agent_id not in owned_ids
            or route.detection_kind not in {"clue", "hazard"}
            or route.detection_fact_id is None
            or type(route.detection_threshold) is not int
            or detection_snapshot.get("ruleset_version")
            != PERCEPTION_ROUTE_DETECTION_RULESET_VERSION
            or detection_snapshot.get("detection_fact_id") != str(route.detection_fact_id)
            or detection_snapshot.get("detection_kind") != route.detection_kind
            or detection_snapshot.get("detection_threshold") != route.detection_threshold
            or detection_snapshot.get("perception_state") not in {"missing", "recorded"}
        ):
            raise ValueError("Scheduled detection differs from its committed actor or fact.")
        perception_input = detection_snapshot.get("perception_value")
        if (
            type(perception_input) is not int
            or not 0 <= perception_input <= 100
            or (detection_snapshot["perception_state"] == "missing" and perception_input != 0)
        ):
            raise ValueError("Scheduled detection has an invalid Perception snapshot.")
        fact = detection_snapshot.get("detection_fact")
        if fact is not None:
            if route.detection_kind == "hazard":
                hazard_source = await session.scalar(
                    select(WorldEventORM).where(
                        WorldEventORM.event_id == uuid.UUID(str(fact["source_event_id"]))
                    )
                )
                if hazard_source is None:
                    raise ValueError("Scheduled hazard source is missing.")
                canonical_fact = active_site_hazard_fact(
                    source_event_id=hazard_source.event_id,
                    source_event_kind=hazard_source.kind,
                    source_sect_id=hazard_source.sect_id,
                    source_payload=hazard_source.payload,
                    sect_id=submission.sect_id,
                    site_id=site.id,
                    subject_id=site.source_subject_id,
                    region_id=site.region_id,
                    visibility_scope=site.visibility_scope,
                )
                if (
                    canonical_fact["source_facts"]["perception_difficulty"]
                    != route.detection_threshold
                ):
                    raise ValueError("Scheduled hazard difficulty differs from its source.")
            else:
                canonical_fact = site_origin_detection_fact(
                    source_event_id=source_event.event_id,
                    source_event_kind=source_event.kind,
                    source_sect_id=source_event.sect_id,
                    source_payload=source_event.payload,
                    sect_id=submission.sect_id,
                    subject_id=site.source_subject_id,
                    region_id=site.region_id,
                    origin_family=site.origin_family,
                    visibility_scope=site.visibility_scope,
                )
            if fact != getattr(route, "detection_fact", None) or fact != canonical_fact:
                raise ValueError("Scheduled detection fact differs from its canonical source.")
        elif getattr(route, "detection_fact", None) is not None:
            raise ValueError("Scheduled source-backed detection is missing its committed fact.")

        known_detection = await session.scalar(
            select(RouteDetectionRecordORM)
            .where(RouteDetectionRecordORM.route_id == route.id)
            .with_for_update()
        )
        detection_result = {
            "status": "known" if known_detection is not None else "missed",
            "detector_agent_id": str(detector_agent_id),
            "perception_state": detection_snapshot["perception_state"],
            "perception_snapshot": perception_input,
        }
        if known_detection is not None:
            if known_detection.detection_fact_id != route.detection_fact_id:
                raise ValueError("Previously detected fact identity differs from the route.")
            detection_result["detection_kind"] = known_detection.detection_kind
            detection_result["detection_fact_id"] = str(known_detection.detection_fact_id)
            if fact is not None:
                detection_result["detection_fact"] = fact
        elif perception_detects(perception_input, route.detection_threshold):
            detection_result["status"] = "detected"
            detection_result["detection_kind"] = route.detection_kind
            detection_result["detection_fact_id"] = str(route.detection_fact_id)
            detection_result["detection_threshold"] = route.detection_threshold
            if fact is not None:
                detection_result["detection_fact"] = fact
            detection_record = RouteDetectionRecordORM(
                route_id=route.id,
                detection_fact_id=route.detection_fact_id,
                detection_kind=route.detection_kind,
                detector_agent_id=detector_agent_id,
                first_detection_event_id=event_id,
                detected_at=now,
            )
            perception_state = await session.scalar(
                select(AgentAttributeStateORM)
                .where(
                    AgentAttributeStateORM.agent_id == detector_agent_id,
                    AgentAttributeStateORM.attribute_key == ATTRIBUTE_PERCEPTION,
                )
                .with_for_update()
            )
            previous_value = perception_state.current_value if perception_state is not None else 0
            gained_value = perception_gain_for(previous_value)
            if gained_value:
                new_value = previous_value + gained_value
                perception_growth = {
                    "agent_id": str(detector_agent_id),
                    "previous_value": previous_value,
                    "gained_value": gained_value,
                    "new_value": new_value,
                }
                perception_mutation = (
                    perception_state,
                    detector_agent_id,
                    previous_value,
                    gained_value,
                    new_value,
                )
                detection_result["perception_growth"] = perception_growth
    survival_exposure: dict[str, object] | None = None
    survival_snapshot = getattr(submission, "survival_snapshot", None)
    if (
        completed
        and survival_snapshot is not None
        and survival_snapshot.get("enabled") is True
        and route.detection_kind == "hazard"
        and getattr(route, "detection_fact", None) is not None
    ):
        known_hazard = (
            detection_result is not None and detection_result["status"] in {"known", "detected"}
        ) or await session.scalar(
            select(RouteDetectionRecordORM.route_id).where(
                RouteDetectionRecordORM.route_id == route.id,
                RouteDetectionRecordORM.detection_fact_id == route.detection_fact_id,
            )
        ) is not None
        if known_hazard:
            fact = route.detection_fact
            hazard_source = await session.scalar(
                select(WorldEventORM).where(
                    WorldEventORM.event_id == uuid.UUID(str(fact["source_event_id"]))
                )
            )
            if hazard_source is None:
                raise ValueError("Known hazard has no canonical source.")
            canonical_fact = active_site_hazard_fact(
                source_event_id=hazard_source.event_id,
                source_event_kind=hazard_source.kind,
                source_sect_id=hazard_source.sect_id,
                source_payload=hazard_source.payload,
                sect_id=submission.sect_id,
                site_id=site.id,
                subject_id=site.source_subject_id,
                region_id=site.region_id,
                visibility_scope=site.visibility_scope,
            )
            if canonical_fact != fact:
                raise ValueError("Known hazard differs from its canonical source.")
            raw = hazard_source.payload["site_hazard_facts"]
            if "retreat_difficulty" in raw:
                difficulty = bounded_value(raw["retreat_difficulty"])
                if survival_snapshot[
                    "ruleset_version"
                ] != SURVIVAL_RETREAT_RULESET_VERSION or survival_snapshot["roster"] != sorted(
                    str(value) for value in member_ids
                ):
                    raise ValueError("Survival snapshot differs from its immutable roster.")
                exposure_id = uuid.uuid5(
                    submission.id, f"survival-exposure:{hazard_source.event_id}"
                )
                exposure_inputs = {**survival_snapshot, "hazard_fact": canonical_fact}
                session.add(
                    SurvivalExposureORM(
                        id=exposure_id,
                        submission_id=submission.id,
                        sect_id=submission.sect_id,
                        hazard_source_event_id=hazard_source.event_id,
                        retreat_difficulty=difficulty,
                        input_snapshot=exposure_inputs,
                        state="active",
                        exposed_at=now,
                    )
                )
                survival_exposure = {
                    "id": str(exposure_id),
                    "state": "active",
                    "hazard_source_event_id": str(hazard_source.event_id),
                    "retreat_difficulty": difficulty,
                    "roster": survival_snapshot["roster"],
                    "preparation": 0,
                    "preparation_provenance": "missing_producer",
                    "response": None,
                }
                completed = False
                actual_traverser_ids = []
                novel_ids = []
                growth_results = []
                growth_mutations = []
                blockers = ["hazard_response_required"]
                submission.resolution_blockers = list(blockers)
    route_snapshot = snapshot
    route_result = {
        "status": "awaiting_response"
        if survival_exposure
        else "completed"
        if completed
        else "blocked",
        "route_id": str(route.id),
        "route_version": route.route_version,
        "site_id": str(site.id),
        "site_source_event_id": str(site.source_event_id),
        "actual_traverser_ids": [str(value) for value in actual_traverser_ids],
        "novel_traverser_ids": [str(value) for value in novel_ids],
        "known_traverser_ids": [str(value) for value in actual_traverser_ids if value in known_ids],
        "exploration_growth": growth_results,
        "scheduled_duration_seconds": route_snapshot.get("scheduled_duration_seconds"),
        "saved_duration_seconds": route_snapshot.get("saved_duration_seconds"),
        "blockers": blockers,
        "detection": detection_result,
    }
    if survival_exposure is not None:
        route_result["survival_exposure"] = survival_exposure
    context: dict[str, object] = {
        "system": "exploration_route_traversal",
        "source": "authored_route_traversal",
        "ruleset_version": EXPLORATION_ROUTE_RULESET_VERSION,
        "outcome": route_result["status"],
        "submission_id": str(submission.id),
        "request_hash": submission.request_hash,
        "route_id": str(route.id),
        "route_version": route.route_version,
        "site_id": str(site.id),
        "site_source_event_id": str(site.source_event_id),
        "expected_return_at": submission.traversal_expected_return_at.isoformat(),
        "resolved_at": now.isoformat(),
        "base_duration_seconds": route_snapshot.get("base_duration_seconds"),
        "scheduled_duration_seconds": route_snapshot.get("scheduled_duration_seconds"),
        "saved_duration_seconds": route_snapshot.get("saved_duration_seconds"),
        "participant_inputs": route_snapshot.get("participants"),
        "actual_traverser_ids": [str(value) for value in actual_traverser_ids],
        "novel_traverser_ids": [str(value) for value in novel_ids],
        "known_traverser_ids": route_result["known_traverser_ids"],
        "exploration_growth": growth_results,
        "route_detection": detection_result,
        "blockers": blockers,
    }
    if survival_exposure is not None:
        context["survival_exposure"] = survival_exposure
    event = ExplorationEvent(
        meta=EventMetadata(
            event_id=event_id,
            stream_id=submission.sect_id,
            actor_id=submission.leader_agent_id,
            sect_id=submission.sect_id,
            occurred_at=now,
            correlation_id=submission.id,
            causation_id=site.source_event_id,
        ),
        payload=context,
    )
    event_row = EventORM(
        id=event_id,
        sect_id=submission.sect_id,
        event_type=EventType.EXPLORATION,
        severity=0.2,
        context=context,
        occurred_at=now,
        stream_id=submission.sect_id,
        participants=[
            EventParticipantORM(
                event_id=event_id,
                agent_id=agent_id,
                role=(
                    EventParticipantRole.WITNESS
                    if survival_exposure is not None
                    else EventParticipantRole.TRAVERSER
                ),
            )
            for agent_id in (
                [submission.detector_agent_id]
                if survival_exposure is not None and submission.detector_agent_id is not None
                else actual_traverser_ids
            )
        ],
    )
    session.add(event_row)
    await session.flush()
    if detection_record is not None:
        session.add(detection_record)
    if perception_mutation is not None:
        (
            perception_state,
            detector_agent_id,
            previous_value,
            gained_value,
            new_value,
        ) = perception_mutation
        if perception_state is None:
            session.add(
                AgentAttributeStateORM(
                    agent_id=detector_agent_id,
                    attribute_key=ATTRIBUTE_PERCEPTION,
                    current_value=new_value,
                )
            )
        else:
            perception_state.current_value = new_value
        session.add(
            AgentAttributeGrowthORM(
                agent_id=detector_agent_id,
                attribute_key=ATTRIBUTE_PERCEPTION,
                source_event_id=event_id,
                source_action_id=None,
                previous_value=previous_value,
                gained_value=gained_value,
                new_value=new_value,
                ruleset_version=PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
                source_occurred_at=now,
            )
        )
    if completed:
        for agent_id in novel_ids:
            session.add(
                AgentRouteFamiliarityORM(
                    agent_id=agent_id,
                    route_id=route.id,
                    first_traversal_event_id=event_id,
                    route_version=route.route_version,
                    first_traversed_at=now,
                )
            )
        for agent_id, previous_value, gained_value, new_value in growth_mutations:
            state = states_by_agent.get(agent_id)
            if state is None:
                session.add(
                    AgentAttributeStateORM(
                        agent_id=agent_id,
                        attribute_key=ATTRIBUTE_EXPLORATION,
                        current_value=new_value,
                    )
                )
            else:
                state.current_value = new_value
            session.add(
                AgentAttributeGrowthORM(
                    agent_id=agent_id,
                    attribute_key=ATTRIBUTE_EXPLORATION,
                    source_event_id=event_id,
                    source_action_id=None,
                    previous_value=previous_value,
                    gained_value=gained_value,
                    new_value=new_value,
                    ruleset_version=EXPLORATION_ROUTE_RULESET_VERSION,
                    source_occurred_at=now,
                )
            )
    await session.flush()
    await event_store.append_many_in_session(session, [event])
    submission.traversal_status = route_result["status"]
    submission.traversal_completed_at = now if completed else None
    submission.traversal_resolved_at = now
    submission.traversal_event_id = event_id
    submission.traversal_result = route_result
    submission.traversal_blockers = blockers
