"""
Sect domain services — operations that involve the Sect aggregate
but do not belong to a single instance.

Rules:
  - No I/O. Pure functions only.
  - Must not import from infrastructure or api layers.
"""
import uuid
from datetime import datetime

from wuxia.domain.sect.models import (
    Building,
    BuildingType,
    Sect,
    SectEvolutionStage,
    SectIdentitySummary,
    SectMasteryKind,
    SectMasteryState,
    SectSpecialization,
    SectSpecializationTier,
    SectTier,
)


def create_sect(
    *,
    player_id: uuid.UUID,
    name: str,
    now: datetime,
) -> Sect:
    """Factory: create a new mortal sect with empty Qi pool."""
    return Sect(
        id=uuid.uuid4(),
        player_id=player_id,
        name=name,
        tier=SectTier.MORTAL,
        qi_current=0.0,
        qi_lifetime_total=0.0,
        qi_last_updated=now,
        created_at=now,
        buildings=[],
        momentum_current=0.0,
        momentum_cap=100.0,
        momentum_last_updated=now,
        specialization=SectSpecialization.BALANCED,
        specialization_tier=SectSpecializationTier.FOUNDER,
        specialization_history=[],
        mastery_states={},
        identity_summary=SectIdentitySummary(),
    )


def found_building(
    *,
    sect: Sect,
    name: str,
    building_type: BuildingType,
    qi_cost_to_upgrade: float,
    now: datetime,
) -> Building:
    """Construct a new building and add it to the sect."""
    building = Building(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name=name,
        building_type=building_type,
        level=1,
        qi_cost_to_upgrade=qi_cost_to_upgrade,
        is_active=True,
        built_at=now,
    )
    sect.add_building(building)
    return building
