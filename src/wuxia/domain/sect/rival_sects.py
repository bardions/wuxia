"""Rival sect domain models and deterministic daily interaction rules."""

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from wuxia.domain.events.models import Event, EventParticipant, EventParticipantRole, EventType
from wuxia.domain.sect.models import SectTier


class RivalSectDisposition(StrEnum):
    ALLIED = "allied"
    NEUTRAL = "neutral"
    COMPETITIVE = "competitive"
    HOSTILE = "hostile"


class RivalSectEventType(StrEnum):
    DIPLOMACY = "diplomacy"
    TRADE = "trade"
    ESPIONAGE = "espionage"
    COMPETITION = "competition"
    RETALIATION = "retaliation"
    FEUD = "feud"
    CONFLICT = "conflict"


class AgentInteractionType(StrEnum):
    ENVOY_MISSION = "envoy_mission"
    TRADE_ESCORT = "trade_escort"
    COUNTER_INTELLIGENCE = "counter_intelligence"
    TOURNAMENT_DUEL = "tournament_duel"


class RecruitmentTier(StrEnum):
    LOCAL = "local"
    REGIONAL = "regional"
    RENOWNED = "renowned"


@dataclass(frozen=True)
class PrestigeContestProfile:
    prestige_multiplier: float
    recruitment_tier: RecruitmentTier


@dataclass(frozen=True)
class RivalSect:
    id: uuid.UUID
    name: str
    tier: SectTier
    doctrine: str
    aggression: float
    cunning: float
    commerce: float
    martial_pressure: float
    qi_reserve: float
    preferred_locale: str
    created_at: datetime


@dataclass
class InterSectRelation:
    id: uuid.UUID
    player_sect_id: uuid.UUID
    rival_sect_id: uuid.UUID
    disposition: RivalSectDisposition
    relation_score: int
    trust_score: int
    trade_openness: float
    espionage_pressure: float
    competition_focus: float
    last_contact_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class RivalSectDailyEvent:
    id: uuid.UUID
    player_sect_id: uuid.UUID
    rival_sect_id: uuid.UUID
    event_type: RivalSectEventType
    severity: float
    headline: str
    summary: str
    payload: dict[str, Any]
    occurred_at: datetime
    simulation_date: date | None = None


@dataclass(frozen=True)
class AgentInteraction:
    id: uuid.UUID
    event_id: uuid.UUID
    interaction_type: AgentInteractionType
    title: str
    priority: float
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class FeudResolution:
    outcome: str
    prestige_gain: float
    elder_progression_chance: float
    disciple_progression_chance: float
    recruit_tier: str
    payload: dict[str, Any]


