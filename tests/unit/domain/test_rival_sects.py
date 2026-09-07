"""Unit tests for deterministic rival sect event generation."""
import uuid
from datetime import UTC, datetime

from wuxia.domain.sect.models import SectTier
from wuxia.domain.sect.rival_sects import (
    AgentInteractionType,
    InterSectRelation,
    RivalSect,
    RivalSectDisposition,
    RivalSectEventType,
    derive_disposition,
    generate_agent_interactions,
    generate_daily_rival_events,
)


def _rival(**overrides: object) -> RivalSect:
    values = {
        "id": uuid.uuid4(),
        "name": "Azure Crane Pavilion",
        "tier": SectTier.EARTH,
        "doctrine": "Influence through elegance and pressure.",
        "aggression": 0.6,
        "cunning": 0.7,
        "commerce": 0.8,
        "martial_pressure": 0.65,
        "qi_reserve": 1800.0,
        "preferred_locale": "en-US",
        "created_at": datetime.now(UTC),
    }
    values.update(overrides)
    return RivalSect(**values)


def _relation(**overrides: object) -> InterSectRelation:
    values = {
        "id": uuid.uuid4(),
        "player_sect_id": uuid.uuid4(),
        "rival_sect_id": uuid.uuid4(),
        "disposition": RivalSectDisposition.COMPETITIVE,
        "relation_score": 12,
        "trust_score": 20,
        "trade_openness": 0.75,
        "espionage_pressure": 0.7,
        "competition_focus": 0.72,
        "last_contact_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
    }
    values.update(overrides)
    return InterSectRelation(**values)


def test_derive_disposition_thresholds():
    assert derive_disposition(60) is RivalSectDisposition.ALLIED
    assert derive_disposition(-60) is RivalSectDisposition.HOSTILE
    assert derive_disposition(25) is RivalSectDisposition.COMPETITIVE
    assert derive_disposition(0) is RivalSectDisposition.NEUTRAL


def test_generate_daily_rival_events_covers_all_interaction_lanes():
    relation = _relation()
    rival = _rival()

    events = generate_daily_rival_events(
        player_sect_id=relation.player_sect_id,
        rival_sect=rival,
        relation=relation,
        sect_qi_current=2200.0,
        now=datetime.now(UTC),
    )

    kinds = {event.event_type for event in events}
    assert RivalSectEventType.DIPLOMACY in kinds
    assert RivalSectEventType.TRADE in kinds
    assert RivalSectEventType.ESPIONAGE in kinds
    assert RivalSectEventType.COMPETITION in kinds


def test_generate_agent_interactions_maps_event_type_to_agent_task():
    relation = _relation()
    rival = _rival()
    event = generate_daily_rival_events(
        player_sect_id=relation.player_sect_id,
        rival_sect=rival,
        relation=relation,
        sect_qi_current=1500.0,
        now=datetime.now(UTC),
    )[0]

    interactions = generate_agent_interactions(event)

    assert len(interactions) == 1
    assert interactions[0].interaction_type in set(AgentInteractionType)
    assert interactions[0].priority > 0.0