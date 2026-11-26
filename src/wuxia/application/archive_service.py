"""
Application service for Historical Archive materialization, seasonal snapshotting,
and epoch summarization.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.archive.snapshot import (
    Season,
    SeasonalRealmSnapshot,
    SectHistoricalRecord,
    generate_seasonal_snapshot,
)
from wuxia.domain.diplomacy.treaties import RegionalInfluenceMap
from wuxia.domain.events.models import EventType
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.realm_history import (
    RegionalLandmarkInfluenceORM,
    RegionalLandmarkORM,
    SeasonalRealmSnapshotORM,
    TreatyORM,
)
from wuxia.infrastructure.database.orm.sects import SectORM


class ArchiveService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def materialize_seasonal_snapshot(
        self,
        *,
        simulation_day: int | None = None,
        year: int,
        season: Season,
        landmark_maps: Sequence[RegionalInfluenceMap] | None = None,
        milestone_headlines: Sequence[str] | None = None,
        now: datetime | None = None,
    ) -> SeasonalRealmSnapshot:
        """
        Aggregate active sects and materialize a SeasonalRealmSnapshot.
        """
        current_time = now or datetime.now(tz=UTC)
        effective_simulation_day = simulation_day if simulation_day is not None else (year * 360)
        existing = await self._session.scalar(
            select(SeasonalRealmSnapshotORM).where(
                SeasonalRealmSnapshotORM.simulation_day == effective_simulation_day
            )
        )
        if existing is not None:
            return generate_seasonal_snapshot(
                snapshot_id=existing.id,
                year=existing.year,
                season=Season(existing.season),
                sect_records=[SectHistoricalRecord(**record) for record in existing.sect_records],
                landmark_maps=list(landmark_maps or []),
                milestone_headlines=list(existing.major_milestone_headlines or []),
                created_at=existing.created_at,
            )
        sects_stmt = select(SectORM).order_by(SectORM.created_at.asc())
        sects = (await self._session.execute(sects_stmt)).scalars().all()
        sect_ids = [sect.id for sect in sects]
        event_rows = (
            (await self._session.execute(select(EventORM).where(EventORM.sect_id.in_(sect_ids))))
            .scalars()
            .all()
            if sect_ids
            else []
        )
        treaty_rows = (
            (
                await self._session.execute(
                    select(TreatyORM).where(
                        TreatyORM.status == "fulfilled",
                        (TreatyORM.initiator_sect_id.in_(sect_ids))
                        | (TreatyORM.target_sect_id.in_(sect_ids)),
                    )
                )
            )
            .scalars()
            .all()
            if sect_ids
            else []
        )

        records: list[SectHistoricalRecord] = []
        for sect in sects:
            tier = sect.tier if isinstance(sect.tier, SectTier) else SectTier(sect.tier)
            prestige = float(getattr(sect, "momentum_lifetime_total", 100.0) or 100.0)

            # Count controlled landmarks if landmark maps are provided
            controlled = 0
            if landmark_maps:
                controlled = sum(1 for m in landmark_maps if m.dominant_sect_id == sect.id)

            sect_events = [event for event in event_rows if event.sect_id == sect.id]
            tournaments_won = sum(
                1 for event in sect_events if event.event_type is EventType.COMPETITION
            )
            ruins_conquered = sum(
                1
                for event in sect_events
                if isinstance(event.context, dict)
                and event.context.get("system") in {"expedition", "ruin"}
                and event.context.get("success") is True
            )
            feuds_won = sum(
                1
                for event in sect_events
                if isinstance(event.context, dict)
                and event.context.get("system") == "rival_sect_feud"
                and event.context.get("outcome") == "public_win"
            )
            fulfilled_treaties = sum(
                1
                for treaty in treaty_rows
                if treaty.initiator_sect_id == sect.id or treaty.target_sect_id == sect.id
            )
            identity_summary = getattr(sect, "evolution_identity_summary", {}) or {}
            dominant_masteries = tuple(identity_summary.get("dominant_masteries", ()))
            active_traditions = tuple(identity_summary.get("discovered_traditions", ()))

            records.append(
                SectHistoricalRecord(
                    sect_id=sect.id,
                    sect_name=sect.name,
                    tier=tier,
                    accumulated_prestige=prestige,
                    dominant_masteries=dominant_masteries,
                    active_traditions=active_traditions,
                    landmarks_controlled=controlled,
                    tournaments_won=tournaments_won,
                    ruins_conquered=ruins_conquered,
                    treaties_fulfilled=fulfilled_treaties,
                    feuds_won=feuds_won,
                    historical_title=f"The Renowned {sect.name}"
                    if prestige >= 2500
                    else f"The Rising {sect.name}",
                    seasonal_legacy_summary=(
                        f"Sect {sect.name} recorded {tournaments_won} tournament victories, "
                        f"{ruins_conquered} successful ruin expeditions, "
                        f"and {fulfilled_treaties} fulfilled treaties."
                    ),
                )
            )

        snapshot = generate_seasonal_snapshot(
            year=year,
            season=season,
            sect_records=records,
            landmark_maps=list(landmark_maps or []),
            milestone_headlines=list(milestone_headlines or []),
            created_at=current_time,
        )
        self._session.add(
            SeasonalRealmSnapshotORM(
                id=snapshot.id,
                simulation_day=effective_simulation_day,
                year=snapshot.year,
                season=snapshot.season.value,
                sect_records=[
                    {
                        "sect_id": str(record.sect_id),
                        "sect_name": record.sect_name,
                        "tier": record.tier.value,
                        "accumulated_prestige": record.accumulated_prestige,
                        "dominant_masteries": list(record.dominant_masteries),
                        "active_traditions": list(record.active_traditions),
                        "landmarks_controlled": record.landmarks_controlled,
                        "tournaments_won": record.tournaments_won,
                        "ruins_conquered": record.ruins_conquered,
                        "treaties_fulfilled": record.treaties_fulfilled,
                        "feuds_won": record.feuds_won,
                        "historical_title": record.historical_title,
                        "seasonal_legacy_summary": record.seasonal_legacy_summary,
                    }
                    for record in snapshot.sect_records
                ],
                landmark_influence_maps=[
                    {
                        "landmark_id": str(landmark.landmark_id),
                        "landmark_name": landmark.landmark_name,
                        "sect_influence_shares": {
                            str(sect_id): share
                            for sect_id, share in landmark.sect_influence_shares.items()
                        },
                        "dominant_sect_id": str(landmark.dominant_sect_id)
                        if landmark.dominant_sect_id is not None
                        else None,
                        "status": landmark.status,
                        "calculated_at": landmark.calculated_at.isoformat(),
                    }
                    for landmark in snapshot.landmark_influence_maps
                ],
                major_milestone_headlines=list(snapshot.major_milestone_headlines),
                realm_chronicle=snapshot.realm_chronicle,
                created_at=snapshot.created_at,
            )
        )
        await self._session.flush()
        for landmark in snapshot.landmark_influence_maps:
            if await self._session.get(RegionalLandmarkORM, landmark.landmark_id) is None:
                continue
            for sect_id, share in landmark.sect_influence_shares.items():
                self._session.add(
                    RegionalLandmarkInfluenceORM(
                        landmark_id=landmark.landmark_id,
                        sect_id=sect_id,
                        snapshot_id=snapshot.id,
                        share_percentage=share,
                        status=landmark.status,
                        calculated_at=landmark.calculated_at,
                    )
                )
        await self._session.flush()
        return snapshot