def resolve_feud_outcome(
    *,
    player_recognition: float,
    rival_recognition: float,
    relation_score: int,
    espionage_pressure: float,
    competition_focus: float,
    event_severity: float,
    player_sect_tier: SectTier,
    rival_sect_tier: SectTier,
) -> FeudResolution:
    """Resolve a feud to a canonical outcome with deterministic prestige and progression gains.

    Formula summary:
    - pressure = max(espionage_pressure, competition_focus)
    - recognition_delta = player_recognition - rival_recognition
    - public_win if recognition_delta >= 18 and pressure >= 0.7 and event_severity >= 0.8
    - public_loss if recognition_delta <= -18 and pressure >= 0.7 and event_severity >= 0.75
    - truce if abs(recognition_delta) <= 12 and pressure >= 0.6
    - longer feud otherwise

    Prestige gain is computed from recognition delta, event severity, pressure, and relative sect
    tier. Elder and disciple progression chances are deterministic percentages tied to the same
    pressure/state. The recruit tier reflects the public recognition and pressure signal projected
    through the existing prestige model so new disciples inherit a more elevated status after a
    public win.
    """
    pressure = max(float(espionage_pressure), float(competition_focus))
    recognition_delta = float(player_recognition) - float(rival_recognition)
    tier_order = {
        SectTier.MORTAL: 1,
        SectTier.EARTH: 2,
        SectTier.SKY: 3,
        SectTier.IMMORTAL: 4,
    }
    tier_delta = tier_order[player_sect_tier] - tier_order[rival_sect_tier]
    contest_profile = derive_prestige_contest_profile(
        public_recognition=max(0.0, float(player_recognition)),
        rival_pressure=pressure,
    )

    if recognition_delta >= 18 and pressure >= 0.7 and event_severity >= 0.8:
        outcome = "public_win"
        prestige_gain = round(
            max(
                8.0,
                (recognition_delta * 0.75)
                + (event_severity * 18.0)
                + (pressure * 12.0)
                + (tier_delta * 2.5),
            ),
            2,
        )
    elif recognition_delta <= -18 and pressure >= 0.7 and event_severity >= 0.75:
        outcome = "public_loss"
        prestige_gain = round(
            min(
                -8.0,
                -(
                    (abs(recognition_delta) * 0.65)
                    + (event_severity * 14.0)
                    + (pressure * 10.0)
                    + (abs(tier_delta) * 2.0)
                ),
            ),
            2,
        )
    elif abs(recognition_delta) <= 12 and pressure >= 0.6:
        outcome = "truce"
        prestige_gain = round((event_severity * 8.0) + (pressure * 6.0), 2)
    else:
        outcome = "long_feud"
        prestige_gain = round(
            max(4.0, (event_severity * 10.0) + (pressure * 8.0) + (abs(recognition_delta) * 0.2)), 2
        )

    elder_progression_chance = min(
        0.98,
        max(
            0.0,
            0.12
            + (pressure * 0.28)
            + (event_severity * 0.2)
            + (max(0.0, recognition_delta) / 100.0 * 0.18)
            + (max(0.0, float(relation_score)) / 100.0 * 0.08),
        ),
    )
    disciple_progression_chance = min(
        0.96,
        max(
            0.0,
            0.18
            + (pressure * 0.34)
            + (event_severity * 0.18)
            + (max(0.0, recognition_delta) / 100.0 * 0.22)
            + (max(0.0, float(relation_score)) / 100.0 * 0.1),
        ),
    )

    payload = {
        "relation_score": relation_score,
        "espionage_pressure": round(float(espionage_pressure), 4),
        "competition_focus": round(float(competition_focus), 4),
        "public_recognition_delta": round(recognition_delta, 2),
        "pressure_index": round(pressure, 4),
        "event_severity": round(float(event_severity), 4),
        "player_sect_tier": player_sect_tier.value,
        "rival_sect_tier": rival_sect_tier.value,
        "mission_progression": {
            "elder": {
                "chance": round(elder_progression_chance, 4),
                "tier": "stronger" if elder_progression_chance >= 0.5 else "competitive",
            },
            "disciples": {
                "chance": round(disciple_progression_chance, 4),
                "tier": "stronger" if disciple_progression_chance >= 0.5 else "competitive",
            },
        },
        "recruit_tier": contest_profile.recruitment_tier.value,
    }

    if outcome == "public_loss":
        payload["public_recognition_delta"] = round(-abs(recognition_delta), 2)
    elif outcome == "truce":
        payload["public_recognition_delta"] = round(recognition_delta, 2)

    return FeudResolution(
        outcome=outcome,
        prestige_gain=round(prestige_gain, 2),
        elder_progression_chance=round(elder_progression_chance, 4),
        disciple_progression_chance=round(disciple_progression_chance, 4),
        recruit_tier=contest_profile.recruitment_tier.value,
        payload=payload,
    )


