"""Migrated PostgreSQL: explicit hazard command -> normal API -> worker -> response."""

from __future__ import annotations

import asyncio
import os
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Annotated

import pytest
from fastapi import Depends
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from test_historical_sites_postgres import _authored_route_case, _sect

from wuxia.api import dependencies
from wuxia.application.auth_service import AuthService, Principal
from wuxia.application.expedition_resolution_service import ExpeditionResolutionService
from wuxia.application.exploration_route_traversal_service import resolve_due_route_traversals
from wuxia.application.site_origin_producer import SiteOriginEventProducer
from wuxia.application.survival_retreat_service import survival_development_projection
from wuxia.core.config import settings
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
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.survival_retreat import (
    SurvivalExposureORM,
    SurvivalResponseORM,
    SurvivalSuccessORM,
)
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.main import app


@asynccontextmanager
async def _client(session, sect):
    principal = Principal(
        user_id=uuid.uuid4(), player_id=sect.player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
    )
    app.dependency_overrides[dependencies.get_current_principal] = lambda: principal
    app.dependency_overrides[dependencies.get_session] = lambda: session
    app.dependency_overrides[dependencies.get_auth_service] = lambda: AuthService(session)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def _flags(monkeypatch, enabled=True):
    for name in (
        "alpha_history_layer_enabled",
        "exploration_route_traversal_enabled",
        "perception_detection_enabled",
        "survival_retreat_enabled",
    ):
        monkeypatch.setattr(settings, name, enabled)


async def _setup(session, monkeypatch, survival=50, difficulty=50):
    _flags(monkeypatch)
    sect, agent, route = await _authored_route_case(session)
    source = await SiteOriginEventProducer(session).record_site_hazard(
        actor_id=sect.player_id,
        sect_id=sect.id,
        site_id=route.site_id,
        idempotency_key=uuid.uuid4().hex,
        active=True,
        perception_difficulty=50,
        retreat_difficulty=difficulty,
        occurred_at=datetime.now(UTC),
    )
    session.add(
        AgentAttributeStateORM(agent_id=agent.id, attribute_key="perception", current_value=50)
    )
    if survival is not None:
        session.add(
            AgentAttributeStateORM(
                agent_id=agent.id, attribute_key="survival", current_value=survival
            )
        )
    await session.flush()
    return sect, agent, route, source


async def _submit_and_expose(session, client, sect, agent, route, *, detect=True):
    route_path = f"/api/v1/sects/{sect.id}/historical-sites/{route.site_id}/routes"
    authored = await client.post(route_path, json={"detection_kind": "hazard"})
    assert authored.status_code == 201, authored.text
    body = {
        "leader_agent_id": str(agent.id),
        "member_agent_ids": [str(agent.id)],
        "strategy": "grouped",
        "route_id": str(route.id),
    }
    if detect:
        body["detector_agent_id"] = str(agent.id)
    path = f"/api/v1/sects/{sect.id}/historical-sites/{route.site_id}/expeditions"
    headers = {"Idempotency-Key": uuid.uuid4().hex}
    receipt = await client.post(path, json=body, headers=headers)
    assert receipt.status_code == 202, receipt.text
    submission = await session.get(ExpeditionSubmissionORM, uuid.UUID(receipt.json()["id"]))
    assert (
        await resolve_due_route_traversals(session, now=submission.traversal_expected_return_at)
        == 1
    )
    return submission, path, body, headers


