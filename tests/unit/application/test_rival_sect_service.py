from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

import pytest

from wuxia.application.rival_sect_service import RivalSectService
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.sect.models import SectTier
from wuxia.domain.sect.rival_sects import RivalSectDisposition, RivalSectEventType
from wuxia.infrastructure.database.orm.events import EventParticipantORM
from wuxia.infrastructure.database.orm.rival_sects import (
    InterSectRelationORM,
    RivalSectORM,
)
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM


class _FakeSession:
    def __init__(self, entities: dict[type, dict[uuid.UUID, Any]]) -> None:
        self._entities = entities
        self.added: list[object] = []

    async def get(self, model: type, ident: uuid.UUID) -> Any | None:
        return self._entities.get(model, {}).get(ident)

    async def execute(self, statement: Any) -> Any:
        class _Result:
            def __init__(self, items: list[Any]) -> None:
                self._items = items

            def scalar_one_or_none(self) -> Any | None:
                return self._items[0] if self._items else None

        relations = list(self._entities.get(InterSectRelationORM, {}).values())
        return _Result(relations)

    def add(self, obj: object) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        return None


@pytest.mark.asyncio
async def test_resolve_and_emit_feud_persists_canonical_event_and_outbox() -> None:
    player_sect_id = uuid.uuid4()
    rival_sect_id = uuid.uuid4()
    elder_id = uuid.uuid4()
    disciple_id = uuid.uuid4()

    player_sect = SectORM(
        id=player_sect_id,
        player_id=uuid.uuid4(),
        name="Cloud Peak Sect",
        tier=SectTier.SKY,
        momentum_current=82.0,
        momentum_cap=100.0,
        momentum_last_updated=datetime.now(UTC),
        qi_current=1500.0,
        qi_lifetime_total=1500.0,
        qi_last_updated=datetime.now(UTC),
        created_at=datetime.now(UTC),
    )
    rival_sect = RivalSectORM(
        id=rival_sect_id,
        name="Viper Nest Pavilion",
        tier=SectTier.EARTH,
        doctrine="Poison and cunning",
        aggression=0.7,
        cunning=0.9,
        commerce=0.5,
        martial_pressure=0.8,
        created_at=datetime.now(UTC),
    )
    relation = InterSectRelationORM(
        id=uuid.uuid4(),
        player_sect_id=player_sect_id,
        rival_sect_id=rival_sect_id,
        disposition=RivalSectDisposition.HOSTILE,
        relation_score=-65,
        trust_score=-25,
        trade_openness=0.1,
        espionage_pressure=0.85,
        competition_focus=0.88,
        last_contact_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )

    entities: dict[type, dict[uuid.UUID, Any]] = {
        SectORM: {player_sect_id: player_sect},
        RivalSectORM: {rival_sect_id: rival_sect},
        InterSectRelationORM: {relation.id: relation},
    }
    session = _FakeSession(entities)
    service = RivalSectService(session)  # type: ignore[arg-type]

    event_orm, daily_event_orm, resolution = await service.resolve_and_emit_feud(
        player_sect_id=player_sect_id,
        rival_sect_id=rival_sect_id,
        simulation_date=date(2026, 11, 5),
        event_severity=0.92,
        initiator_agent_id=elder_id,
        target_agent_id=disciple_id,
    )

    assert event_orm.event_type is EventType.CONFLICT
    assert event_orm.context["system"] == "rival_sect_feud"
    assert event_orm.context["rival_sect_name"] == "Viper Nest Pavilion"
    assert event_orm.context["outcome"] in {"public_win", "public_loss", "truce", "long_feud"}
    assert event_orm.simulation_date == date(2026, 11, 5)
    assert daily_event_orm.simulation_date == date(2026, 11, 5)

    assert daily_event_orm.event_type is RivalSectEventType.FEUD
    assert "Viper Nest Pavilion" in daily_event_orm.headline

    assert resolution.prestige_gain > 0
    assert 0.0 <= resolution.elder_progression_chance <= 1.0
    assert 0.0 <= resolution.disciple_progression_chance <= 1.0

    # Verify participant and outbox rows were added
    participants = [obj for obj in session.added if isinstance(obj, EventParticipantORM)]
    assert len(participants) == 2
    assert {p.role for p in participants} == {
        EventParticipantRole.INITIATOR,
        EventParticipantRole.TARGET,
    }

    outboxes = [obj for obj in session.added if isinstance(obj, EventOutboxORM)]
    assert len(outboxes) == 1
    assert outboxes[0].kind == "rivalry.feud_resolved"
    assert outboxes[0].payload["outcome"] == resolution.outcome
