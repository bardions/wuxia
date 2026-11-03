"""
Historical Archive & Seasonal Realm Snapshotting Domain Module (Living Realm Phase 10 / ALPHA-25).
"""

from __future__ import annotations

from wuxia.domain.archive.snapshot import (
    HistoricalEpochSummary,
    Season,
    SeasonalRealmSnapshot,
    SectHistoricalRecord,
    generate_seasonal_snapshot,
    summarize_historical_epoch,
)

__all__ = [
    "HistoricalEpochSummary",
    "Season",
    "SeasonalRealmSnapshot",
    "SectHistoricalRecord",
    "generate_seasonal_snapshot",
    "summarize_historical_epoch",
]