def create_feud_resolution_event(
    *,
    player_sect_id: uuid.UUID,
    rival_sect_id: uuid.UUID,
    rival_sect_name: str,
    resolution: FeudResolution,
    occurred_at: datetime,
    event_id: uuid.UUID | None = None,
    initiator_agent_id: uuid.UUID | None = None,
    target_agent_id: uuid.UUID | None = None,
) -> Event:
    """Construct a canonical narrative Event for feud resolution."""
    eid = event_id or uuid.uuid4()
    participants: list[EventParticipant] = []
    if initiator_agent_id is not None:
        participants.append(
            EventParticipant(
                event_id=eid,
                agent_id=initiator_agent_id,
                role=EventParticipantRole.INITIATOR,
            )
        )
    if target_agent_id is not None:
        participants.append(
            EventParticipant(
                event_id=eid,
                agent_id=target_agent_id,
                role=EventParticipantRole.TARGET,
            )
        )

    severity = round(
        min(
            0.99,
            max(
                0.45,
                0.55
                + (abs(resolution.prestige_gain) / 60.0)
                + (resolution.disciple_progression_chance * 0.15),
            ),
        ),
        2,
    )
    outcome_label = resolution.outcome.replace("_", " ")
    context = {
        "system": "rival_sect_feud",
        "rival_sect_id": str(rival_sect_id),
        "rival_sect_name": rival_sect_name,
        "outcome": resolution.outcome,
        "prestige_gain": resolution.prestige_gain,
        "elder_progression_chance": resolution.elder_progression_chance,
        "disciple_progression_chance": resolution.disciple_progression_chance,
        "recruit_tier": resolution.recruit_tier,
        "headline": f"Feud with {rival_sect_name} reaches {outcome_label}",
        "summary": (
            f"The feud with {rival_sect_name} concluded with a {outcome_label}. "
            f"Prestige shifted by {resolution.prestige_gain:+.1f}, "
            f"and new disciples now enter at {resolution.recruit_tier} standing."
        ),
        "public_recognition_delta": resolution.payload.get("public_recognition_delta", 0.0),
        "mission_progression": resolution.payload.get("mission_progression", {}),
        "payload": resolution.payload,
    }
    return Event(
        id=eid,
        sect_id=player_sect_id,
        event_type=EventType.CONFLICT,
        severity=severity,
        context=context,
        occurred_at=occurred_at,
        participants=participants,
    )


def create_feud_resolution_daily_event(
    *,
    player_sect_id: uuid.UUID,
    rival_sect_id: uuid.UUID,
    rival_sect_name: str,
    resolution: FeudResolution,
    occurred_at: datetime,
    simulation_date: date,
    event_id: uuid.UUID | None = None,
) -> RivalSectDailyEvent:
    """Construct an inter-sect RivalSectDailyEvent record for a resolved feud."""
    eid = event_id or uuid.uuid4()
    severity = round(
        min(
            0.99,
            max(
                0.45,
                0.55
                + (abs(resolution.prestige_gain) / 60.0)
                + (resolution.disciple_progression_chance * 0.15),
            ),
        ),
        2,
    )
    outcome_label = resolution.outcome.replace("_", " ")
    return RivalSectDailyEvent(
        id=eid,
        player_sect_id=player_sect_id,
        rival_sect_id=rival_sect_id,
        event_type=RivalSectEventType.FEUD,
        severity=severity,
        headline=f"Feud with {rival_sect_name} reaches {outcome_label}",
        summary=(
            f"The feud with {rival_sect_name} concluded with a {outcome_label}. "
            f"Prestige shifted by {resolution.prestige_gain:+.1f}, "
            f"and new disciples now enter at {resolution.recruit_tier} standing."
        ),
        payload=resolution.payload,
        occurred_at=occurred_at,
        simulation_date=simulation_date,
    )


def derive_prestige_contest_profile(
    *,
    public_recognition: float,
    rival_pressure: float,
) -> PrestigeContestProfile:
    """Project bounded public contest benefits from canonical recognition signals."""
    recognition = max(0.0, min(float(public_recognition), 100.0))
    pressure = max(0.0, min(float(rival_pressure), 1.0))
    signal = recognition + (pressure * 20.0)
    if signal >= 75.0:
        tier = RecruitmentTier.RENOWNED
        multiplier = 1.5
    elif signal >= 40.0:
        tier = RecruitmentTier.REGIONAL
        multiplier = 1.25
    else:
        tier = RecruitmentTier.LOCAL
        multiplier = 1.0
    return PrestigeContestProfile(prestige_multiplier=multiplier, recruitment_tier=tier)


def derive_disposition(relation_score: int) -> RivalSectDisposition:
    if relation_score >= 45:
        return RivalSectDisposition.ALLIED
    if relation_score <= -45:
        return RivalSectDisposition.HOSTILE
    if abs(relation_score) >= 20:
        return RivalSectDisposition.COMPETITIVE
    return RivalSectDisposition.NEUTRAL


