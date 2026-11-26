"""Unit tests for deterministic rival sect event generation."""

import uuid
from datetime import UTC, datetime

from wuxia.domain.sect.models import SectTier
from wuxia.domain.sect.rival_sects import (
    AgentInteractionType,
    FeudResolution,
    InterSectRelation,
    RecruitmentTier,
    RivalSect,
    RivalSectDisposition,
    RivalSectEventType,
    create_feud_resolution_daily_event,
    create_feud_resolution_event,
    derive_disposition,
    derive_prestige_contest_profile,
    generate_agent_interactions,
    generate_daily_rival_events,
    resolve_feud_outcome,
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
    competition = next(
        event for event in events if event.event_type is RivalSectEventType.COMPETITION
    )
    assert competition.payload["recruitment_tier"] in {tier.value for tier in RecruitmentTier}
    assert 1.0 <= competition.payload["prestige_multiplier"] <= 1.5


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


def test_generate_daily_rival_events_creates_retaliation_after_espionage_pressure():
    relation = _relation(
        relation_score=-32, trust_score=8, espionage_pressure=0.85, competition_focus=0.9
    )
    rival = _rival(cunning=0.9, martial_pressure=0.8)

    events = generate_daily_rival_events(
        player_sect_id=relation.player_sect_id,
        rival_sect=rival,
        relation=relation,
        sect_qi_current=1500.0,
        now=datetime.now(UTC),
    )

    kinds = {event.event_type for event in events}
    assert RivalSectEventType.RETALIATION in kinds


def test_generate_daily_rival_events_creates_public_feud_after_retaliation_pressure():
    relation = _relation(
        relation_score=-58, trust_score=-12, espionage_pressure=0.88, competition_focus=0.95
    )
    rival = _rival(cunning=0.9, martial_pressure=0.85)

    events = generate_daily_rival_events(
        player_sect_id=relation.player_sect_id,
        rival_sect=rival,
        relation=relation,
        sect_qi_current=2200.0,
        now=datetime.now(UTC),
    )

    assert any(event.event_type is RivalSectEventType.FEUD for event in events)


def test_generate_daily_rival_events_creates_sect_conflict_after_feud_pressure():
    relation = _relation(
        relation_score=-75, trust_score=-25, espionage_pressure=0.95, competition_focus=0.98
    )
    rival = _rival(cunning=0.95, martial_pressure=0.92)

    events = generate_daily_rival_events(
        player_sect_id=relation.player_sect_id,
        rival_sect=rival,
        relation=relation,
        sect_qi_current=2400.0,
        now=datetime.now(UTC),
    )

    assert any(event.event_type is RivalSectEventType.CONFLICT for event in events)


def test_prestige_contest_profile_maps_public_pressure_to_recruitment_tier():
    profile = derive_prestige_contest_profile(public_recognition=82.0, rival_pressure=0.72)

    assert profile.recruitment_tier is RecruitmentTier.RENOWNED
    assert profile.prestige_multiplier == 1.5


def test_prestige_contest_profile_is_bounded_for_low_signal():
    profile = derive_prestige_contest_profile(public_recognition=-20.0, rival_pressure=0.0)

    assert profile.recruitment_tier is RecruitmentTier.LOCAL
    assert profile.prestige_multiplier == 1.0


def test_resolve_feud_outcome_returns_deterministic_gain_model():
    result = resolve_feud_outcome(
        player_recognition=78.0,
        rival_recognition=52.0,
        relation_score=-62,
        espionage_pressure=0.9,
        competition_focus=0.85,
        event_severity=0.92,
        player_sect_tier=SectTier.SKY,
        rival_sect_tier=SectTier.EARTH,
    )

    assert isinstance(result, FeudResolution)
    assert result.outcome in {"public_win", "public_loss", "truce", "long_feud"}
    assert result.prestige_gain > 0
    assert 0.0 <= result.elder_progression_chance <= 1.0
    assert 0.0 <= result.disciple_progression_chance <= 1.0
    assert result.recruit_tier in {tier.value for tier in RecruitmentTier}
    assert result.payload["public_recognition_delta"] != 0
    assert result.payload["mission_progression"]


def test_create_feud_resolution_event_and_daily_event():
    resolution = resolve_feud_outcome(
        player_recognition=80.0,
        rival_recognition=40.0,
        relation_score=-65,
        espionage_pressure=0.9,
        competition_focus=0.9,
        event_severity=0.9,
        player_sect_tier=SectTier.SKY,
        rival_sect_tier=SectTier.EARTH,
    )
    player_sect_id = uuid.uuid4()
    rival_sect_id = uuid.uuid4()
    elder_id = uuid.uuid4()
    disciple_id = uuid.uuid4()
    now = datetime.now(UTC)

    event = create_feud_resolution_event(
        player_sect_id=player_sect_id,
        rival_sect_id=rival_sect_id,
        rival_sect_name="Iron Lotus Sect",
        resolution=resolution,
        occurred_at=now,
        initiator_agent_id=elder_id,
        target_agent_id=disciple_id,
    )

    assert event.event_type.value == "conflict"
    assert event.context["system"] == "rival_sect_feud"
    assert event.context["outcome"] == "public_win"
    assert event.context["rival_sect_name"] == "Iron Lotus Sect"
    assert len(event.participants) == 2

    daily_event = create_feud_resolution_daily_event(
        player_sect_id=player_sect_id,
        rival_sect_id=rival_sect_id,
        rival_sect_name="Iron Lotus Sect",
        resolution=resolution,
        occurred_at=now,
        simulation_date=now.date(),
    )

    assert daily_event.event_type is RivalSectEventType.FEUD
    assert "Iron Lotus Sect" in daily_event.headline
    assert "public win" in daily_event.headline.lower()
