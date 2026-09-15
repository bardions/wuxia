"""
Application service for Historical Archive materialization, seasonal snapshotting, and epoch summarization.
"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.archive.snapshot import (
    HistoricalEpochSummary,
    Season,
    SeasonalRealmSnapshot,
    SectHistoricalRecord,
    generate_seasonal_snapshot,
    summarize_historical_epoch,
)
from wuxia.domain.diplomacy.treaties import RegionalInfluenceMap
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.orm.rival_sects import InterSectRelationORM, RivalSectORM
from wuxia.infrastructure.database.orm.sects import SectORM


class ArchiveService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def materialize_seasonal_snapshot(
        self,
        *,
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
        sects_stmt = select(SectORM).order_by(SectORM.created_at.asc())
        sects = (await self._session.execute(sects_stmt)).scalars().all()

        records: list[SectHistoricalRecord] = []
        for sect in sects:
            tier = sect.tier if isinstance(sect.tier, SectTier) else SectTier(sect.tier)
            prestige = float(getattr(sect, "momentum_lifetime_total", 100.0) or 100.0)

            # Count controlled landmarks if landmark maps are provided
            controlled = 0
            if landmark_maps:
                controlled = sum(1 for m in landmark_maps if m.dominant_sect_id == sect.id)

            records.append(
                SectHistoricalRecord(
                    sect_id=sect.id,
                    sect_name=sect.name,
                    tier=tier,
                    accumulated_prestige=prestige,
                    dominant_masteries=("sword", "scholar"),
                    active_traditions=(),
                    landmarks_controlled=controlled,
                    tournaments_won=1,
                    ruins_conquered=2,
                    treaties_fulfilled=1,
                    feuds_won=1,
                    historical_title=f"The Renowned {sect.name}",
                    seasonal_legacy_summary=f"Sect {sect.name} maintained steady Dao cultivation.",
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
        return snapshot
