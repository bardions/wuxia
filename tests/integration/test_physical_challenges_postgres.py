"""Real migrated PostgreSQL challenge API, atomicity and replay acceptance."""

import asyncio
import os
import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from test_historical_sites_postgres import _committed_run, _sect
from test_survival_retreat_postgres import _client

from wuxia.application.physical_challenge_service import complete_physical_challenge
from wuxia.core.config import settings
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.event_sourcing.events import EventMetadata, PhysicalChallengeResolvedEvent
from wuxia.domain.events.models import EventType
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.physical_challenges import PhysicalChallengeRunORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


async def _setup(session, monkeypatch, strength=None):
    monkeypatch.setattr(settings, "physical_challenges_enabled", True)
    sect = await _sect(session)
    sect.momentum_current = 100
    agent = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="Physical performer",
        cultivation_stage=CultivationStage.CORE_FORMATION,
        qi_affinity=0.5,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=datetime.now(UTC),
    )
    session.add(agent)
    session.add(
        EventORM(
            id=uuid.uuid4(),
            sect_id=sect.id,
            event_type=EventType.RITUAL,
            severity=0.2,
            occurred_at=datetime.now(UTC),
            simulation_date=date(2026, 12, 29),
            context={"system": "founding_era", "resolution_mode": "founding_scene"},
        )
    )
    await session.flush()
    if strength is not None:
        session.add(
            AgentAttributeStateORM(
                agent_id=agent.id,
                attribute_key="strength",
                current_value=strength,
            )
        )
        await session.flush()
    return sect, agent


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "strength,challenge,outcome",
    [
        (None, "weighted_form_foundation", "success"),
        (19, "weighted_form_advanced", "failure"),
        (20, "weighted_form_advanced", "success"),
        (100, "weighted_form_advanced", "success"),
    ],
)
async def test_api_result_atomic_provenance_cap_replay_and_flag_off(
    sprint23_migrated_postgres_session,
    monkeypatch,
    strength,
    challenge,
    outcome,
):
    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch, strength)
    path = f"/api/v1/sects/{sect.id}/physical-challenges"
    body = {"challenge_id": challenge, "performer_agent_id": str(agent.id)}
    headers = {"Idempotency-Key": uuid.uuid4().hex}
    async with _client(session, sect) as client:
        response = await client.post(path, json=body, headers=headers)
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["outcome"] == outcome
        assert result["strength_snapshot"] == (strength or 0)
        assert result["momentum_after"] == 70
        assert result["growth_qualified"] is True
        assert result["prior_growth_event_id"] is None
        assert (result["growth"] is not None) == (outcome == "success" and strength != 100)
        assert result["growth_status"] == (
            "challenge_failed"
            if outcome == "failure"
            else "attribute_cap"
            if strength == 100
            else "earned"
        )
        event_id = uuid.UUID(result["event_id"])
        event = await session.get(EventORM, event_id)
        canonical = await session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == event_id)
        )
        assert canonical.kind == "training.physical_challenge.resolved"
        assert canonical.payload == event.context == {"system": "physical_challenge", **result}
        assert canonical.actor_id == agent.id
        replay_event = PhysicalChallengeResolvedEvent(
            meta=EventMetadata(
                event_id=event_id,
                stream_id=sect.id,
                actor_id=agent.id,
                sect_id=sect.id,
                occurred_at=datetime.fromisoformat(result["completed_at"]),
                simulation_date=date.fromisoformat(result["simulation_date"]),
                correlation_id=uuid.UUID(result["id"]),
            ),
            payload=canonical.payload,
        )
        store = PostgresEventStore(lambda: session, outbox=EventOutbox(lambda: session))
        await store.append_many_in_session(session, [replay_event])
        assert (
            await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(
                    EventOutboxORM.event_id == event_id,
                )
            )
            == 1
        )
        monkeypatch.setattr(settings, "physical_challenges_enabled", False)
        assert (await client.post(path, json=body, headers=headers)).json() == result
        assert sect.momentum_current == 70
        assert (
            await client.post(
                path, json={**body, "performer_agent_id": str(uuid.uuid4())}, headers=headers
            )
        ).status_code == 409
        assert (
            await client.post(path, json=body, headers={"Idempotency-Key": uuid.uuid4().hex})
        ).status_code == 404
        read = await client.get(path)
        assert read.headers["cache-control"] == "private, no-store"
        assert read.json()["recent_results"] == [result]
        assert read.json()["challenges"] == []
        development = await client.get(f"/api/v1/agents/{agent.id}/development")
        assert development.status_code == 200, development.text
        assert development.headers["cache-control"] == "private, no-store"
        strength_read = development.json()["strength"]
        if result["growth"] is not None:
            assert strength_read["status"] == "available"
            assert strength_read["value"] == result["growth"]["new_value"]
            assert strength_read["recent_changes"][0]["source_event_id"] == str(event_id)
            assert strength_read["recent_changes"][0]["ruleset_version"] == (
                result["ruleset_version"]
            )
        else:
            assert strength_read["status"] == "not_started"
            assert strength_read["value"] is None
        assert development.json()["perception"]["status"] == "not_started"
        if result["growth"] is not None:
            canonical.actor_id = uuid.uuid4()
            await session.flush()
            invalid = await client.get(f"/api/v1/agents/{agent.id}/development")
            assert invalid.status_code == 500, invalid.text
            assert invalid.json()["error"]["code"] == "AGENT_DEVELOPMENT_SOURCE_INCONSISTENT"


