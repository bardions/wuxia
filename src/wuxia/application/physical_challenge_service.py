"""Atomic owner-scoped paid physical training from server-owned requirements."""

import hashlib
import json
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.core.api_errors import ApiError
from wuxia.core.config import settings
from wuxia.domain.agents.physical_challenge import (
    ATTRIBUTE_STRENGTH,
    PHYSICAL_CHALLENGE_RULESET,
    PHYSICAL_CHALLENGES,
    resolve_physical_challenge,
    strength_gain,
)
from wuxia.domain.event_sourcing.events import EventMetadata, PhysicalChallengeResolvedEvent
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.momentum.models import MomentumAction, calculate_momentum_cost
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.physical_challenges import PhysicalChallengeRunORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.repositories import SQLAlchemyEventRepository
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


async def complete_physical_challenge(
    session: AsyncSession,
    *,
    player_id: uuid.UUID,
    sect_id: uuid.UUID,
    performer_agent_id: uuid.UUID,
    challenge_id: str,
    idempotency_key: str,
) -> dict[str, object]:
    key = idempotency_key.strip()
    if not key or len(key) > 160:
        raise ApiError(
            code="IDEMPOTENCY_KEY_REQUIRED", message="A bounded key is required.", status=422
        )
    request_hash = hashlib.sha256(
        json.dumps(
            {
                "sect_id": str(sect_id),
                "performer_agent_id": str(performer_agent_id),
                "challenge_id": challenge_id,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    await session.scalar(select(PlayerORM).where(PlayerORM.id == player_id).with_for_update())
    sect = await session.scalar(
        select(SectORM)
        .where(SectORM.id == sect_id, SectORM.player_id == player_id)
        .with_for_update()
    )
    if sect is None:
        raise ApiError(code="SECT_NOT_FOUND", message="Sect was not found.", status=404)
    existing = await session.scalar(
        select(PhysicalChallengeRunORM).where(
            PhysicalChallengeRunORM.player_id == player_id,
            PhysicalChallengeRunORM.idempotency_key == key,
        )
    )
    if existing is not None:
        if existing.request_hash != request_hash:
            raise ApiError(
                code="PHYSICAL_CHALLENGE_CONFLICT",
                message="This key already records different challenge inputs.",
                status=409,
            )
        return existing.result
    if not settings.physical_challenges_enabled:
        raise ApiError(
            code="FEATURE_NOT_FOUND", message="Physical challenges are unavailable.", status=404
        )
    challenge = next((item for item in PHYSICAL_CHALLENGES if item.id == challenge_id), None)
    if challenge is None:
        raise ApiError(
            code="PHYSICAL_CHALLENGE_NOT_FOUND", message="Challenge was not found.", status=404
        )
    performer = await session.scalar(
        select(AgentORM)
        .where(
            AgentORM.id == performer_agent_id,
            AgentORM.sect_id == sect_id,
        )
        .with_for_update()
    )
    if performer is None:
        raise ApiError(
            code="PERFORMER_NOT_ELIGIBLE", message="Choose a currently owned performer.", status=403
        )
    simulation_date = await SQLAlchemyEventRepository(session).founding_simulation_date(
        sect_id=sect_id
    )
    if simulation_date is None:
        raise ApiError(
            code="SIMULATION_ANCHOR_UNAVAILABLE",
            message="Physical training requires a committed simulation date or founding scene.",
            status=409,
        )
    existing_daily_growth = await session.scalar(
        select(AgentAttributeGrowthORM.source_event_id)
        .join(EventORM, EventORM.id == AgentAttributeGrowthORM.source_event_id)
        .where(
            AgentAttributeGrowthORM.agent_id == performer_agent_id,
            AgentAttributeGrowthORM.attribute_key == ATTRIBUTE_STRENGTH,
            EventORM.simulation_date == simulation_date,
        )
        .order_by(EventORM.occurred_at, EventORM.id)
        .limit(1)
    )
    if existing_daily_growth is not None:
        raise ApiError(
            code="PHYSICAL_CHALLENGE_GROWTH_ALREADY_EARNED",
            message=(
                "This performer already earned Strength growth for the current simulation date. "
                "No Momentum was charged."
            ),
            status=409,
        )
    same_date_success = await session.scalar(
        select(PhysicalChallengeRunORM.event_id)
        .where(
            PhysicalChallengeRunORM.performer_agent_id == performer_agent_id,
            PhysicalChallengeRunORM.input_snapshot["simulation_date"].as_string()
            == simulation_date.isoformat(),
            PhysicalChallengeRunORM.result["outcome"].as_string() == "success",
        )
        .order_by(PhysicalChallengeRunORM.completed_at, PhysicalChallengeRunORM.id)
        .limit(1)
    )
    if same_date_success is not None:
        raise ApiError(
            code="PHYSICAL_CHALLENGE_SUCCESS_ALREADY_RECORDED",
            message=(
                "This performer already has a successful physical challenge for the current "
                "simulation date. No Momentum was charged."
            ),
            status=409,
        )
    same_challenge_attempt = await session.scalar(
        select(PhysicalChallengeRunORM.id)
        .where(
            PhysicalChallengeRunORM.performer_agent_id == performer_agent_id,
            PhysicalChallengeRunORM.input_snapshot["simulation_date"].as_string()
            == simulation_date.isoformat(),
            PhysicalChallengeRunORM.input_snapshot["challenge_id"].as_string() == challenge.id,
        )
        .limit(1)
    )
    if same_challenge_attempt is not None:
        raise ApiError(
            code="PHYSICAL_CHALLENGE_ALREADY_ATTEMPTED",
            message=(
                "This challenge was already resolved for the performer on the current simulation "
                "date. No Momentum was charged."
            ),
            status=409,
        )
    growth_qualified = True
    cost = calculate_momentum_cost(MomentumAction.ELITE_TRAINING)
    if sect.momentum_current < cost:
        raise ApiError(
            code="INSUFFICIENT_MOMENTUM",
            message="Not enough Momentum for this attempt.",
            status=409,
        )
    state = await session.scalar(
        select(AgentAttributeStateORM)
        .where(
            AgentAttributeStateORM.agent_id == performer_agent_id,
            AgentAttributeStateORM.attribute_key == ATTRIBUTE_STRENGTH,
        )
        .with_for_update()
    )
    previous = state.current_value if state is not None else 0
    measured = resolve_physical_challenge(challenge, previous)
    succeeded = measured["outcome"] == "success"
    gain = strength_gain(previous, success=succeeded, growth_qualified=growth_qualified)
    if not succeeded:
        growth_status = "challenge_failed"
    elif previous >= 100:
        growth_status = "attribute_cap"
    elif not growth_qualified:
        growth_status = "daily_limit_reached"
    else:
        growth_status = "earned"
    run_id = uuid.uuid5(player_id, f"physical-challenge:{key}")
    event_id = uuid.uuid5(run_id, "resolved")
    now = datetime.now(UTC)
    inputs = {
        "challenge_id": challenge.id,
        "ruleset_version": PHYSICAL_CHALLENGE_RULESET,
        "performer_agent_id": str(performer_agent_id),
        "strength_snapshot": previous,
        "strength_state": "recorded" if state is not None else "missing",
        "base_force": challenge.base_force,
        "required_force": challenge.required_force,
        "momentum_cost": cost,
        "simulation_date": simulation_date.isoformat(),
        "growth_qualified": growth_qualified,
        "prior_growth_event_id": str(existing_daily_growth) if existing_daily_growth else None,
    }
    growth = (
        {
            "agent_id": str(performer_agent_id),
            "previous_value": previous,
            "gained_value": gain,
            "new_value": previous + gain,
        }
        if gain
        else None
    )
    result = {
        "id": str(run_id),
        **inputs,
        **measured,
        "challenge_name": challenge.name,
        "event_id": str(event_id),
        "growth": growth,
        "growth_status": growth_status,
        "completed_at": now.isoformat(),
        "momentum_before": sect.momentum_current,
        "momentum_after": sect.momentum_current - cost,
    }
    context = {"system": "physical_challenge", **result}
    session.add(
        EventORM(
            id=event_id,
            sect_id=sect_id,
            event_type=EventType.TRAINING,
            severity=0.25,
            occurred_at=now,
            simulation_date=simulation_date,
            stream_id=sect_id,
            context=context,
            participants=[
                EventParticipantORM(
                    event_id=event_id,
                    agent_id=performer_agent_id,
                    role=EventParticipantRole.INITIATOR,
                )
            ],
        )
    )
    await session.flush()
    if gain:
        if state is None:
            session.add(
                AgentAttributeStateORM(
                    agent_id=performer_agent_id,
                    attribute_key=ATTRIBUTE_STRENGTH,
                    current_value=gain,
                )
            )
        else:
            state.current_value = previous + gain
        session.add(
            AgentAttributeGrowthORM(
                agent_id=performer_agent_id,
                attribute_key=ATTRIBUTE_STRENGTH,
                source_event_id=event_id,
                source_action_id=None,
                previous_value=previous,
                gained_value=gain,
                new_value=previous + gain,
                ruleset_version=PHYSICAL_CHALLENGE_RULESET,
                source_occurred_at=now,
            )
        )
    sect.momentum_current -= cost
    sect.momentum_last_updated = now
    store = PostgresEventStore(lambda: session, outbox=EventOutbox(lambda: session))
    await store.append_many_in_session(
        session,
        [
            PhysicalChallengeResolvedEvent(
                meta=EventMetadata(
                    event_id=event_id,
                    stream_id=sect_id,
                    actor_id=performer_agent_id,
                    sect_id=sect_id,
                    occurred_at=now,
                    simulation_date=simulation_date,
                    correlation_id=run_id,
                ),
                payload=context,
            )
        ],
    )
    session.add(
        PhysicalChallengeRunORM(
            id=run_id,
            player_id=player_id,
            sect_id=sect_id,
            performer_agent_id=performer_agent_id,
            event_id=event_id,
            idempotency_key=key,
            request_hash=request_hash,
            input_snapshot=inputs,
            result=result,
            completed_at=now,
        )
    )
    await session.flush()
    return result