def generate_daily_rival_events(
    *,
    player_sect_id: uuid.UUID,
    rival_sect: RivalSect,
    relation: InterSectRelation,
    sect_qi_current: float,
    now: datetime,
) -> list[RivalSectDailyEvent]:
    """Deterministically generate inter-sect events from stable rival state."""
    events: list[RivalSectDailyEvent] = []

    diplomacy_pressure = max(relation.trade_openness, relation.trust_score / 100)
    if relation.relation_score >= 15 or diplomacy_pressure >= 0.55:
        severity = round(min(0.25 + diplomacy_pressure * 0.45, 0.82), 2)
        events.append(
            RivalSectDailyEvent(
                id=uuid.uuid4(),
                player_sect_id=player_sect_id,
                rival_sect_id=rival_sect.id,
                event_type=RivalSectEventType.DIPLOMACY,
                severity=severity,
                headline=f"{rival_sect.name} sends an envoy",
                summary=(
                    'A diplomatic exchange tests whether rivalry can be softened '
                    'without yielding advantage.'
                ),
                payload={"trust_score": relation.trust_score, "doctrine": rival_sect.doctrine},
                occurred_at=now,
            )
        )

    trade_signal = ((relation.trade_openness + rival_sect.commerce) / 2.0) + min(
        sect_qi_current / 5000.0, 0.35
    )
    if trade_signal >= 0.65:
        severity = round(min(0.3 + trade_signal * 0.35, 0.78), 2)
        events.append(
            RivalSectDailyEvent(
                id=uuid.uuid4(),
                player_sect_id=player_sect_id,
                rival_sect_id=rival_sect.id,
                event_type=RivalSectEventType.TRADE,
                severity=severity,
                headline=f"{rival_sect.name} opens a trade exchange",
                summary=(
                    'Caravans, medicines, and manuals move under careful watch as'
                    ' both sects seek leverage through commerce.'
                ),
                payload={
                    "commerce": rival_sect.commerce,
                    "qi_market_pressure": round(trade_signal, 4),
                },
                occurred_at=now,
            )
        )

    espionage_signal = (rival_sect.cunning * 0.6) + (relation.espionage_pressure * 0.4)
    if relation.relation_score <= 15 and espionage_signal >= 0.45:
        severity = round(min(0.35 + espionage_signal * 0.45, 0.92), 2)
        events.append(
            RivalSectDailyEvent(
                id=uuid.uuid4(),
                player_sect_id=player_sect_id,
                rival_sect_id=rival_sect.id,
                event_type=RivalSectEventType.ESPIONAGE,
                severity=severity,
                headline=f"{rival_sect.name} probes the sect's defenses",
                summary=(
                    'Informants, disguised disciples, and hidden buyers test the '
                    "sect's seams for exploitable weakness."
                ),
                payload={
                    "cunning": rival_sect.cunning,
                    "espionage_pressure": relation.espionage_pressure,
                },
                occurred_at=now,
            )
        )

    competition_signal = max(relation.competition_focus, rival_sect.martial_pressure)
    if competition_signal >= 0.4:
        severity = round(min(0.28 + competition_signal * 0.5, 0.88), 2)
        contest_profile = derive_prestige_contest_profile(
            public_recognition=relation.relation_score,
            rival_pressure=competition_signal,
        )
        events.append(
            RivalSectDailyEvent(
                id=uuid.uuid4(),
                player_sect_id=player_sect_id,
                rival_sect_id=rival_sect.id,
                event_type=RivalSectEventType.COMPETITION,
                severity=severity,
                headline=f"{rival_sect.name} issues a public challenge",
                summary=(
                    'Prestige is contested through duels, recruitment pressure, a'
                    'nd visible tests of sect discipline.'
                ),
                payload={
                    "martial_pressure": rival_sect.martial_pressure,
                    "competition_focus": relation.competition_focus,
                    "prestige_multiplier": contest_profile.prestige_multiplier,
                    "recruitment_tier": contest_profile.recruitment_tier.value,
                },
                occurred_at=now,
            )
        )

    retaliation_signal = max(relation.espionage_pressure, relation.competition_focus) + (
        0.15 if relation.relation_score <= 0 else 0.0
    )
    if relation.relation_score <= -20 and retaliation_signal >= 0.55:
        severity = round(min(0.34 + retaliation_signal * 0.48, 0.96), 2)
        events.append(
            RivalSectDailyEvent(
                id=uuid.uuid4(),
                player_sect_id=player_sect_id,
                rival_sect_id=rival_sect.id,
                event_type=RivalSectEventType.RETALIATION,
                severity=severity,
                headline=f"{rival_sect.name} retaliates against the sect's recent pressure",
                summary=(
                    'Covert probes, retaliatory duels, and private accusations no'
                    'w turn rivalry into a visible counter-attack.'
                ),
                payload={
                    "espionage_pressure": relation.espionage_pressure,
                    "competition_focus": relation.competition_focus,
                    "retaliation_signal": round(retaliation_signal, 4),
                },
                occurred_at=now,
            )
        )

    feud_signal = (max(relation.espionage_pressure, relation.competition_focus) * 0.8) + (
        abs(relation.relation_score) / 110.0
    )
    if relation.relation_score <= -45 and feud_signal >= 0.8:
        severity = round(min(0.42 + feud_signal * 0.45, 0.98), 2)
        events.append(
            RivalSectDailyEvent(
                id=uuid.uuid4(),
                player_sect_id=player_sect_id,
                rival_sect_id=rival_sect.id,
                event_type=RivalSectEventType.FEUD,
                severity=severity,
                headline=(
                    f"A public feud with {rival_sect.name} now defines the sect's daily reputation"
                ),
                summary=(
                    'The rivalry has moved beyond whispers into a public feud ove'
                    'r standing, honor, and doctrine.'
                ),
                payload={
                    "relation_score": relation.relation_score,
                    "feud_signal": round(feud_signal, 4),
                    "retaliation_active": True,
                },
                occurred_at=now,
            )
        )

    conflict_signal = (max(relation.espionage_pressure, relation.competition_focus) * 0.9) + (
        abs(relation.relation_score) / 90.0
    )
    if relation.relation_score <= -65 and conflict_signal >= 0.9:
        severity = round(min(0.5 + conflict_signal * 0.42, 0.99), 2)
        events.append(
            RivalSectDailyEvent(
                id=uuid.uuid4(),
                player_sect_id=player_sect_id,
                rival_sect_id=rival_sect.id,
                event_type=RivalSectEventType.CONFLICT,
                severity=severity,
                headline=f"The rivalry with {rival_sect.name} now erupts into a sect-wide conflict",
                summary=(
                    'Long-standing hostility, public embarrassment, and retaliato'
                    'ry pressure now push the feud into open structural conflict.'
                ),
                payload={
                    "relation_score": relation.relation_score,
                    "conflict_signal": round(conflict_signal, 4),
                    "public_friction": True,
                },
                occurred_at=now,
            )
        )

    return sorted(events, key=lambda event: (-event.severity, event.event_type, str(event.id)))


