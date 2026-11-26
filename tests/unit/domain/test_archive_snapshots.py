"""
Unit tests for Historical Archive & Seasonal Realm Snapshotting (ALPHA-25).
"""

import uuid
from datetime import UTC, datetime

from wuxia.domain.archive import (
    HistoricalEpochSummary,
    Season,
    SeasonalRealmSnapshot,
    SectHistoricalRecord,
    generate_seasonal_snapshot,
    summarize_historical_epoch,
)
from wuxia.domain.diplomacy.treaties import RegionalInfluenceMap
from wuxia.domain.sect.models import SectTier


def _sample_sect_record(
    name: str, prestige: float, tourneys: int = 1, ruins: int = 2
) -> SectHistoricalRecord:
    return SectHistoricalRecord(
        sect_id=uuid.uuid4(),
        sect_name=name,
        tier=SectTier.SKY,
        accumulated_prestige=prestige,
        dominant_masteries=("sword", "fire"),
        active_traditions=("Solar Sword Tradition",),
        landmarks_controlled=2,
        tournaments_won=tourneys,
        ruins_conquered=ruins,
        treaties_fulfilled=3,
        feuds_won=1,
        historical_title="Pillars of the Northern Peaks",
        seasonal_legacy_summary=(
            f"{name} maintained regional dominance and expanded scripture archives."
        ),
    )


def test_generate_seasonal_snapshot_ranks_sects():
    s1 = _sample_sect_record("Cloud Peak Sect", 1250.0)
    s2 = _sample_sect_record("Azure Crane Pavilion", 850.0)
    now = datetime(2026, 9, 14, 0, 0, tzinfo=UTC)

    landmark = RegionalInfluenceMap(
        landmark_id=uuid.uuid4(),
        landmark_name="Jade Summit",
        sect_influence_shares={s1.sect_id: 65.0, s2.sect_id: 35.0},
        dominant_sect_id=s1.sect_id,
        status="dominant",
        calculated_at=now,
    )

    snapshot = generate_seasonal_snapshot(
        year=1,
        season=Season.AUTUMN,
        sect_records=[s2, s1],
        landmark_maps=[landmark],
        milestone_headlines=["Autumn Tournament concluded", "Ancient Tomb discovered"],
        created_at=now,
    )

    assert isinstance(snapshot, SeasonalRealmSnapshot)
    assert snapshot.year == 1
    assert snapshot.season == Season.AUTUMN
    assert snapshot.sect_records[0].sect_name == "Cloud Peak Sect"
    assert "Cloud Peak Sect" in snapshot.realm_chronicle
    assert "1250.0 prestige" in snapshot.realm_chronicle
    assert len(snapshot.major_milestone_headlines) == 2


def test_summarize_historical_epoch_multi_year():
    now = datetime(2026, 9, 14, 0, 0, tzinfo=UTC)
    s1 = _sample_sect_record("Cloud Peak Sect", 2000.0, tourneys=3, ruins=5)
    s2 = _sample_sect_record("Azure Crane Pavilion", 1500.0, tourneys=2, ruins=3)

    snap_y1 = generate_seasonal_snapshot(
        year=1,
        season=Season.WINTER,
        sect_records=[s1, s2],
        landmark_maps=[],
        created_at=now,
    )

    snap_y2 = generate_seasonal_snapshot(
        year=2,
        season=Season.AUTUMN,
        sect_records=[s1, s2],
        landmark_maps=[],
        created_at=now,
    )

    epoch = summarize_historical_epoch([snap_y1, snap_y2])

    assert isinstance(epoch, HistoricalEpochSummary)
    assert epoch.start_year == 1
    assert epoch.end_year == 2
    assert epoch.total_snapshots == 2
    assert "Cloud Peak Sect" in epoch.dominant_realm_sects
    assert epoch.total_tournaments_held == 10  # (3+2)*2
    assert epoch.total_ruins_conquered == 16  # (5+3)*2
    assert "Years 1 to 2" in epoch.epoch_narrative
