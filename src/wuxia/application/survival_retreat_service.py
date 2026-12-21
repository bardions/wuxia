"""Atomic owner-scoped SafeRetreat from immutable exposure inputs."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.core.api_errors import ApiError
from wuxia.domain.agents.survival_retreat import (
    ATTRIBUTE_SURVIVAL,
    SURVIVAL_RETREAT_RULESET_VERSION,
    bounded_value,
    eligible_responder,
    safe_retreat,
    survival_gain,
)
from wuxia.domain.event_sourcing.events import EventMetadata, SurvivalRetreatResolvedEvent
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.survival_retreat import (
    SurvivalExposureORM,
    SurvivalResponseORM,
    SurvivalSuccessORM,
)
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


async def respond_safe_retreat(
    session: AsyncSession,
    *,
    player_id: uuid.UUID,
    sect_id: uuid.UUID,
    submission_id: uuid.UUID,
    exposure_id: uuid.UUID,
    responder_agent_id: uuid.UUID,
    idempotency_key: str,
) -> dict[str, object]:
    key = idempotency_key.strip()
    if not key:
        raise ApiError(
            code="IDEMPOTENCY_KEY_REQUIRED", message="A response key is required.", status=422
        )
    request_hash = hashlib.sha256(
        json.dumps(
            {
                "sect_id": str(sect_id),
                "submission_id": str(submission_id),
                "exposure_id": str(exposure_id),
                "responder_agent_id": str(responder_agent_id),
                "response": "safe_retreat",
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    # Player group lock serializes keys even across the owner's different sects.
    await session.scalar(select(PlayerORM).where(PlayerORM.id == player_id).with_for_update())
    await session.scalar(select(SectORM).where(SectORM.id == sect_id).with_for_update())
    submission = await session.scalar(
        select(ExpeditionSubmissionORM)
        .where(
            ExpeditionSubmissionORM.id == submission_id,
            ExpeditionSubmissionORM.player_id == player_id,
            ExpeditionSubmissionORM.sect_id == sect_id,
        )
        .with_for_update()
    )
    exposure = (
        await session.scalar(
            select(SurvivalExposureORM)
            .where(
                SurvivalExposureORM.id == exposure_id,
                SurvivalExposureORM.submission_id == submission_id,
                SurvivalExposureORM.sect_id == sect_id,
            )
            .with_for_update()
        )
        if submission is not None
        else None
    )
    if exposure is None:
        raise ApiError(code="EXPOSURE_NOT_FOUND", message="Exposure was not found.", status=404)
    existing = await session.scalar(
        select(SurvivalResponseORM).where(
            (SurvivalResponseORM.exposure_id == exposure_id)
            | (
                (SurvivalResponseORM.player_id == player_id)
                & (SurvivalResponseORM.idempotency_key == key)
            )
        )
    )
    if existing is not None:
        if existing.request_hash == request_hash and existing.idempotency_key == key:
            return existing.result
        raise ApiError(
            code="RETREAT_RESPONSE_CONFLICT",
            message="A different response is already recorded.",
            status=409,
        )
    if exposure.state != "active" or submission.traversal_status != "awaiting_response":
        raise ApiError(
            code="RETREAT_RESPONSE_CONFLICT",
            message="Passage is not awaiting a response.",
            status=409,
        )

    actor = await session.scalar(
        select(AgentORM).where(AgentORM.id == responder_agent_id).with_for_update()
    )
    inputs = exposure.input_snapshot
    owned = {str(actor.id)} if actor is not None and actor.sect_id == sect_id else set()
    if not eligible_responder(str(responder_agent_id), inputs["roster"], owned):
        raise ApiError(
            code="RESPONDER_NOT_ELIGIBLE",
            message="Select an eligible expedition responder.",
            status=403,
        )
    participant = next(
        item for item in inputs["participants"] if item["agent_id"] == str(responder_agent_id)
    )
    survival_input = bounded_value(participant["survival_value"])
    if (
        inputs["ruleset_version"] != SURVIVAL_RETREAT_RULESET_VERSION
        or inputs["preparation"] != 0
        or inputs["preparation_provenance"] != "missing_producer"
    ):
        raise ValueError("SafeRetreat exposure has invalid immutable inputs.")
    if (
        participant["survival_state"] not in {"missing", "recorded"}
        or (participant["survival_state"] == "missing" and survival_input != 0)
        or inputs["roster"] != sorted(submission.member_agent_ids)
    ):
        raise ValueError("SafeRetreat exposure differs from its immutable roster provenance.")
    success = safe_retreat(survival_input, exposure.retreat_difficulty)
    state = await session.scalar(
        select(AgentAttributeStateORM)
        .where(
            AgentAttributeStateORM.agent_id == responder_agent_id,
            AgentAttributeStateORM.attribute_key == ATTRIBUTE_SURVIVAL,
        )
        .with_for_update()
    )
    previous = state.current_value if state is not None else 0
    receipt = await session.get(
        SurvivalSuccessORM, (responder_agent_id, exposure.hazard_source_event_id)
    )
    gain = survival_gain(previous, success=success, previously_succeeded=receipt is not None)
    now = datetime.now(UTC)
    event_id = uuid.uuid5(exposure.id, "safe-retreat-response")
    growth = (
        {
            "agent_id": str(responder_agent_id),
            "previous_value": previous,
            "gained_value": gain,
            "new_value": previous + gain,
        }
        if gain
        else None
    )
    result = {
        "exposure_id": str(exposure.id),
        "submission_id": str(submission.id),
        "response": "safe_retreat",
        "outcome": "success" if success else "failure",
        "exposure_state": "withdrawn" if success else "active",
        "passage_status": "withdrawn" if success else "awaiting_response",
        "responder_agent_id": str(responder_agent_id),
        "survival_snapshot": survival_input,
        "survival_state": participant["survival_state"],
        "preparation": 0,
        "preparation_provenance": "missing_producer",
        "retreat_difficulty": exposure.retreat_difficulty,
        "hazard_source_event_id": str(exposure.hazard_source_event_id),
        "event_id": str(event_id),
        "survival_growth": growth,
        "ruleset_version": SURVIVAL_RETREAT_RULESET_VERSION,
        "responded_at": now.isoformat(),
    }
    context = {"system": "survival_safe_retreat", **result}
    session.add(
        EventORM(
            id=event_id,
            sect_id=sect_id,
            event_type=EventType.EXPLORATION,
            severity=0.2,
            context=context,
            occurred_at=now,
            stream_id=sect_id,
            participants=[
                EventParticipantORM(
                    event_id=event_id,
                    agent_id=responder_agent_id,
                    role=EventParticipantRole.INITIATOR,
                )
            ],
        )
    )
    await session.flush()
    if success and receipt is None:
        session.add(
            SurvivalSuccessORM(
                responder_agent_id=responder_agent_id,
                hazard_source_event_id=exposure.hazard_source_event_id,
                response_event_id=event_id,
            )
        )
    if gain:
        if state is None:
            session.add(
                AgentAttributeStateORM(
                    agent_id=responder_agent_id,
                    attribute_key=ATTRIBUTE_SURVIVAL,
                    current_value=previous + gain,
                )
            )
        else:
            state.current_value = previous + gain
        session.add(
            AgentAttributeGrowthORM(
                agent_id=responder_agent_id,
                attribute_key=ATTRIBUTE_SURVIVAL,
                source_event_id=event_id,
                source_action_id=None,
                previous_value=previous,
                gained_value=gain,
                new_value=previous + gain,
                ruleset_version=SURVIVAL_RETREAT_RULESET_VERSION,
                source_occurred_at=now,
            )
        )
    event_store = PostgresEventStore(lambda: session, outbox=EventOutbox(lambda: session))
    await event_store.append_many_in_session(
        session,
        [
            SurvivalRetreatResolvedEvent(
                meta=EventMetadata(
                    event_id=event_id,
                    stream_id=sect_id,
                    actor_id=responder_agent_id,
                    sect_id=sect_id,
                    occurred_at=now,
                    correlation_id=submission.id,
                    causation_id=exposure.hazard_source_event_id,
                ),
                payload=context,
            )
        ],
    )
    exposure.state = result["exposure_state"]
    submission.traversal_status = result["passage_status"]
    submission.traversal_blockers = ["passage_withdrawn" if success else "hazard_response_failed"]
    submission.resolution_blockers = list(submission.traversal_blockers)
    submission.traversal_result = {
        **submission.traversal_result,
        "status": result["passage_status"],
        "blockers": list(submission.traversal_blockers),
        "survival_exposure": {
            **submission.traversal_result["survival_exposure"],
            "state": exposure.state,
            "response": result,
        },
    }
    session.add(
        SurvivalResponseORM(
            exposure_id=exposure.id,
            player_id=player_id,
            responder_agent_id=responder_agent_id,
            event_id=event_id,
            idempotency_key=key,
            request_hash=request_hash,
            outcome=result["outcome"],
            result=result,
            responded_at=now,
        )
    )
    await session.flush()
    return result


async def survival_development_projection(
    session: AsyncSession, *, agent_id: uuid.UUID, sect_id: uuid.UUID
) -> dict[str, object]:
    """Expose Survival only with committed response/growth provenance, never seeded counters."""
    state = await session.get(AgentAttributeStateORM, (agent_id, ATTRIBUTE_SURVIVAL))
    if state is None:
        return {"status": "not_started", "value": None}
    rows = (
        await session.execute(
            select(
                AgentAttributeGrowthORM,
                SurvivalResponseORM,
                SurvivalExposureORM,
                WorldEventORM,
                EventORM,
            )
            .join(
                SurvivalResponseORM,
                SurvivalResponseORM.event_id == AgentAttributeGrowthORM.source_event_id,
            )
            .join(SurvivalExposureORM, SurvivalExposureORM.id == SurvivalResponseORM.exposure_id)
            .join(WorldEventORM, WorldEventORM.event_id == SurvivalResponseORM.event_id)
            .join(EventORM, EventORM.id == SurvivalResponseORM.event_id)
            .where(
                AgentAttributeGrowthORM.agent_id == agent_id,
                AgentAttributeGrowthORM.attribute_key == ATTRIBUTE_SURVIVAL,
                SurvivalExposureORM.sect_id == sect_id,
            )
            .order_by(
                AgentAttributeGrowthORM.source_occurred_at.desc(), AgentAttributeGrowthORM.id.desc()
            )
            .limit(11)
        )
    ).all()
    if not rows:
        return {"status": "not_started", "value": None}
    changes = []
    for growth, response, exposure, canonical, event_row in rows:
        expected = {
            "agent_id": str(agent_id),
            "previous_value": growth.previous_value,
            "gained_value": growth.gained_value,
            "new_value": growth.new_value,
        }
        if (
            response.responder_agent_id != agent_id
            or response.outcome != "success"
            or exposure.state != "withdrawn"
            or canonical.kind != "survival.safe_retreat.resolved"
            or canonical.sect_id != sect_id
            or canonical.actor_id != agent_id
            or event_row.sect_id != sect_id
            or event_row.event_type != EventType.EXPLORATION
            or event_row.context != canonical.payload
            or canonical.payload != {"system": "survival_safe_retreat", **response.result}
            or response.result.get("hazard_source_event_id") != str(exposure.hazard_source_event_id)
            or response.result.get("survival_growth") != expected
            or growth.ruleset_version != SURVIVAL_RETREAT_RULESET_VERSION
        ):
            raise ApiError(
                code="AGENT_DEVELOPMENT_SOURCE_INCONSISTENT",
                message="Character development sources could not be reconciled.",
                status=500,
            )
        changes.append(
            {
                "previous_value": growth.previous_value,
                "gained_value": growth.gained_value,
                "new_value": growth.new_value,
                "source_event_id": growth.source_event_id,
                "source_occurred_at": growth.source_occurred_at,
                "ruleset_version": growth.ruleset_version,
            }
        )
    if state is None or state.current_value != changes[0]["new_value"]:
        raise ApiError(
            code="AGENT_DEVELOPMENT_PROJECTION_INCONSISTENT",
            message="Character development records could not be reconciled.",
            status=500,
        )
    return {
        "status": "available",
        "value": state.current_value,
        "recent_changes": changes[:10],
        "history_truncated": len(changes) > 10,
    }
