"""Daily simulation endpoints (idempotent enqueue + worker hooks)."""
from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Query, status
from pydantic import BaseModel
from sqlalchemy import select

from wuxia.api.dependencies import (
    AdminGuard,
    AuthSvc,
    CurrentPrincipal,
    DB,
    SimulationSchedulerSvc,
    SimulationWorkerSvc,
    enforce_sect_ownership,
)
from wuxia.application.engagement_telemetry import record_engagement_event
from wuxia.application.engagement_telemetry import record_engagement_event
from wuxia.infrastructure.ai.storyteller import ChronicleStyle
from wuxia.core.api_errors import ApiError
from wuxia.infrastructure.database.orm.chronicles import DailyChronicleORM


class EnqueueSimulationRequest(BaseModel):
    sect_id: uuid.UUID
    simulation_date: date


class EnqueueSimulationResponse(BaseModel):
    run_id: uuid.UUID
    sect_id: uuid.UUID
    simulation_date: date
    status: str


class FinalizeRunResponse(BaseModel):
    run_id: uuid.UUID
    status: str
    chronicle_id: uuid.UUID
    journal_count: int
    used_fallback: bool


class ProcessCompletionsResponse(BaseModel):
    processed: int


class SimulationRunStatusResponse(BaseModel):
    run_id: uuid.UUID
    sect_id: uuid.UUID
    simulation_date: date
    status: str
    attempts: int
    chronicle_id: uuid.UUID | None = None


router = APIRouter(prefix="/simulation", tags=["simulation"])


@router.post("/daily/enqueue", response_model=EnqueueSimulationResponse, status_code=status.HTTP_202_ACCEPTED)
async def enqueue_daily_simulation(
    payload: EnqueueSimulationRequest,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    scheduler: SimulationSchedulerSvc,
) -> EnqueueSimulationResponse:
    await enforce_sect_ownership(
        service=auth_service,
        principal=principal,
        sect_id=payload.sect_id,
    )
    run = await scheduler.enqueue(sect_id=payload.sect_id, simulation_date=payload.simulation_date)
    record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=payload.sect_id,
        event_type="daily_run_enqueued",
        metadata={"simulation_date": payload.simulation_date.isoformat()},
    )
    record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=payload.sect_id,
        event_type="daily_run_enqueued",
        metadata={"simulation_date": payload.simulation_date.isoformat()},
    )
    return EnqueueSimulationResponse(
        run_id=run.run_id,
        sect_id=run.sect_id,
        simulation_date=run.simulation_date,
        status=run.status,
    )


@router.post("/daily/runs/{run_id}/finalize", response_model=FinalizeRunResponse)
async def finalize_run_outputs(
    run_id: uuid.UUID,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    worker: SimulationWorkerSvc,
    style: ChronicleStyle = ChronicleStyle.CLASSICAL,
    locale: str = "en-US",
) -> FinalizeRunResponse:
    run = await worker.get_run(run_id=run_id)
    if run is None:
        raise ApiError(code="SIM_RUN_NOT_FOUND", message="Simulation run not found.", status=404)

    await enforce_sect_ownership(
        service=auth_service,
        principal=principal,
        sect_id=run.sect_id,
    )

    chronicle = await worker.complete_run_outputs(run_id=run.id, style=style, locale=locale)
    journal_count = await worker.get_journal_count(chronicle_id=chronicle.id)
    return FinalizeRunResponse(
        run_id=run.id,
        status="completed",
        chronicle_id=chronicle.id,
        journal_count=journal_count,
        used_fallback=chronicle.used_fallback,
    )


@router.get("/daily/runs/{run_id}", response_model=SimulationRunStatusResponse)
async def get_daily_simulation_status(
    run_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    worker: SimulationWorkerSvc,
) -> SimulationRunStatusResponse:
    run = await worker.get_run(run_id=run_id)
    if run is None:
        raise ApiError(code="SIM_RUN_NOT_FOUND", message="Simulation run not found.", status=404)
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=run.sect_id)
    chronicle_id = await session.scalar(
        select(DailyChronicleORM.id).where(DailyChronicleORM.run_id == run.id)
    )
    return SimulationRunStatusResponse(
        run_id=run.id,
        sect_id=run.sect_id,
        simulation_date=run.simulation_date,
        status=run.status,
        attempts=run.attempts,
        chronicle_id=chronicle_id,
    )


@router.post("/daily/completions/process", response_model=ProcessCompletionsResponse)
async def process_pending_completions(
    _: CurrentPrincipal,
    __: AdminGuard,
    worker: SimulationWorkerSvc,
    limit: int = Query(default=10, ge=1, le=100),
) -> ProcessCompletionsResponse:
    processed = await worker.process_pending_chronicle_completions(limit=limit)
    return ProcessCompletionsResponse(processed=processed)