@pytest.mark.asyncio
async def test_invalid_performer_challenge_cost_and_client_thresholds(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch)
    foreign, outsider = await _setup(session, monkeypatch)
    path = f"/api/v1/sects/{sect.id}/physical-challenges"
    body = {"challenge_id": "weighted_form_foundation", "performer_agent_id": str(agent.id)}
    async with _client(session, sect) as client:

        async def attempt(payload, target=path):
            return await client.post(
                target, json=payload, headers={"Idempotency-Key": uuid.uuid4().hex}
            )

        assert (await attempt({**body, "required_force": 0})).status_code == 422
        assert (await attempt({**body, "challenge_id": "invented"})).status_code == 404
        assert (await attempt({**body, "performer_agent_id": str(outsider.id)})).status_code == 403
        assert (await attempt(body, path.replace(str(sect.id), str(foreign.id)))).status_code in {
            403,
            404,
        }
        sect.momentum_current = 29
        await session.flush()
        assert (await attempt(body)).status_code == 409
        assert await session.scalar(select(func.count()).select_from(PhysicalChallengeRunORM)) == 0


@pytest.mark.asyncio
async def test_strength_growth_is_limited_per_performer_and_simulation_date(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    from wuxia.core.api_errors import ApiError

    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch)
    observer = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="Passive observer",
        cultivation_stage=agent.cultivation_stage,
        qi_affinity=0.5,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=datetime.now(UTC),
    )
    session.add(observer)
    await session.flush()
    first_key = uuid.uuid4().hex
    first = await complete_physical_challenge(
        session,
        player_id=sect.player_id,
        sect_id=sect.id,
        performer_agent_id=agent.id,
        challenge_id="weighted_form_foundation",
        idempotency_key=first_key,
    )
    with pytest.raises(ApiError) as repeated:
        await complete_physical_challenge(
            session,
            player_id=sect.player_id,
            sect_id=sect.id,
            performer_agent_id=agent.id,
            challenge_id="weighted_form_foundation",
            idempotency_key=uuid.uuid4().hex,
        )
    assert repeated.value.code == "PHYSICAL_CHALLENGE_GROWTH_ALREADY_EARNED"
    assert "No Momentum was charged." in repeated.value.message
    assert sect.momentum_current == 70
    assert first["growth_status"] == "earned"
    assert (await session.get(AgentAttributeStateORM, (agent.id, "strength"))).current_value == 1
    assert (
        await session.scalar(
            select(func.count())
            .select_from(AgentAttributeGrowthORM)
            .where(
                AgentAttributeGrowthORM.agent_id == agent.id,
            )
        )
        == 1
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(PhysicalChallengeRunORM)
            .where(PhysicalChallengeRunORM.sect_id == sect.id)
        )
        == 1
    )
    assert await session.get(AgentAttributeStateORM, (agent.id, "endurance")) is None
    assert await session.get(AgentAttributeStateORM, (observer.id, "strength")) is None
    await _committed_run(session, sect.id, date(2026, 12, 30))
    replay = await complete_physical_challenge(
        session,
        player_id=sect.player_id,
        sect_id=sect.id,
        performer_agent_id=agent.id,
        challenge_id="weighted_form_foundation",
        idempotency_key=first_key,
    )
    assert replay == first
    assert sect.momentum_current == 70
    next_date = await complete_physical_challenge(
        session,
        player_id=sect.player_id,
        sect_id=sect.id,
        performer_agent_id=agent.id,
        challenge_id="weighted_form_foundation",
        idempotency_key=uuid.uuid4().hex,
    )
    assert next_date["ruleset_version"] == "physical_weighted_form_v3"
    assert next_date["growth_status"] == "earned"
    assert next_date["growth_qualified"] is True
    assert next_date["prior_growth_event_id"] is None
    assert next_date["simulation_date"] == "2026-12-30"
    assert sect.momentum_current == 40
    assert (await session.get(AgentAttributeStateORM, (agent.id, "strength"))).current_value == 2