def _response_path(sect, submission):
    exposure = submission.traversal_result["survival_exposure"]
    return (
        f"/api/v1/sects/{sect.id}/expedition-submissions/{submission.id}"
        f"/exposures/{exposure['id']}/safe-retreat"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "survival,difficulty,outcome",
    [(49, 50, "failure"), (50, 50, "success"), (100, 50, "success"), (None, 0, "success")],
)
async def test_command_api_worker_retreat_boundary_and_flag_off_drain(
    sprint23_migrated_postgres_session: AsyncSession,
    monkeypatch,
    survival,
    difficulty,
    outcome,
):
    session = sprint23_migrated_postgres_session
    sect, agent, route, source = await _setup(session, monkeypatch, survival, difficulty)
    async with _client(session, sect) as client:
        submission, _, _, _ = await _submit_and_expose(session, client, sect, agent, route)
        assert submission.traversal_status == "awaiting_response"
        assert "retreat_difficulty" not in route.detection_fact["source_facts"]
        assert submission.traversal_completed_at is None
        assert submission.traversal_result["exploration_growth"] == []
        assert await session.get(AgentRouteFamiliarityORM, (agent.id, route.id)) is None
        exposure = await session.get(
            SurvivalExposureORM, uuid.UUID(submission.traversal_result["survival_exposure"]["id"])
        )
        assert exposure.input_snapshot["preparation"] == 0
        assert exposure.input_snapshot["preparation_provenance"] == "missing_producer"
        assert exposure.hazard_source_event_id == source
        assert submission.traversal_result["detection"]["status"] == "detected"
        state = await session.get(AgentAttributeStateORM, (agent.id, "survival"))
        if state:
            state.current_value = 100 if survival == 49 else 0 if survival == 50 else survival
        await session.flush()
        _flags(monkeypatch, False)
        headers = {"Idempotency-Key": uuid.uuid4().hex}
        path = _response_path(sect, submission)
        response = await client.post(
            path, json={"responder_agent_id": str(agent.id)}, headers=headers
        )
        assert response.status_code == 200, response.text
        assert response.headers["cache-control"] == "private, no-store"
        result = response.json()
        assert result["outcome"] == outcome
        assert result["survival_snapshot"] == (survival or 0)
        if outcome == "failure" or survival == 100:
            assert result["survival_growth"] is None
        else:
            assert result["survival_growth"]["gained_value"] == 1
        assert (
            await client.post(path, json={"responder_agent_id": str(agent.id)}, headers=headers)
        ).json() == result
        conflict = await client.post(
            path,
            json={"responder_agent_id": str(agent.id)},
            headers={"Idempotency-Key": uuid.uuid4().hex},
        )
        assert conflict.status_code == 409
        assert (
            await resolve_due_route_traversals(
                session, now=submission.traversal_expected_return_at + timedelta(days=30)
            )
            == 0
        )
        assert (
            await ExpeditionResolutionService(session).resolve_pending(
                submission_ids=(submission.id,)
            )
            == 0
        )
        assert submission.resolution_status == "pending"
        assert submission.traversal_status == (
            "withdrawn" if outcome == "success" else "awaiting_response"
        )
        event_id = uuid.UUID(result["event_id"])
        assert await session.get(EventORM, event_id) is not None
        canonical = await session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == event_id)
        )
        assert canonical.kind == "survival.safe_retreat.resolved"
        assert canonical.payload["outcome"] == outcome
        assert (
            await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(EventOutboxORM.event_id == event_id)
            )
            == 1
        )
        assert (
            await session.scalar(
                select(func.count())
                .select_from(SurvivalResponseORM)
                .where(SurvivalResponseORM.exposure_id == exposure.id)
            )
            == 1
        )


