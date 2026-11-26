"""
Seasonal world snapshotting and historical archive engine for multi-year living realm
simulation (ALPHA-25).

Features:
- Seasonal cycles (Spring, Summer, Autumn, Winter) across multi-year epochs.
- Aggregates sect prestige, landmark dominance, tournament victories, ruin discoveries, and
  fulfilled treaties.
- Compresses multi-year realm history into searchable, replayable historical snapshots.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from wuxia.domain.diplomacy.treaties import RegionalInfluenceMap
from wuxia.domain.sect.models import SectTier


class Season(StrEnum):
    SPRING = "spring"
    SUMMER = "summer"
    AUTUMN = "autumn"
    WINTER = "winter"


_SEASON_ORDER: list[Season] = [
    Season.SPRING,
    Season.SUMMER,
    Season.AUTUMN,
    Season.WINTER,
]


@dataclass(frozen=True)
class SectHistoricalRecord:
    sect_id: uuid.UUID
    sect_name: str
    tier: SectTier
    accumulated_prestige: float
    dominant_masteries: tuple[str, ...]
    active_traditions: tuple[str, ...]
    landmarks_controlled: int
    tournaments_won: int
    ruins_conquered: int
    treaties_fulfilled: int
    feuds_won: int
    historical_title: str
    seasonal_legacy_summary: str


@dataclass(frozen=True)
class SeasonalRealmSnapshot:
    id: uuid.UUID
    year: int
    season: Season
    sect_records: tuple[SectHistoricalRecord, ...]
    landmark_influence_maps: tuple[RegionalInfluenceMap, ...]
    major_milestone_headlines: tuple[str, ...]
    realm_chronicle: str
    created_at: datetime


@dataclass(frozen=True)
class HistoricalEpochSummary:
    start_year: int
    end_year: int
    total_snapshots: int
    dominant_realm_sects: tuple[str, ...]
    total_tournaments_held: int
    total_ruins_conquered: int
    epoch_narrative: str


def generate_seasonal_snapshot(
    *,
    snapshot_id: uuid.UUID | None = None,
    year: int,
    season: Season,
    sect_records: list[SectHistoricalRecord],
    landmark_maps: list[RegionalInfluenceMap],
    milestone_headlines: list[str] | None = None,
    created_at: datetime,
) -> SeasonalRealmSnapshot:
    """
    Deterministically generate a Seasonal Realm Snapshot.
    """
    sid = snapshot_id or uuid.uuid4()
    headlines = tuple(milestone_headlines or [])

    # Sort sect records by prestige descending
    sorted_records = sorted(sect_records, key=lambda r: r.accumulated_prestige, reverse=True)

    top_sect = sorted_records[0] if sorted_records else None
    if top_sect is not None:
        realm_narrative = (
            f"Year {year}, {season.value.capitalize()} concluded with {top_sect.sect_name} "
            f"standing foremost in the realm annals "
            f"({top_sect.accumulated_prestige:.1f} prestige). "
            f"{len(landmark_maps)} regional landmarks were contested across the provinces."
        )
    else:
        realm_narrative = (
            f"Year {year}, {season.value.capitalize()} passed quietly across the realm."
        )

    return SeasonalRealmSnapshot(
        id=sid,
        year=year,
        season=season,
        sect_records=tuple(sorted_records),
        landmark_influence_maps=tuple(landmark_maps),
        major_milestone_headlines=headlines,
        realm_chronicle=realm_narrative,
        created_at=created_at,
    )


def summarize_historical_epoch(
    snapshots: list[SeasonalRealmSnapshot],
) -> HistoricalEpochSummary:
    """
    Summarize a sequence of seasonal snapshots into a multi-year historical epoch record.
    """
    if not snapshots:
        return HistoricalEpochSummary(
            start_year=1,
            end_year=1,
            total_snapshots=0,
            dominant_realm_sects=(),
            total_tournaments_held=0,
            total_ruins_conquered=0,
            epoch_narrative="No historical snapshots recorded.",
        )

    sorted_snapshots = sorted(snapshots, key=lambda s: (s.year, _SEASON_ORDER.index(s.season)))
    start_year = sorted_snapshots[0].year
    end_year = sorted_snapshots[-1].year

    tourneys = 0
    ruins = 0
    prestige_by_sect: dict[str, float] = {}

    for snap in sorted_snapshots:
        for rec in snap.sect_records:
            tourneys += rec.tournaments_won
            ruins += rec.ruins_conquered
            prestige_by_sect[rec.sect_name] = max(
                prestige_by_sect.get(rec.sect_name, 0.0), rec.accumulated_prestige
            )

    ranked_sects = sorted(prestige_by_sect.items(), key=lambda item: item[1], reverse=True)
    dominant_names = tuple(name for name, _ in ranked_sects[:3])

    dominant_summary = ", ".join(dominant_names) if dominant_names else "emerging sects"
    epoch_narrative = (
        f"Epoch covering Years {start_year} to {end_year} ({len(snapshots)} seasonal cycles). "
        f"The era was defined by the ascendance of {dominant_summary}, "
        f"with {tourneys} tournament laurels claimed and {ruins} ancient ruins conquered."
    )

    return HistoricalEpochSummary(
        start_year=start_year,
        end_year=end_year,
        total_snapshots=len(snapshots),
        dominant_realm_sects=dominant_names,
        total_tournaments_held=tourneys,
        total_ruins_conquered=ruins,
        epoch_narrative=epoch_narrative,
    )