@pytest.mark.asyncio
async def test_daily_limit_applies_across_challenges_but_not_other_performers(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    from wuxia.core.api_errors import ApiError

    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch, strength=20)
    other = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="Other performer",
        cultivation_stage=agent.cultivation_stage,
        qi_affinity=0.5,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=datetime.now(UTC),
    )
    session.add(other)
    await session.flush()

    async def attempt(performer, challenge):
        return await complete_physical_challenge(
            session,
            player_id=sect.player_id,
            sect_id=sect.id,
            performer_agent_id=performer.id,
            challenge_id=challenge,
            idempotency_key=uuid.uuid4().hex,
        )

    advanced = await attempt(agent, "weighted_form_advanced")
    with pytest.raises(ApiError) as foundation:
        await attempt(agent, "weighted_form_foundation")
    independent = await attempt(other, "weighted_form_foundation")
    assert advanced["growth_status"] == independent["growth_status"] == "earned"
    assert foundation.value.code == "PHYSICAL_CHALLENGE_GROWTH_ALREADY_EARNED"
    assert "No Momentum was charged." in foundation.value.message
    assert independent["prior_growth_event_id"] is None
    assert (await session.get(AgentAttributeStateORM, (agent.id, "strength"))).current_value == 21
    assert (await session.get(AgentAttributeStateORM, (other.id, "strength"))).current_value == 1
    assert sect.momentum_current == 40


@pytest.mark.asyncio
async def test_failed_attempt_does_not_consume_daily_growth_qualification(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    from wuxia.core.api_errors import ApiError

    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch, strength=19)
    failed = await complete_physical_challenge(
        session,
        player_id=sect.player_id,
        sect_id=sect.id,
        performer_agent_id=agent.id,
        challenge_id="weighted_form_advanced",
        idempotency_key=uuid.uuid4().hex,
    )
    with pytest.raises(ApiError) as duplicate_failure:
        await complete_physical_challenge(
            session,
            player_id=sect.player_id,
            sect_id=sect.id,
            performer_agent_id=agent.id,
            challenge_id="weighted_form_advanced",
            idempotency_key=uuid.uuid4().hex,
        )
    assert duplicate_failure.value.code == "PHYSICAL_CHALLENGE_ALREADY_ATTEMPTED"
    succeeded = await complete_physical_challenge(
        session,
        player_id=sect.player_id,
        sect_id=sect.id,
        performer_agent_id=agent.id,
        challenge_id="weighted_form_foundation",
        idempotency_key=uuid.uuid4().hex,
    )
    assert failed["growth_status"] == "challenge_failed"
    assert failed["growth"] is None
    assert succeeded["growth_status"] == "earned"
    assert succeeded["growth_qualified"] is True
    assert succeeded["prior_growth_event_id"] is None
    assert (await session.get(AgentAttributeStateORM, (agent.id, "strength"))).current_value == 20
    assert sect.momentum_current == 40


@pytest.mark.asyncio
async def test_success_at_strength_cap_blocks_more_paid_attempts_for_that_date(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    from wuxia.core.api_errors import ApiError

    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch, strength=100)
    capped = await complete_physical_challenge(
        session,
        player_id=sect.player_id,
        sect_id=sect.id,
        performer_agent_id=agent.id,
        challenge_id="weighted_form_advanced",
        idempotency_key=uuid.uuid4().hex,
    )
    assert capped["growth_status"] == "attribute_cap"
    with pytest.raises(ApiError) as blocked:
        await complete_physical_challenge(
            session,
            player_id=sect.player_id,
            sect_id=sect.id,
            performer_agent_id=agent.id,
            challenge_id="weighted_form_foundation",
            idempotency_key=uuid.uuid4().hex,
        )
    assert blocked.value.code == "PHYSICAL_CHALLENGE_SUCCESS_ALREADY_RECORDED"
    assert (await session.get(SectORM, sect.id)).momentum_current == 70
    assert await session.scalar(select(func.count()).select_from(PhysicalChallengeRunORM)) == 1


