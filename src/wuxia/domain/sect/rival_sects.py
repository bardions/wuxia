"""Rival sect domain models and deterministic daily interaction rules."""
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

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


class AgentInteractionType(StrEnum):
    ENVOY_MISSION = "envoy_mission"
    TRADE_ESCORT = "trade_escort"
    COUNTER_INTELLIGENCE = "counter_intelligence"
    TOURNAMENT_DUEL = "tournament_duel"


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
    payload: dict
    occurred_at: datetime


@dataclass(frozen=True)
class AgentInteraction:
    id: uuid.UUID
    event_id: uuid.UUID
    interaction_type: AgentInteractionType
    title: str
    priority: float
    details: dict = field(default_factory=dict)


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
                summary="A diplomatic exchange tests whether rivalry can be softened without yielding advantage.",
                payload={"trust_score": relation.trust_score, "doctrine": rival_sect.doctrine},
                occurred_at=now,
            )
        )

    trade_signal = ((relation.trade_openness + rival_sect.commerce) / 2.0) + min(sect_qi_current / 5000.0, 0.35)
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
                summary="Caravans, medicines, and manuals move under careful watch as both sects seek leverage through commerce.",
                payload={"commerce": rival_sect.commerce, "qi_market_pressure": round(trade_signal, 4)},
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
                summary="Informants, disguised disciples, and hidden buyers test the sect's seams for exploitable weakness.",
                payload={"cunning": rival_sect.cunning, "espionage_pressure": relation.espionage_pressure},
                occurred_at=now,
            )
        )

    competition_signal = max(relation.competition_focus, rival_sect.martial_pressure)
    if competition_signal >= 0.4:
        severity = round(min(0.28 + competition_signal * 0.5, 0.88), 2)
        events.append(
            RivalSectDailyEvent(
                id=uuid.uuid4(),
                player_sect_id=player_sect_id,
                rival_sect_id=rival_sect.id,
                event_type=RivalSectEventType.COMPETITION,
                severity=severity,
                headline=f"{rival_sect.name} issues a public challenge",
                summary="Prestige is contested through duels, recruitment pressure, and visible tests of sect discipline.",
                payload={"martial_pressure": rival_sect.martial_pressure, "competition_focus": relation.competition_focus},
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