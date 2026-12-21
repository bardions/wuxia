"""Read-only, source-validated Perception and Strength development."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.core.api_errors import ApiError
from wuxia.domain.agents.character_development import PERCEPTION_ROUTE_DETECTION_RULESET_VERSION
from wuxia.domain.agents.physical_challenge import (
    PHYSICAL_CHALLENGES,
    resolve_physical_challenge,
)
from wuxia.domain.agents.route_detection import active_site_hazard_fact, site_origin_detection_fact
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM
from wuxia.infrastructure.database.orm.exploration_routes import (
    ExplorationRouteORM,
    RouteDetectionRecordORM,
)
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.physical_challenges import PhysicalChallengeRunORM
from wuxia.infrastructure.database.orm.survival_retreat import SurvivalExposureORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM


def _inconsistent(*, projection: bool = False) -> ApiError:
    return ApiError(
        code=(
            "AGENT_DEVELOPMENT_PROJECTION_INCONSISTENT"
            if projection
            else "AGENT_DEVELOPMENT_SOURCE_INCONSISTENT"
        ),
        message="Character development records could not be reconciled.",
        status=500,
    )


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


async def attribute_development_projection(
    session: AsyncSession, *, agent_id: uuid.UUID, sect_id: uuid.UUID, attribute: str
) -> dict[str, object]:
    """Missing history is unavailable; seeded state alone never establishes development."""
    if attribute not in {"perception", "strength"}:
        raise ValueError("Unsupported development attribute.")
    state = await session.get(AgentAttributeStateORM, (agent_id, attribute))
    roles = (
        (EventParticipantRole.INITIATOR,)
        if attribute == "strength"
        else (EventParticipantRole.TRAVERSER, EventParticipantRole.WITNESS)
    )
    rows = (
        await session.execute(
            select(AgentAttributeGrowthORM, EventORM, WorldEventORM, EventParticipantORM)
            .outerjoin(EventORM, EventORM.id == AgentAttributeGrowthORM.source_event_id)
            .outerjoin(
                WorldEventORM, WorldEventORM.event_id == AgentAttributeGrowthORM.source_event_id
            )
            .outerjoin(
                EventParticipantORM,
                and_(
                    EventParticipantORM.event_id == AgentAttributeGrowthORM.source_event_id,
                    EventParticipantORM.agent_id == agent_id,
                ),
            )
            .where(
                AgentAttributeGrowthORM.agent_id == agent_id,
                AgentAttributeGrowthORM.attribute_key == attribute,
            )
            .order_by(AgentAttributeGrowthORM.new_value.desc(), AgentAttributeGrowthORM.id.desc())
            .limit(11)
        )
    ).all()
    if not rows:
        return {"status": "not_started", "value": None}
    changes = []
    for growth, event, canonical, participant in rows:
        expected = {
            "agent_id": str(agent_id),
            "previous_value": growth.previous_value,
            "gained_value": growth.gained_value,
            "new_value": growth.new_value,
        }
        legacy_paused_detection_without_participant = (
            attribute == "perception"
            and canonical is not None
            and canonical.payload.get("outcome") == "awaiting_response"
            and participant is None
        )
        if (
            event is None
            or canonical is None
            or (participant is None and not legacy_paused_detection_without_participant)
            or event.id != growth.source_event_id
            or canonical.event_id != growth.source_event_id
            or event.sect_id != sect_id
            or canonical.sect_id != sect_id
            or canonical.stream_id != sect_id
            or (
                participant is not None
                and (
                    participant.agent_id != agent_id
                    or participant.event_id != growth.source_event_id
                    or participant.role not in roles
                )
            )
            or event.context != canonical.payload
            or _utc(event.occurred_at) != _utc(growth.source_occurred_at)
            or _utc(canonical.occurred_at) != _utc(growth.source_occurred_at)
            or growth.source_action_id is not None
            or growth.gained_value != 1
            or growth.new_value != growth.previous_value + 1
            or not 0 <= growth.previous_value < 100
        ):
            raise _inconsistent()
        if attribute == "strength":
            await _validate_strength(session, agent_id, sect_id, growth, event, canonical, expected)
        else:
            await _validate_perception(
                session, agent_id, sect_id, growth, event, canonical, participant, expected
            )
        changes.append(
            {
                **{key: expected[key] for key in ("previous_value", "gained_value", "new_value")},
                "source_event_id": growth.source_event_id,
                "source_occurred_at": growth.source_occurred_at,
                "ruleset_version": growth.ruleset_version,
            }
        )
    if (
        state is None
        or state.current_value != changes[0]["new_value"]
        or any(
            newer["previous_value"] != older["new_value"]
            for newer, older in zip(changes, changes[1:], strict=False)
        )
    ):
        raise _inconsistent(projection=True)
    return {
        "status": "available",
        "value": state.current_value,
        "recent_changes": changes[:10],
        "history_truncated": len(changes) > 10,
    }


async def _validate_strength(
    session: AsyncSession,
    agent_id: uuid.UUID,
    sect_id: uuid.UUID,
    growth: AgentAttributeGrowthORM,
    event: EventORM,
    canonical: WorldEventORM,
    expected: dict[str, object],
) -> None:
    run = await session.scalar(
        select(PhysicalChallengeRunORM).where(PhysicalChallengeRunORM.event_id == event.id)
    )
    context = canonical.payload
    challenge = next(
        (item for item in PHYSICAL_CHALLENGES if item.id == context.get("challenge_id")), None
    )
    if (
        run is None
        or run.sect_id != sect_id
        or run.performer_agent_id != agent_id
        or canonical.actor_id != agent_id
        or canonical.kind != "training.physical_challenge.resolved"
        or event.event_type != EventType.TRAINING
        or context != {"system": "physical_challenge", **run.result}
        or context.get("performer_agent_id") != str(agent_id)
        or context.get("event_id") != str(event.id)
        or context.get("id") != str(run.id)
        or context.get("outcome") != "success"
        or context.get("growth") != expected
        or not isinstance(context.get("growth"), dict)
        or any(
            type(context["growth"].get(key)) is not int
            for key in ("previous_value", "gained_value", "new_value")
        )
        or type(context.get("strength_snapshot")) is not int
        or context.get("strength_snapshot") != growth.previous_value
        or context.get("ruleset_version") != growth.ruleset_version
        or growth.ruleset_version
        not in {
            "physical_weighted_form_v1",
            "physical_weighted_form_v2",
            "physical_weighted_form_v3",
        }
        or challenge is None
        or any(context.get(key) != value for key, value in run.input_snapshot.items())
        or (
            growth.ruleset_version != "physical_weighted_form_v1"
            and (
                context.get("growth_qualified") is not True
                or context.get("growth_status") != "earned"
            )
        )
    ):
        raise _inconsistent()
    measured = resolve_physical_challenge(challenge, growth.previous_value)
    if any(context.get(key) != value for key, value in measured.items()):
        raise _inconsistent()


async def _validate_perception(
    session: AsyncSession,
    agent_id: uuid.UUID,
    sect_id: uuid.UUID,
    growth: AgentAttributeGrowthORM,
    event: EventORM,
    canonical: WorldEventORM,
    participant: EventParticipantORM | None,
    expected: dict[str, object],
) -> None:
    context = canonical.payload
    detection = context.get("route_detection")
    try:
        route_id = uuid.UUID(str(context.get("route_id")))
        submission_id = uuid.UUID(str(context.get("submission_id")))
    except ValueError as exc:
        raise _inconsistent() from exc
    route = await session.get(ExplorationRouteORM, route_id)
    receipt = await session.get(RouteDetectionRecordORM, route_id)
    submission = await session.get(ExpeditionSubmissionORM, submission_id)
    actual = context.get("actual_traverser_ids")
    if (
        route is None
        or receipt is None
        or submission is None
        or route.sect_id != sect_id
        or submission.sect_id != sect_id
        or submission.route_id != route_id
        or submission.traversal_event_id != event.id
        or canonical.actor_id != submission.leader_agent_id
        or canonical.kind != "exploration"
        or event.event_type != EventType.EXPLORATION
        or context.get("system") != "exploration_route_traversal"
        or context.get("source") != "authored_route_traversal"
        or context.get("outcome") not in {"completed", "awaiting_response"}
        or growth.ruleset_version != PERCEPTION_ROUTE_DETECTION_RULESET_VERSION
        or not isinstance(actual, list)
        or not all(isinstance(value, str) for value in actual)
        or len(actual) != len(set(actual))
        or not isinstance(detection, dict)
        or detection.get("status") != "detected"
        or detection.get("detector_agent_id") != str(agent_id)
        or submission.detector_agent_id != agent_id
        or detection.get("perception_growth") != expected
        or not isinstance(detection.get("perception_growth"), dict)
        or any(
            type(detection["perception_growth"].get(key)) is not int
            for key in ("previous_value", "gained_value", "new_value")
        )
        or receipt.detector_agent_id != agent_id
        or receipt.first_detection_event_id != event.id
        or receipt.detection_fact_id != route.detection_fact_id
        or receipt.detection_kind != route.detection_kind
        or detection.get("detection_fact_id") != str(receipt.detection_fact_id)
        or detection.get("detection_kind") != receipt.detection_kind
        or detection.get("detection_threshold") != route.detection_threshold
        or type(detection.get("perception_snapshot")) is not int
        or not 0 <= detection["perception_snapshot"] <= 100
        or detection.get("perception_state") not in {"missing", "recorded"}
        or (
            detection.get("perception_state") == "missing" and detection["perception_snapshot"] != 0
        )
        or type(route.detection_threshold) is not int
        or detection["perception_snapshot"] < route.detection_threshold
    ):
        raise _inconsistent()
    if context["outcome"] == "completed":
        if (
            participant is None
            or participant.role != EventParticipantRole.TRAVERSER
            or str(agent_id) not in actual
            or str(canonical.actor_id) not in actual
        ):
            raise _inconsistent()
    else:
        exposure_fact = context.get("survival_exposure")
        if not isinstance(exposure_fact, dict):
            raise _inconsistent()
        try:
            exposure_id = uuid.UUID(str(exposure_fact.get("id")))
        except ValueError as exc:
            raise _inconsistent() from exc
        exposure = await session.get(SurvivalExposureORM, exposure_id)
        roster = exposure_fact.get("roster")
        if (
            (participant is not None and participant.role != EventParticipantRole.WITNESS)
            or actual != []
            or exposure is None
            or exposure.sect_id != sect_id
            or exposure.submission_id != submission_id
            or exposure_fact.get("state") != "active"
            or context.get("blockers") != ["hazard_response_required"]
            or not isinstance(roster, list)
            or not all(isinstance(value, str) for value in roster)
            or len(roster) != len(set(roster))
            or str(agent_id) not in roster
            or str(canonical.actor_id) not in roster
            or exposure.input_snapshot.get("roster") != roster
            or exposure.input_snapshot.get("hazard_fact") != detection.get("detection_fact")
            or exposure_fact.get("hazard_source_event_id") != str(exposure.hazard_source_event_id)
            or not isinstance(detection.get("detection_fact"), dict)
            or detection["detection_fact"].get("source_event_id")
            != str(exposure.hazard_source_event_id)
            or detection.get("detection_kind") != "hazard"
        ):
            raise _inconsistent()
    fact = detection.get("detection_fact")
    site = await session.get(HistoricalSiteORM, route.site_id)
    if (
        site is None
        or context.get("site_id") != str(site.id)
        or context.get("site_source_event_id") != str(site.source_event_id)
        or submission.site_id != site.id
    ):
        raise _inconsistent()
    # Legacy committed detections have no source content; never reconstruct it.
    if fact is None and route.detection_fact is None:
        return
    if not isinstance(fact, dict) or fact != route.detection_fact:
        raise _inconsistent()
    try:
        source_id = uuid.UUID(str(fact.get("source_event_id")))
        source = await session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == source_id)
        )
        if source is None or context.get("site_id") != str(site.id):
            raise ValueError("Missing source or mismatched site.")
        if route.detection_kind == "hazard":
            resolved = active_site_hazard_fact(
                source_event_id=source.event_id,
                source_event_kind=source.kind,
                source_sect_id=source.sect_id,
                source_payload=source.payload,
                sect_id=sect_id,
                site_id=site.id,
                subject_id=site.source_subject_id,
                region_id=site.region_id,
                visibility_scope=site.visibility_scope,
            )
            source_facts = resolved["source_facts"]
            if (
                not isinstance(source_facts, dict)
                or source_facts.get("perception_difficulty") != route.detection_threshold
            ):
                raise ValueError("Mismatched hazard difficulty.")
        else:
            if source_id != site.source_event_id:
                raise ValueError("Mismatched origin source.")
            resolved = site_origin_detection_fact(
                source_event_id=source.event_id,
                source_event_kind=source.kind,
                source_sect_id=source.sect_id,
                source_payload=source.payload,
                sect_id=sect_id,
                subject_id=site.source_subject_id,
                region_id=site.region_id,
                origin_family=site.origin_family,
                visibility_scope=site.visibility_scope,
            )
        if fact != resolved:
            raise ValueError("Mismatched detection facts.")
    except (ValueError, KeyError, TypeError) as exc:
        raise _inconsistent() from exc
