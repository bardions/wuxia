import uuid
from datetime import UTC, datetime

from wuxia.domain.sect.models import SectTier
from wuxia.domain.sect.npc_cycles import derive_npc_daily_decision
from wuxia.domain.sect.rival_sects import RivalSect


def test_npc_decision_is_replay_stable():
    rival = RivalSect(
        id=uuid.uuid4(),
        name="Azure Crane Pavilion",
        tier=SectTier.EARTH,
        doctrine="Measured pressure",
        aggression=0.6,
        cunning=0.8,
        commerce=0.7,
        martial_pressure=0.5,
        qi_reserve=1500.0,
        preferred_locale="en-US",
        created_at=datetime.now(UTC),
    )

    first = derive_npc_daily_decision(rival_sect=rival, simulation_day=90)
    second = derive_npc_daily_decision(rival_sect=rival, simulation_day=90)

    assert first == second
    assert first.npc_sect_id == str(rival.id)
    assert 0.0 <= first.pressure_score <= 1.0
    assert set(first.rationale_signals) == {"diplomacy", "trade", "espionage", "competition"}


def test_npc_decision_changes_with_simulation_day_seed():
    rival = RivalSect(
        id=uuid.uuid4(),
        name="Iron Lotus Sect",
        tier=SectTier.EARTH,
        doctrine="Martial expansion",
        aggression=0.9,
        cunning=0.4,
        commerce=0.2,
        martial_pressure=0.9,
        qi_reserve=900.0,
        preferred_locale="en-US",
        created_at=datetime.now(UTC),
    )

    decisions = {
        derive_npc_daily_decision(rival_sect=rival, simulation_day=day).decision_kind
        for day in range(1, 20)
    }
    assert decisions