@pytest.mark.asyncio
async def test_repeated_hazard_first_responder_success_only(
    sprint23_migrated_postgres_session, monkeypatch
):
    session = sprint23_migrated_postgres_session
    sect, agent, route, source = await _setup(session, monkeypatch)
    detected_event_id = None
    async with _client(session, sect) as client:
        for index in range(2):
            submission, _, _, _ = await _submit_and_expose(
                session, client, sect, agent, route, detect=index == 0
            )
            if index == 0:
                detected_event_id = submission.traversal_event_id
                from wuxia.domain.events.models import EventParticipantRole
                from wuxia.infrastructure.database.orm.events import EventParticipantORM

                detector = await session.scalar(
                    select(EventParticipantORM).where(
                        EventParticipantORM.event_id == submission.traversal_event_id,
                        EventParticipantORM.agent_id == agent.id,
                    )
                )
                assert detector is not None and detector.role == EventParticipantRole.WITNESS
                detected_event = await session.get(EventORM, submission.traversal_event_id)
                assert detected_event.context["outcome"] == "awaiting_response"
                assert detected_event.context["actual_traverser_ids"] == []
                assert detected_event.context["exploration_growth"] == []
            if index == 1:
                assert submission.detector_agent_id is None
                assert submission.traversal_result["detection"] is None
            response = await client.post(
                _response_path(sect, submission),
                json={"responder_agent_id": str(agent.id)},
                headers={"Idempotency-Key": uuid.uuid4().hex},
            )
            assert response.status_code == 200, response.text
            assert response.json()["outcome"] == "success"
            assert (response.json()["survival_growth"] is None) is (index == 1)
        assert (
            await session.get(AgentAttributeStateORM, (agent.id, "survival"))
        ).current_value == 51
        assert detected_event_id is not None
        detector.role = EventParticipantRole.INITIATOR
        await session.flush()
        contradictory = await client.get(f"/api/v1/agents/{agent.id}/development")
        assert contradictory.status_code == 500, contradictory.text
        assert (
            contradictory.json()["error"]["code"] == "AGENT_DEVELOPMENT_SOURCE_INCONSISTENT"
        )
        # Older paused-detection events lack a witness row but retain explicit
        # detector, detection-receipt, and exposure-roster provenance.
        await session.execute(
            delete(EventParticipantORM).where(
                EventParticipantORM.event_id == detected_event_id,
                EventParticipantORM.agent_id == agent.id,
            )
        )
        development = await survival_development_projection(
            session, agent_id=agent.id, sect_id=sect.id
        )
        assert development["status"] == "available" and development["value"] == 51
        assert len(development["recent_changes"]) == 1
        result = await client.get(f"/api/v1/agents/{agent.id}/development")
        assert result.status_code == 200, result.text
        assert result.json()["survival"]["value"] == 51
        assert result.json()["perception"]["value"] == 51
        assert len(result.json()["perception"]["recent_changes"]) == 1
        assert result.json()["exploration"]["status"] == "not_started"
        assert (
            await session.scalar(
                select(func.count())
                .select_from(SurvivalSuccessORM)
                .where(SurvivalSuccessORM.hazard_source_event_id == source)
            )
            == 1
        )


@pytest.mark.asyncio
async def test_retreat_event_outbox_growth_roll_back_together(
    sprint23_migrated_postgres_session, monkeypatch
):
    session = sprint23_migrated_postgres_session
    sect, agent, route, _ = await _setup(session, monkeypatch)
    async with _client(session, sect) as client:
        submission, _, _, _ = await _submit_and_expose(session, client, sect, agent, route)
        original = EventOutbox.enqueue

        async def fail_after_enqueue(self, *args, **kwargs):
            await original(self, *args, **kwargs)
            raise RuntimeError("injected retreat outbox failure")

        monkeypatch.setattr(EventOutbox, "enqueue", fail_after_enqueue)
        with pytest.raises(RuntimeError, match="injected retreat outbox failure"):
            async with session.begin_nested():
                await client.post(
                    _response_path(sect, submission),
                    json={"responder_agent_id": str(agent.id)},
                    headers={"Idempotency-Key": uuid.uuid4().hex},
                )
        await session.refresh(submission)
        assert submission.traversal_status == "awaiting_response"
        assert (
            await session.get(AgentAttributeStateORM, (agent.id, "survival"))
        ).current_value == 50
        assert await session.scalar(select(func.count()).select_from(SurvivalResponseORM)) == 0
        assert (
            await session.scalar(
                select(func.count())
                .select_from(AgentAttributeGrowthORM)
                .where(AgentAttributeGrowthORM.attribute_key == "survival")
            )
            == 0
        )
        event_id = uuid.uuid5(
            uuid.UUID(submission.traversal_result["survival_exposure"]["id"]),
            "safe-retreat-response",
        )
        assert await session.get(EventORM, event_id) is None
        assert (
            await session.scalar(
                select(func.count())
                .select_from(WorldEventORM)
                .where(WorldEventORM.event_id == event_id)
            )
            == 0
        )
        assert (
            await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(EventOutboxORM.event_id == event_id)
            )
            == 0
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("enabled,difficulty", [(True, None), (False, 50), (False, None)])
async def test_missing_difficulty_and_flag_off_preserve_legacy_snapshots(
    sprint23_migrated_postgres_session,
    monkeypatch,
    enabled,
    difficulty,
):
    session = sprint23_migrated_postgres_session
    sect, agent, route, source = await _setup(session, monkeypatch, difficulty=difficulty)
    monkeypatch.setattr(settings, "survival_retreat_enabled", enabled)
    async with _client(session, sect) as client:
        submission, path, body, headers = await _submit_and_expose(
            session, client, sect, agent, route
        )
        assert submission.traversal_status == "completed"
        assert "survival_exposure" not in submission.traversal_result
        if not enabled:
            assert submission.survival_snapshot is None
            assert (
                await session.scalar(
                    select(func.count())
                    .select_from(ExpeditionSubmissionORM)
                    .where(
                        ExpeditionSubmissionORM.id == submission.id,
                        ExpeditionSubmissionORM.survival_snapshot.is_(None),
                    )
                )
                == 1
            )
        if difficulty is None:
            canonical = await session.scalar(
                select(WorldEventORM).where(WorldEventORM.event_id == source)
            )
            assert "retreat_difficulty" not in canonical.payload["site_hazard_facts"]
        before = (await client.post(path, json=body, headers=headers)).json()
        _flags(monkeypatch)
        after = await client.post(path, json=body, headers=headers)
        assert after.status_code == 202 and after.json() == before
        assert await session.get(AgentRouteFamiliarityORM, (agent.id, route.id)) is not None
        assert submission.traversal_result["exploration_growth"][0]["gained_value"] == 1


