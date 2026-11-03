"""
Unit tests for ArchiveService seasonal snapshot materialization.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from wuxia.application.archive_service import ArchiveService
from wuxia.domain.archive.snapshot import Season, SeasonalRealmSnapshot
from wuxia.domain.diplomacy.treaties import RegionalInfluenceMap
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.orm.sects import SectORM


class _FakeSession:
    def __init__(self, sects: list[SectORM]) -> None:
        self._sects = sects
        self.added: list[object] = []

    async def scalar(self, statement):
        return None

    async def get(self, model, ident):
        return None

    async def execute(self, statement: Any) -> Any:
        class _Result:
            def __init__(self, items: list[Any]) -> None:
                self._items = items

            def scalars(self) -> Any:
                class _Scalars:
                    def __init__(self, items: list[Any]) -> None:
                        self._items = items

                    def all(self) -> list[Any]:
                        return self._items

                return _Scalars(self._items)

        statement_text = str(statement)
        if "FROM events" in statement_text or "FROM treaties" in statement_text:
            return _Result([])
        return _Result(self._sects)

    def add(self, obj: object) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        return None


@pytest.mark.asyncio
async def test_archive_service_materialize_seasonal_snapshot():
    s1_id = uuid.uuid4()
    s2_id = uuid.uuid4()
    now = datetime.now(UTC)

    s1 = SectORM(
        id=s1_id,
        player_id=uuid.uuid4(),
        name="Cloud Peak Sect",
        tier=SectTier.SKY,
        momentum_current=80.0,
        momentum_cap=100.0,
        momentum_last_updated=now,
        qi_current=1500.0,
        qi_lifetime_total=1500.0,
        qi_last_updated=now,
        created_at=now,
    )
    s2 = SectORM(
        id=s2_id,
        player_id=uuid.uuid4(),
        name="Azure Crane Pavilion",
        tier=SectTier.EARTH,
        momentum_current=45.0,
        momentum_cap=100.0,
        momentum_last_updated=now,
        qi_current=800.0,
        qi_lifetime_total=800.0,
        qi_last_updated=now,
        created_at=now,
    )

    session = _FakeSession([s1, s2])
    service = ArchiveService(session)  # type: ignore[arg-type]

    landmark = RegionalInfluenceMap(
        landmark_id=uuid.uuid4(),
        landmark_name="Jade Summit",
        sect_influence_shares={s1_id: 70.0, s2_id: 30.0},
        dominant_sect_id=s1_id,
        status="dominant",
        calculated_at=now,
    )

    snapshot = await service.materialize_seasonal_snapshot(
        year=1,
        season=Season.SUMMER,
        landmark_maps=[landmark],
        milestone_headlines=["Summer Circuit finished"],
    )

    assert isinstance(snapshot, SeasonalRealmSnapshot)
    assert snapshot.year == 1
    assert snapshot.season == Season.SUMMER
    assert len(snapshot.sect_records) == 2
    assert snapshot.sect_records[0].landmarks_controlled == 1
    assert "Cloud Peak Sect" in snapshot.realm_chronicle
    assert len(session.added) == 1
    assert session.added[0].simulation_day == 1 * 360