def generate_agent_interactions(event: RivalSectDailyEvent) -> list[AgentInteraction]:
    """Translate a rival-sect daily event into agent-scale response hooks."""
    mapping: dict[RivalSectEventType, tuple[AgentInteractionType, str, float]] = {
        RivalSectEventType.DIPLOMACY: (
            AgentInteractionType.ENVOY_MISSION,
            "Dispatch an envoy to answer the rival sect's overture",
            0.58,
        ),
        RivalSectEventType.TRADE: (
            AgentInteractionType.TRADE_ESCORT,
            "Assign trusted disciples to guard and evaluate the exchange caravan",
            0.62,
        ),
        RivalSectEventType.ESPIONAGE: (
            AgentInteractionType.COUNTER_INTELLIGENCE,
            "Deploy watchers and bait channels to expose infiltrators",
            0.83,
        ),
        RivalSectEventType.COMPETITION: (
            AgentInteractionType.TOURNAMENT_DUEL,
            "Select champions for a prestige duel before both sects",
            0.71,
        ),
        RivalSectEventType.RETALIATION: (
            AgentInteractionType.COUNTER_INTELLIGENCE,
            "Launch a counter-intelligence sweep and close the rival's retaliation route",
            0.9,
        ),
        RivalSectEventType.FEUD: (
            AgentInteractionType.TOURNAMENT_DUEL,
            "Prepare a public sect challenge and rally disciples to defend the feud's honor",
            0.96,
        ),
        RivalSectEventType.CONFLICT: (
            AgentInteractionType.TOURNAMENT_DUEL,
            (
                "Mobilize the sect's strongest champions and public leadershi"
                'p to contain a wider conflict'
            ),
            1.0,
        ),
    }
    interaction_type, title, priority = mapping[event.event_type]
    return [
        AgentInteraction(
            id=uuid.uuid4(),
            event_id=event.id,
            interaction_type=interaction_type,
            title=title,
            priority=priority,
            details={
                "headline": event.headline,
                "rival_sect_id": str(event.rival_sect_id),
                "severity": event.severity,
            },
        )
    ]