@pytest.mark.asyncio
async def test_ownership_roster_unknown_private_and_replay_before_new_eligibility(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    session = sprint23_migrated_postgres_session
    sect, agent, route, _ = await _setup(session, monkeypatch)
    foreign = await _sect(session)
    async with _client(session, sect) as client:
        submission, _, _, _ = await _submit_and_expose(session, client, sect, agent, route)
        path = _response_path(sect, submission)
        body = {"responder_agent_id": str(agent.id)}
        unknown = await client.post(
            path.replace(str(submission.id), str(uuid.uuid4())),
            json=body,
            headers={"Idempotency-Key": uuid.uuid4().hex},
        )
        assert unknown.status_code == 404 and "Exposure was not found" in unknown.text
        other_sect = await client.post(
            path.replace(str(sect.id), str(foreign.id)),
            json=body,
            headers={"Idempotency-Key": uuid.uuid4().hex},
        )
        assert other_sect.status_code in {403, 404}
        not_rostered = await client.post(
            path,
            json={"responder_agent_id": str(uuid.uuid4())},
            headers={"Idempotency-Key": uuid.uuid4().hex},
        )
        assert not_rostered.status_code == 403
        agent.sect_id = foreign.id
        await session.flush()
        revoked = await client.post(path, json=body, headers={"Idempotency-Key": uuid.uuid4().hex})
        assert revoked.status_code == 403
        agent.sect_id = sect.id
        await session.flush()
        headers = {"Idempotency-Key": uuid.uuid4().hex}
        result = await client.post(path, json=body, headers=headers)
        assert result.status_code == 200, result.text
        agent.sect_id = foreign.id
        await session.flush()
        _flags(monkeypatch, False)
        replay = await client.post(path, json=body, headers=headers)
        assert replay.status_code == 200 and replay.json() == result.json()


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["exact", "conflict", "two_exposures"])
async def test_concurrent_api_responses_one_committed_receipt(
    sprint23_migrated_postgres_session,
    monkeypatch,
    mode,
):
    # The migrated fixture verifies the approved target; writers use independent connections.
    engine = create_async_engine(os.environ["POSTGRES_INTEGRATION_URL"])
    factory = async_sessionmaker(engine, expire_on_commit=False)
    sect_id = player_id = None
    try:
        async with factory() as setup:
            sect, agent, route, source = await _setup(
                setup, monkeypatch, survival=None, difficulty=0
            )
            sect_id, player_id = sect.id, sect.player_id
            async with _client(setup, sect) as client:
                submission, _, _, _ = await _submit_and_expose(setup, client, sect, agent, route)
                path = _response_path(sect, submission)
                second_path = path
                if mode == "two_exposures":
                    second, _, _, _ = await _submit_and_expose(setup, client, sect, agent, route)
                    second_path = _response_path(sect, second)
            await setup.commit()

        async def sessions():
            async with factory() as writer:
                try:
                    yield writer
                    await writer.commit()
                except Exception:
                    await writer.rollback()
                    raise

        async def auth(session: Annotated[AsyncSession, Depends(dependencies.get_session)]):
            return AuthService(session)

        principal = Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        )
        app.dependency_overrides[dependencies.get_session] = sessions
        app.dependency_overrides[dependencies.get_auth_service] = auth
        app.dependency_overrides[dependencies.get_current_principal] = lambda: principal
        key = uuid.uuid4().hex
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:

            async def respond(response_path, response_key):
                return await client.post(
                    response_path,
                    json={"responder_agent_id": str(agent.id)},
                    headers={"Idempotency-Key": response_key},
                )

            responses = await asyncio.wait_for(
                asyncio.gather(
                    respond(path, key),
                    respond(second_path, key if mode == "exact" else uuid.uuid4().hex),
                ),
                timeout=15,
            )
        assert sorted(row.status_code for row in responses) == (
            [200, 409] if mode == "conflict" else [200, 200]
        )
        if mode == "exact":
            assert responses[0].json() == responses[1].json()
        async with factory() as verify:
            exposure_id = uuid.UUID(submission.traversal_result["survival_exposure"]["id"])
            assert await verify.get(SurvivalResponseORM, exposure_id) is not None
            assert (
                await verify.get(AgentAttributeStateORM, (agent.id, "survival"))
            ).current_value == 1
            assert (
                await verify.scalar(
                    select(func.count())
                    .select_from(AgentAttributeGrowthORM)
                    .where(
                        AgentAttributeGrowthORM.agent_id == agent.id,
                        AgentAttributeGrowthORM.attribute_key == "survival",
                    )
                )
                == 1
            )
    finally:
        app.dependency_overrides.clear()
        if sect_id is not None:
            async with factory() as cleanup:
                agent_ids = select(AgentORM.id).where(AgentORM.sect_id == sect_id)
                exposure_ids = select(SurvivalExposureORM.id).where(
                    SurvivalExposureORM.sect_id == sect_id
                )
                event_ids = select(EventORM.id).where(EventORM.sect_id == sect_id)
                await cleanup.execute(
                    delete(SurvivalResponseORM).where(
                        SurvivalResponseORM.exposure_id.in_(exposure_ids)
                    )
                )
                await cleanup.execute(
                    delete(SurvivalSuccessORM).where(
                        SurvivalSuccessORM.responder_agent_id.in_(agent_ids)
                    )
                )
                await cleanup.execute(
                    delete(SurvivalExposureORM).where(SurvivalExposureORM.sect_id == sect_id)
                )
                await cleanup.execute(
                    delete(ExpeditionSubmissionORM).where(
                        ExpeditionSubmissionORM.sect_id == sect_id
                    )
                )
                await cleanup.execute(
                    delete(AgentAttributeGrowthORM).where(
                        AgentAttributeGrowthORM.agent_id.in_(agent_ids)
                    )
                )
                await cleanup.execute(
                    delete(AgentRouteFamiliarityORM).where(
                        AgentRouteFamiliarityORM.agent_id.in_(agent_ids)
                    )
                )
                await cleanup.execute(
                    delete(RouteDetectionRecordORM).where(
                        RouteDetectionRecordORM.detector_agent_id.in_(agent_ids)
                    )
                )
                await cleanup.execute(
                    delete(EventOutboxORM).where(
                        EventOutboxORM.event_id.in_(
                            select(WorldEventORM.event_id).where(WorldEventORM.sect_id == sect_id)
                        )
                    )
                )
                await cleanup.execute(delete(WorldEventORM).where(WorldEventORM.sect_id == sect_id))
                await cleanup.execute(
                    delete(EventParticipantORM).where(EventParticipantORM.event_id.in_(event_ids))
                )
                await cleanup.execute(delete(EventORM).where(EventORM.sect_id == sect_id))
                await cleanup.execute(
                    delete(ExplorationRouteORM).where(ExplorationRouteORM.sect_id == sect_id)
                )
                await cleanup.execute(
                    delete(HistoricalSiteORM).where(HistoricalSiteORM.origin_sect_id == sect_id)
                )
                await cleanup.execute(delete(AgentORM).where(AgentORM.sect_id == sect_id))
                await cleanup.execute(delete(SectORM).where(SectORM.id == sect_id))
                await cleanup.execute(delete(PlayerORM).where(PlayerORM.id == player_id))
                await cleanup.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_explicit_responder_not_detector_other_roster_never_gains(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    session = sprint23_migrated_postgres_session
    sect, detector, route, _ = await _setup(session, monkeypatch)
    responder = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="Chosen retreat responder",
        cultivation_stage=detector.cultivation_stage,
        qi_affinity=0.5,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=datetime.now(UTC),
    )
    session.add(responder)
    await session.flush()
    session.add(
        AgentAttributeStateORM(
            agent_id=responder.id,
            attribute_key="survival",
            current_value=50,
        )
    )
    await session.flush()
    async with _client(session, sect) as client:
        route_path = f"/api/v1/sects/{sect.id}/historical-sites/{route.site_id}/routes"
        assert (await client.post(route_path, json={"detection_kind": "hazard"})).status_code == 201
        body = {
            "leader_agent_id": str(detector.id),
            "member_agent_ids": [str(detector.id), str(responder.id)],
            "detector_agent_id": str(detector.id),
            "route_id": str(route.id),
            "strategy": "grouped",
        }
        path = f"/api/v1/sects/{sect.id}/historical-sites/{route.site_id}/expeditions"
        headers = {"Idempotency-Key": uuid.uuid4().hex}
        accepted = await client.post(path, json=body, headers=headers)
        assert accepted.status_code == 202, accepted.text
        submission = await session.get(ExpeditionSubmissionORM, uuid.UUID(accepted.json()["id"]))
        # New-source state changes and rollout rollback cannot rewrite accepted inputs.
        await SiteOriginEventProducer(session).record_site_hazard(
            actor_id=sect.player_id,
            sect_id=sect.id,
            site_id=route.site_id,
            idempotency_key=uuid.uuid4().hex,
            active=False,
            perception_difficulty=100,
            retreat_difficulty=100,
            occurred_at=datetime.now(UTC),
        )
        monkeypatch.setattr(settings, "survival_retreat_enabled", False)
        monkeypatch.setattr(settings, "perception_detection_enabled", False)
        monkeypatch.setattr(settings, "exploration_route_traversal_enabled", False)
        replay = await client.post(path, json=body, headers=headers)
        assert replay.status_code == 202 and replay.json() == accepted.json()
        assert (
            await resolve_due_route_traversals(
                session,
                now=submission.traversal_expected_return_at,
            )
            == 1
        )
        assert submission.traversal_status == "awaiting_response"
        assert submission.traversal_result["detection"]["detector_agent_id"] == str(detector.id)
        response = await client.post(
            _response_path(sect, submission),
            json={"responder_agent_id": str(responder.id)},
            headers={"Idempotency-Key": uuid.uuid4().hex},
        )
        assert response.status_code == 200, response.text
        assert response.json()["outcome"] == "success"
        assert response.json()["survival_growth"]["agent_id"] == str(responder.id)
        assert (
            await session.get(AgentAttributeStateORM, (detector.id, "survival"))
        ).current_value == 50
        assert (
            await session.get(AgentAttributeStateORM, (responder.id, "survival"))
        ).current_value == 51
        assert (
            await session.get(AgentAttributeStateORM, (detector.id, "perception"))
        ).current_value == 51
        assert await session.get(AgentAttributeStateORM, (responder.id, "perception")) is None
        assert await session.get(AgentRouteFamiliarityORM, (detector.id, route.id)) is None
        assert await session.get(AgentRouteFamiliarityORM, (responder.id, route.id)) is None
        assert (
            await ExpeditionResolutionService(session).resolve_pending(
                submission_ids=(submission.id,)
            )
            == 0
        )


