"""
Inter-sect diplomacy treaty contracts, lifecycle state machine, and regional influence
engine (ALPHA-24).

Treaty Lifecycle:
  PROPOSED -> ACTIVE -> FULFILLED (on clean expiry)
                     -> BREACHED  (on covert/hostile aggression)
                     -> EXPIRED   (on unaccepted timeout)
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from wuxia.domain.sect.models import SectMasteryKind


class TreatyKind(StrEnum):
    NON_AGGRESSION_PACT = "non_aggression_pact"
    TRADE_AGREEMENT = "trade_agreement"
    RESEARCH_UNION = "research_union"
    DEFENSIVE_ALLIANCE = "defensive_alliance"


class TreatyStatus(StrEnum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    FULFILLED = "fulfilled"
    BREACHED = "breached"
    EXPIRED = "expired"


_TREATY_MIN_TRUST: dict[TreatyKind, int] = {
    TreatyKind.NON_AGGRESSION_PACT: -10,
    TreatyKind.TRADE_AGREEMENT: 15,
    TreatyKind.RESEARCH_UNION: 25,
    TreatyKind.DEFENSIVE_ALLIANCE: 45,
}

_TREATY_FULFILLMENT_PRESTIGE: dict[TreatyKind, float] = {
    TreatyKind.NON_AGGRESSION_PACT: 25.0,
    TreatyKind.TRADE_AGREEMENT: 50.0,
    TreatyKind.RESEARCH_UNION: 75.0,
    TreatyKind.DEFENSIVE_ALLIANCE: 120.0,
}


@dataclass(frozen=True)
class TreatySpec:
    id: uuid.UUID
    kind: TreatyKind
    initiator_sect_id: uuid.UUID
    target_sect_id: uuid.UUID
    status: TreatyStatus
    proposed_at: datetime
    signed_at: datetime | None
    expires_at: datetime
    duration_days: int
    shared_mastery: SectMasteryKind | None = None
    trade_yield_bonus: float = 0.0
    breach_penalty_score: int = 50
    breached_by_sect_id: uuid.UUID | None = None
    breached_at: datetime | None = None
    fulfilled_at: datetime | None = None
    notes: str = ""


@dataclass(frozen=True)
class TreatyEvaluationResult:
    treaty: TreatySpec
    status_changed: bool
    trust_delta: int
    relation_delta: int
    prestige_delta: float
    narrative: str


def propose_treaty(
    *,
    treaty_id: uuid.UUID | None = None,
    kind: TreatyKind,
    initiator_sect_id: uuid.UUID,
    target_sect_id: uuid.UUID,
    current_trust: int,
    now: datetime,
    duration_days: int = 30,
    shared_mastery: SectMasteryKind | None = None,
) -> TreatySpec:
    """
    Propose a new diplomatic treaty. Validates minimum trust requirement.
    """
    tid = treaty_id or uuid.uuid4()
    min_trust = _TREATY_MIN_TRUST[kind]
    if current_trust < min_trust:
        raise ValueError(
            f"Cannot propose {kind.value}: requires trust >= {min_trust}, "
            f"current trust is {current_trust}."
        )

    # Convert duration to seconds for exact timedelta
    expires = datetime.fromtimestamp(now.timestamp() + (duration_days * 86400), tz=now.tzinfo)

    return TreatySpec(
        id=tid,
        kind=kind,
        initiator_sect_id=initiator_sect_id,
        target_sect_id=target_sect_id,
        status=TreatyStatus.ACTIVE,  # Accepted upon valid trust & proposal in core loop
        proposed_at=now,
        signed_at=now,
        expires_at=expires,
        duration_days=duration_days,
        shared_mastery=shared_mastery,
        trade_yield_bonus=0.15 if kind == TreatyKind.TRADE_AGREEMENT else 0.0,
        breach_penalty_score=50 if kind != TreatyKind.DEFENSIVE_ALLIANCE else 80,
        notes=f"Active {kind.value} valid for {duration_days} days.",
    )


def evaluate_treaty_breach(
    treaty: TreatySpec,
    *,
    aggressor_sect_id: uuid.UUID,
    hostile_event_type: str,  # "espionage", "retaliation", "conflict", "betrayal"
    occurred_at: datetime,
) -> TreatyEvaluationResult:
    """
    Evaluate a hostile breach of an active treaty.
    """
    if treaty.status != TreatyStatus.ACTIVE:
        return TreatyEvaluationResult(
            treaty=treaty,
            status_changed=False,
            trust_delta=0,
            relation_delta=0,
            prestige_delta=0.0,
            narrative="Treaty is not active; no breach recorded.",
        )

    if aggressor_sect_id not in (treaty.initiator_sect_id, treaty.target_sect_id):
        return TreatyEvaluationResult(
            treaty=treaty,
            status_changed=False,
            trust_delta=0,
            relation_delta=0,
            prestige_delta=0.0,
            narrative="Aggressor is not a signatory to this treaty.",
        )

    updated = TreatySpec(
        id=treaty.id,
        kind=treaty.kind,
        initiator_sect_id=treaty.initiator_sect_id,
        target_sect_id=treaty.target_sect_id,
        status=TreatyStatus.BREACHED,
        proposed_at=treaty.proposed_at,
        signed_at=treaty.signed_at,
        expires_at=treaty.expires_at,
        duration_days=treaty.duration_days,
        shared_mastery=treaty.shared_mastery,
        trade_yield_bonus=0.0,
        breach_penalty_score=treaty.breach_penalty_score,
        breached_by_sect_id=aggressor_sect_id,
        breached_at=occurred_at,
        fulfilled_at=None,
        notes=(
            f"Breached by {aggressor_sect_id} via {hostile_event_type} "
            f"on {occurred_at.isoformat()}."
        ),
    )

    trust_penalty = -treaty.breach_penalty_score
    relation_penalty = -int(treaty.breach_penalty_score * 0.8)
    prestige_loss = -50.0

    narrative = (
        f"The {treaty.kind.value.replace('_', ' ')} was perfidiously breached "
        f"through {hostile_event_type}. "
        f"Trust collapsed by {abs(trust_penalty)} points and public prestige suffered."
    )

    return TreatyEvaluationResult(
        treaty=updated,
        status_changed=True,
        trust_delta=trust_penalty,
        relation_delta=relation_penalty,
        prestige_delta=prestige_loss,
        narrative=narrative,
    )


def evaluate_treaty_lifecycle(
    treaty: TreatySpec,
    *,
    now: datetime,
) -> TreatyEvaluationResult:
    """
    Evaluate treaty expiration and clean fulfillment.
    """
    if treaty.status != TreatyStatus.ACTIVE:
        return TreatyEvaluationResult(
            treaty=treaty,
            status_changed=False,
            trust_delta=0,
            relation_delta=0,
            prestige_delta=0.0,
            narrative="Treaty is already finalized.",
        )

    if now < treaty.expires_at:
        return TreatyEvaluationResult(
            treaty=treaty,
            status_changed=False,
            trust_delta=0,
            relation_delta=0,
            prestige_delta=0.0,
            narrative=f"Treaty remains active until {treaty.expires_at.isoformat()}.",
        )

    # Clean fulfillment
    fulfilled = TreatySpec(
        id=treaty.id,
        kind=treaty.kind,
        initiator_sect_id=treaty.initiator_sect_id,
        target_sect_id=treaty.target_sect_id,
        status=TreatyStatus.FULFILLED,
        proposed_at=treaty.proposed_at,
        signed_at=treaty.signed_at,
        expires_at=treaty.expires_at,
        duration_days=treaty.duration_days,
        shared_mastery=treaty.shared_mastery,
        trade_yield_bonus=treaty.trade_yield_bonus,
        breach_penalty_score=treaty.breach_penalty_score,
        breached_by_sect_id=None,
        breached_at=None,
        fulfilled_at=now,
        notes=f"Successfully fulfilled across all {treaty.duration_days} days.",
    )

    prestige_gain = _TREATY_FULFILLMENT_PRESTIGE[treaty.kind]
    trust_bonus = 15
    relation_bonus = 12

    narrative = (
        f"The {treaty.kind.value.replace('_', ' ')} reached its honorable conclusion. "
        f"Both sects gained +{prestige_gain:.1f} prestige and deepened mutual trust "
        f"(+{trust_bonus})."
    )

    return TreatyEvaluationResult(
        treaty=fulfilled,
        status_changed=True,
        trust_delta=trust_bonus,
        relation_delta=relation_bonus,
        prestige_delta=prestige_gain,
        narrative=narrative,
    )


# ---------------------------------------------------------------------------
# Regional Landmark & Influence Map
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RegionalLandmark:
    id: uuid.UUID
    name: str
    region_name: str
    dominant_affinity: SectMasteryKind
    base_prestige_gravity: float = 100.0


@dataclass(frozen=True)
class RegionalInfluenceMap:
    landmark_id: uuid.UUID
    landmark_name: str
    sect_influence_shares: dict[uuid.UUID, float]  # sect_id -> normalized percentage (0.0 to 100.0)
    dominant_sect_id: uuid.UUID | None
    status: str  # "dominant", "contested", "unclaimed"
    calculated_at: datetime


def calculate_regional_influence(
    *,
    landmark: RegionalLandmark,
    sect_prestige: dict[uuid.UUID, float],
    active_treaties: list[TreatySpec] | None = None,
    tournament_wins: dict[uuid.UUID, int] | None = None,
    now: datetime,
) -> RegionalInfluenceMap:
    """
    Deterministic Regional Influence Formulation:
    RawScore = (Prestige / 50.0) + (ActiveTreatyCount * 12.0) + (TournamentWins * 20.0)
    """
    treaties = active_treaties or []
    tourneys = tournament_wins or {}

    # Count active treaties per sect
    treaty_counts: dict[uuid.UUID, int] = {}
    for t in treaties:
        if t.status == TreatyStatus.ACTIVE:
            treaty_counts[t.initiator_sect_id] = treaty_counts.get(t.initiator_sect_id, 0) + 1
            treaty_counts[t.target_sect_id] = treaty_counts.get(t.target_sect_id, 0) + 1

    raw_scores: dict[uuid.UUID, float] = {}
    for sect_id, prest in sect_prestige.items():
        t_count = treaty_counts.get(sect_id, 0)
        t_wins = tourneys.get(sect_id, 0)
        score = (max(0.0, prest) / 50.0) + (t_count * 12.0) + (t_wins * 20.0)
        if score > 0:
            raw_scores[sect_id] = score

    total_score = sum(raw_scores.values())
    if total_score <= 0.0:
        return RegionalInfluenceMap(
            landmark_id=landmark.id,
            landmark_name=landmark.name,
            sect_influence_shares={},
            dominant_sect_id=None,
            status="unclaimed",
            calculated_at=now,
        )

    shares: dict[uuid.UUID, float] = {}
    for sect_id, raw in raw_scores.items():
        shares[sect_id] = round((raw / total_score) * 100.0, 2)

    # Sort to determine dominance
    sorted_sects = sorted(shares.items(), key=lambda item: item[1], reverse=True)
    top_sect_id, top_share = sorted_sects[0]

    if top_share >= 50.0 and (len(sorted_sects) == 1 or top_share - sorted_sects[1][1] >= 15.0):
        status = "dominant"
        dominant_id = top_sect_id
    else:
        status = "contested"
        dominant_id = None

    return RegionalInfluenceMap(
        landmark_id=landmark.id,
        landmark_name=landmark.name,
        sect_influence_shares=shares,
        dominant_sect_id=dominant_id,
        status=status,
        calculated_at=now,
    )