@pytest.mark.asyncio
async def test_v2_capped_success_blocks_v3_without_charging_or_rewriting_legacy(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    from wuxia.core.api_errors import ApiError

    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch, strength=100)
    key = uuid.uuid4().hex
    with monkeypatch.context() as legacy_rules:
        legacy_rules.setattr(
            "wuxia.application.physical_challenge_service.PHYSICAL_CHALLENGE_RULESET",
            "physical_weighted_form_v2",
        )
        legacy = await complete_physical_challenge(
            session,
            player_id=sect.player_id,
            sect_id=sect.id,
            performer_agent_id=agent.id,
            challenge_id="weighted_form_advanced",
            idempotency_key=key,
        )
    assert legacy["growth"] is None
    assert legacy["growth_status"] == "attribute_cap"
    receipt = await session.get(PhysicalChallengeRunORM, uuid.UUID(legacy["id"]))
    legacy_snapshot = dict(receipt.input_snapshot)
    legacy_result = dict(receipt.result)
    with pytest.raises(ApiError) as blocked:
        await complete_physical_challenge(
            session,
            player_id=sect.player_id,
            sect_id=sect.id,
            performer_agent_id=agent.id,
            challenge_id="weighted_form_foundation",
            idempotency_key=uuid.uuid4().hex,
        )
    assert blocked.value.code == "PHYSICAL_CHALLENGE_SUCCESS_ALREADY_RECORDED"
    assert "No Momentum was charged." in blocked.value.message
    assert sect.momentum_current == 70
    assert receipt.input_snapshot == legacy_snapshot
    assert receipt.result == legacy_result
    assert await session.scalar(select(func.count()).select_from(PhysicalChallengeRunORM)) == 1


@pytest.mark.asyncio
async def test_legacy_award_counts_towards_daily_limit_and_replays_without_rewriting(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    from wuxia.core.api_errors import ApiError

    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch, strength=20)
    key = uuid.uuid4().hex
    with monkeypatch.context() as legacy_rules:
        legacy_rules.setattr(
            "wuxia.application.physical_challenge_service.PHYSICAL_CHALLENGE_RULESET",
            "physical_weighted_form_v1",
        )
        result = await complete_physical_challenge(
            session,
            player_id=sect.player_id,
            sect_id=sect.id,
            performer_agent_id=agent.id,
            challenge_id="weighted_form_advanced",
            idempotency_key=key,
        )
    v2_fields = {"growth_qualified", "prior_growth_event_id", "growth_status"}
    legacy = {name: value for name, value in result.items() if name not in v2_fields}
    receipt = await session.get(PhysicalChallengeRunORM, uuid.UUID(result["id"]))
    receipt.result = legacy
    receipt.input_snapshot = {
        name: value for name, value in receipt.input_snapshot.items() if name not in v2_fields
    }
    event = await session.get(EventORM, uuid.UUID(result["event_id"]))
    event.context = {"system": "physical_challenge", **legacy}
    canonical = await session.scalar(
        select(WorldEventORM).where(WorldEventORM.event_id == event.id)
    )
    canonical.payload = event.context
    await session.flush()
    monkeypatch.setattr(settings, "physical_challenges_enabled", False)
    path = f"/api/v1/sects/{sect.id}/physical-challenges"
    async with _client(session, sect) as client:
        replay = await client.post(
            path,
            json={"challenge_id": "weighted_form_advanced", "performer_agent_id": str(agent.id)},
            headers={"Idempotency-Key": key},
        )
        assert replay.status_code == 200, replay.text
        assert replay.json() == legacy
        assert (await client.get(path)).json()["recent_results"] == [legacy]
        development = await client.get(f"/api/v1/agents/{agent.id}/development")
        assert development.status_code == 200, development.text
        assert development.json()["strength"]["value"] == 21
        assert development.json()["strength"]["recent_changes"][0]["ruleset_version"] == (
            "physical_weighted_form_v1"
        )
    monkeypatch.setattr(settings, "physical_challenges_enabled", True)
    with pytest.raises(ApiError) as blocked:
        await complete_physical_challenge(
            session,
            player_id=sect.player_id,
            sect_id=sect.id,
            performer_agent_id=agent.id,
            challenge_id="weighted_form_foundation",
            idempotency_key=uuid.uuid4().hex,
        )
    assert blocked.value.code == "PHYSICAL_CHALLENGE_GROWTH_ALREADY_EARNED"
    assert "No Momentum was charged." in blocked.value.message
    assert receipt.result == legacy
    assert sect.momentum_current == 70
    assert (await session.get(AgentAttributeStateORM, (agent.id, "strength"))).current_value == 21