@pytest.mark.asyncio
async def test_missed_hazard_does_not_invent_response(
    sprint23_migrated_postgres_session, monkeypatch
):
    session = sprint23_migrated_postgres_session
    sect, agent, route, _ = await _setup(session, monkeypatch)
    perception = await session.get(AgentAttributeStateORM, (agent.id, "perception"))
    perception.current_value = 49
    await session.flush()
    async with _client(session, sect) as client:
        submission, _, _, _ = await _submit_and_expose(session, client, sect, agent, route)
        assert submission.traversal_status == "completed"
        assert submission.traversal_result["detection"]["status"] == "missed"
        assert "survival_exposure" not in submission.traversal_result
        assert await session.scalar(select(func.count()).select_from(SurvivalExposureORM)) == 0


@pytest.mark.asyncio
async def test_migration_idempotent_preserves_accepted_inputs_and_orm_constraint_parity(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    import importlib.util

    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    session = sprint23_migrated_postgres_session
    sect, agent, route, _ = await _setup(session, monkeypatch)
    async with _client(session, sect) as client:
        submission, _, _, _ = await _submit_and_expose(session, client, sect, agent, route)
        before = dict(submission.survival_snapshot)
        result = dict(submission.traversal_result)
        spec = importlib.util.spec_from_file_location(
            "s24_upgrade",
            "alembic/versions/2026_12_29_0062_survival_safe_retreat.py",
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        def upgrade(connection):
            with Operations.context(MigrationContext.configure(connection)):
                module.upgrade()

        connection = await session.connection()
        await connection.run_sync(upgrade)
        await connection.run_sync(upgrade)
        await session.refresh(submission)
        assert submission.survival_snapshot == before and submission.traversal_result == result
        for model in (SurvivalExposureORM, SurvivalResponseORM, SurvivalSuccessORM):
            actual = set(
                (
                    await session.scalars(
                        text(
                            "SELECT conname FROM pg_constraint WHERE conrelid = to_regclass(:name)",
                        ),
                        {"name": model.__tablename__},
                    )
                ).all()
            )
            expected = {constraint.name for constraint in model.__table__.constraints}
            assert actual == expected


@pytest.mark.asyncio
async def test_database_rejects_fabricated_preparation_and_mismatched_receipt(
    sprint23_migrated_postgres_session,
    monkeypatch,
):
    session = sprint23_migrated_postgres_session
    sect, agent, route, _ = await _setup(session, monkeypatch)
    async with _client(session, sect) as client:
        submission, _, _, _ = await _submit_and_expose(session, client, sect, agent, route)
        exposure_id = uuid.UUID(submission.traversal_result["survival_exposure"]["id"])
        with pytest.raises(IntegrityError, match="ck_survival_exposure_inputs"):
            async with session.begin_nested():
                await session.execute(
                    text(
                        "UPDATE survival_exposures SET input_snapshot = "
                        "jsonb_set(input_snapshot, '{preparation}', '5'::jsonb) WHERE id = :id",
                    ),
                    {"id": exposure_id},
                )
        response = await client.post(
            _response_path(sect, submission),
            json={"responder_agent_id": str(agent.id)},
            headers={"Idempotency-Key": uuid.uuid4().hex},
        )
        assert response.status_code == 200, response.text
        with pytest.raises(IntegrityError, match="ck_survival_response_result"):
            async with session.begin_nested():
                await session.execute(
                    text(
                        """UPDATE survival_responses SET result = result || """
                        """'{"outcome":"failure"}'::jsonb WHERE exposure_id = :id""",
                    ),
                    {"id": exposure_id},
                )