@pytest.mark.asyncio
async def test_missing_canonical_date_rejects_without_cost_or_growth(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    from wuxia.core.api_errors import ApiError

    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch)
    await session.execute(delete(EventORM).where(EventORM.sect_id == sect.id))
    with pytest.raises(ApiError) as error:
        await complete_physical_challenge(
            session,
            player_id=sect.player_id,
            sect_id=sect.id,
            performer_agent_id=agent.id,
            challenge_id="weighted_form_foundation",
            idempotency_key=uuid.uuid4().hex,
        )
    assert error.value.code == "SIMULATION_ANCHOR_UNAVAILABLE"
    assert sect.momentum_current == 100
    assert await session.get(AgentAttributeStateORM, (agent.id, "strength")) is None


@pytest.mark.asyncio
async def test_migration_reexecution_preserves_paid_receipt_and_attribute_state(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    import importlib.util

    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import text

    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch)
    result = await complete_physical_challenge(
        session,
        player_id=sect.player_id,
        sect_id=sect.id,
        performer_agent_id=agent.id,
        challenge_id="weighted_form_foundation",
        idempotency_key=uuid.uuid4().hex,
    )
    spec = importlib.util.spec_from_file_location(
        "s26_upgrade",
        "alembic/versions/2026_12_29_0063_physical_challenges.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def upgrade(connection):
        with Operations.context(MigrationContext.configure(connection)):
            module.upgrade()

    connection = await session.connection()
    await connection.run_sync(upgrade)
    await connection.run_sync(upgrade)
    receipt = await session.get(PhysicalChallengeRunORM, uuid.UUID(result["id"]))
    assert receipt.result == result
    assert (await session.get(AgentAttributeStateORM, (agent.id, "strength"))).current_value == 1
    actual = set(
        (
            await session.scalars(
                text(
                    "SELECT conname FROM pg_constraint "
                    "WHERE conrelid = 'physical_challenge_runs'::regclass"
                )
            )
        ).all()
    )
    assert actual == {
        constraint.name for constraint in PhysicalChallengeRunORM.__table__.constraints
    }


@pytest.mark.asyncio
async def test_outbox_failure_rolls_back_result_cost_and_growth(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    session = sprint23_migrated_postgres_session
    sect, agent = await _setup(session, monkeypatch)
    sect_id, player_id, agent_id = sect.id, sect.player_id, agent.id
    key = uuid.uuid4().hex

    async def fail(*args, **kwargs):
        raise RuntimeError("Injected outbox failure")

    with monkeypatch.context() as outbox_failure:
        outbox_failure.setattr(EventOutbox, "enqueue", fail)
        with pytest.raises(RuntimeError, match="Injected outbox failure"):
            async with session.begin_nested():
                await complete_physical_challenge(
                    session,
                    player_id=player_id,
                    sect_id=sect_id,
                    performer_agent_id=agent_id,
                    challenge_id="weighted_form_foundation",
                    idempotency_key=key,
                )
    assert (await session.get(SectORM, sect_id)).momentum_current == 100
    assert await session.get(AgentAttributeStateORM, (agent_id, "strength")) is None
    assert await session.scalar(select(func.count()).select_from(PhysicalChallengeRunORM)) == 0
    assert (
        await session.scalar(
            select(func.count())
            .select_from(AgentAttributeGrowthORM)
            .where(AgentAttributeGrowthORM.agent_id == agent_id)
        )
        == 0
    )
    assert (
        await session.scalar(
            select(func.count()).select_from(WorldEventORM).where(WorldEventORM.sect_id == sect_id)
        )
        == 0
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(EventORM)
            .where(
                EventORM.sect_id == sect_id,
                EventORM.context["system"].as_string() == "physical_challenge",
            )
        )
        == 0
    )
    retried = await complete_physical_challenge(
        session,
        player_id=player_id,
        sect_id=sect_id,
        performer_agent_id=agent_id,
        challenge_id="weighted_form_foundation",
        idempotency_key=key,
    )
    assert retried["growth_status"] == "earned"
    assert retried["growth_qualified"] is True
    assert (await session.get(SectORM, sect_id)).momentum_current == 70
    assert (await session.get(AgentAttributeStateORM, (agent_id, "strength"))).current_value == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("same_key", [True, False])
async def test_concurrent_resolution_serializes_cost_and_growth(
    sprint23_migrated_postgres_session,
    monkeypatch,
    same_key,
):
    from wuxia.core.api_errors import ApiError

    engine = create_async_engine(os.environ["POSTGRES_INTEGRATION_URL"])
    factory = async_sessionmaker(engine, expire_on_commit=False)
    sect_id = player_id = None
    try:
        async with factory() as setup:
            sect, agent = await _setup(setup, monkeypatch, strength=20)
            sect_id, player_id, agent_id = sect.id, sect.player_id, agent.id
            await setup.commit()
        key = uuid.uuid4().hex

        async def respond(response_key, challenge):
            async with factory.begin() as writer:
                return await complete_physical_challenge(
                    writer,
                    player_id=player_id,
                    sect_id=sect_id,
                    performer_agent_id=agent_id,
                    challenge_id=challenge,
                    idempotency_key=response_key,
                )

        results = await asyncio.wait_for(
            asyncio.gather(
                respond(
                    key,
                    "weighted_form_foundation" if same_key else "weighted_form_advanced",
                ),
                respond(key if same_key else uuid.uuid4().hex, "weighted_form_foundation"),
                return_exceptions=True,
            ),
            timeout=15,
        )
        committed_results = [result for result in results if isinstance(result, dict)]
        if same_key:
            assert results[0] == results[1]
        else:
            blocked_results = [result for result in results if isinstance(result, ApiError)]
            assert len(committed_results) == len(blocked_results) == 1
            assert blocked_results[0].code == "PHYSICAL_CHALLENGE_GROWTH_ALREADY_EARNED"
            assert "No Momentum was charged." in blocked_results[0].message
        async with factory() as verify:
            expected = 1
            assert (await verify.get(SectORM, sect_id)).momentum_current == 100 - 30 * expected
            assert (
                await verify.get(AgentAttributeStateORM, (agent_id, "strength"))
            ).current_value == 21
            assert (
                await verify.scalar(
                    select(func.count())
                    .select_from(AgentAttributeGrowthORM)
                    .where(AgentAttributeGrowthORM.agent_id == agent_id)
                )
                == 1
            )
            assert (
                await verify.scalar(
                    select(func.count())
                    .select_from(PhysicalChallengeRunORM)
                    .where(
                        PhysicalChallengeRunORM.sect_id == sect_id,
                    )
                )
                == expected
            )
            event_ids = {uuid.UUID(result["event_id"]) for result in committed_results}
            assert (
                await verify.scalar(
                    select(func.count())
                    .select_from(EventOutboxORM)
                    .where(EventOutboxORM.event_id.in_(event_ids))
                )
                == expected
            )
            assert (
                await verify.scalar(
                    select(func.count())
                    .select_from(WorldEventORM)
                    .where(WorldEventORM.event_id.in_(event_ids))
                )
                == expected
            )
    finally:
        if sect_id is not None:
            async with factory.begin() as cleanup:
                event_ids = select(EventORM.id).where(EventORM.sect_id == sect_id)
                await cleanup.execute(
                    delete(PhysicalChallengeRunORM).where(
                        PhysicalChallengeRunORM.sect_id == sect_id
                    )
                )
                await cleanup.execute(
                    delete(AgentAttributeGrowthORM).where(
                        AgentAttributeGrowthORM.agent_id == agent_id
                    )
                )
                await cleanup.execute(
                    delete(EventOutboxORM).where(EventOutboxORM.event_id.in_(event_ids))
                )
                await cleanup.execute(delete(WorldEventORM).where(WorldEventORM.sect_id == sect_id))
                await cleanup.execute(delete(EventORM).where(EventORM.sect_id == sect_id))
                await cleanup.execute(delete(AgentORM).where(AgentORM.id == agent_id))
                await cleanup.execute(delete(SectORM).where(SectORM.id == sect_id))
                await cleanup.execute(delete(PlayerORM).where(PlayerORM.id == player_id))
        await engine.dispose()
