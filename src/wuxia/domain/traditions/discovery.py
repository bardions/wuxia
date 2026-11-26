"""Tradition discovery: the simulation alone decides when a pattern has become a tradition.

Inputs are canonical facts (value profiles, behavior counts, events). There is no way to pick,
name or grant a tradition; culture packs are consulted only afterwards, for wording.
"""

from __future__ import annotations

import dataclasses
import uuid
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from wuxia.domain.events.models import (
    RECORD_REVIEW_EVENT_TYPES,
    Event,
    EventParticipant,
    EventParticipantRole,
    EventType,
)
from wuxia.domain.sect.models import SectIdentitySummary
from wuxia.domain.traditions.models import (
    NATIVE_GROUP,
    PRACTICES,
    THEMES,
    OriginTracking,
    PatternSignature,
    TraditionLedger,
    TraditionRecord,
    TraditionStage,
)

TRADITION_NAMESPACE = uuid.UUID("3b8e5d1c-7a24-4f0b-b6a9-5e0c8d7f2a14")

CARRIER_VALUE = 60
MIN_CARRIERS = 2
MIN_CARRIER_SHARE_PCT = 30
SECONDARY_MEAN = 65
MIN_EVENTS = 2
MIN_SHARE_PERMILLE = 250
EMERGE_DAYS = 3
EMERGE_STRENGTH = 20
ESTABLISH_DAYS = 8
ESTABLISH_STRENGTH = 45
ESTABLISH_CONTRIBUTORS = 3
DECAY_PER_QUIET_DAY = 2
MAX_STRENGTH = 100
_EVENT_SEVERITY = {
    TraditionStage.EMERGING: 0.4,
    TraditionStage.ESTABLISHED: 0.6,
    TraditionStage.FADED: 0.3,
}


@dataclass(frozen=True)
class AgentFacts:
    agent_id: uuid.UUID
    values: tuple[tuple[str, int], ...]
    behaviors: tuple[tuple[str, int], ...] = ()
    origin: str | None = None  # opaque provenance group, e.g. an origin sect id; None = native

    @classmethod
    def of(
        cls,
        agent_id: uuid.UUID,
        values: Mapping[str, int],
        behaviors: Mapping[str, int] | None = None,
        origin: str | None = None,
    ) -> AgentFacts:
        return cls(
            agent_id,
            tuple(sorted(values.items())),
            tuple(sorted((behaviors or {}).items())),
            origin,
        )

    def value_of(self, axis: str) -> int:
        return dict(self.values).get(axis, 0)

    @property
    def group(self) -> str:
        return self.origin or NATIVE_GROUP


@dataclass(frozen=True)
class EventFact:
    event_id: uuid.UUID
    event_type: EventType
    participants: tuple[uuid.UUID, ...]


@dataclass(frozen=True)
class TraditionFacts:
    """One day's window of canonical facts about a sect, supplied by the caller."""

    day: int
    agents: tuple[AgentFacts, ...]
    events: tuple[EventFact, ...] = ()


@dataclass(frozen=True)
class Candidate:
    signature: PatternSignature
    carriers: tuple[tuple[uuid.UUID, str], ...]
    event_ids: tuple[uuid.UUID, ...]


@dataclass(frozen=True)
class TraditionTransition:
    day: int
    key: str
    signature: PatternSignature
    previous: TraditionStage | None
    stage: TraditionStage
    strength: int
    origin: OriginTracking


@dataclass(frozen=True)
class TraditionOutcome:
    ledger: TraditionLedger
    transitions: tuple[TraditionTransition, ...]


def _level(permille: int) -> int:
    return 3 if permille >= 500 else 2 if permille >= 350 else 1


def _value_level(mean: int) -> int:
    return 3 if mean >= 85 else 2 if mean >= 72 else 1


def _top(counts: Counter[str], limit: int = 2) -> tuple[tuple[str, int], ...]:
    total = sum(counts.values())
    if not total:
        return ()
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return tuple(
        (name, _level(count * 1000 // total))
        for name, count in ranked[:limit]
        if count * 1000 // total >= MIN_SHARE_PERMILLE
    )


def derive_candidates(facts: TraditionFacts) -> tuple[Candidate, ...]:
    """Patterns present today: one candidate per shared value, needing all three channels."""
    agents = sorted(facts.agents, key=lambda a: str(a.agent_id))
    candidates: list[Candidate] = []
    for axis in THEMES:
        carriers = [a for a in agents if a.value_of(axis) >= CARRIER_VALUE]
        if len(carriers) < MIN_CARRIERS or len(carriers) * 100 < MIN_CARRIER_SHARE_PCT * len(
            agents
        ):
            continue
        mean = sum(a.value_of(axis) for a in carriers) // len(carriers)
        value = [(axis, _value_level(mean))]
        others = [
            (sum(a.value_of(o) for a in carriers) // len(carriers), o) for o in THEMES if o != axis
        ]
        mean_other, other = max(others, key=lambda t: (t[0], [-ord(c) for c in t[1]]))
        if mean_other >= SECONDARY_MEAN:
            value.append((other, _value_level(mean_other)))

        behaviors: Counter[str] = Counter()
        for agent in carriers:
            for kind, count in agent.behaviors:
                if kind in PRACTICES and count > 0:
                    behaviors[kind] += count
        carrier_ids = {a.agent_id for a in carriers}
        around = [
            event
            for event in facts.events
            if carrier_ids & set(event.participants)
            and event.event_type not in RECORD_REVIEW_EVENT_TYPES
        ]
        events = Counter(e.event_type.value for e in around)
        if len(around) < MIN_EVENTS or not behaviors:
            continue
        behavior_channel, event_channel = _top(behaviors), _top(events)
        if not behavior_channel or not event_channel:
            continue
        signature = PatternSignature.of(tuple(value), behavior_channel, event_channel)
        evidence = sorted(
            (e.event_id for e in around if e.event_type.value == signature.dominant_event), key=str
        )
        candidates.append(
            Candidate(signature, tuple((a.agent_id, a.group) for a in carriers), tuple(evidence))
        )
    return tuple(sorted(candidates, key=lambda c: c.signature.core_id))


def _next_stage(
    previous: TraditionStage,
    strength: int,
    observation_days: int,
    contributors: int,
    observed: bool,
) -> TraditionStage:
    if previous in (TraditionStage.EMERGING, TraditionStage.ESTABLISHED) and strength == 0:
        return TraditionStage.FADED
    if previous is TraditionStage.FADED and not observed:
        return TraditionStage.FADED
    if (
        observation_days >= ESTABLISH_DAYS
        and strength >= ESTABLISH_STRENGTH
        and contributors >= ESTABLISH_CONTRIBUTORS
    ):
        return TraditionStage.ESTABLISHED
    if previous is TraditionStage.ESTABLISHED:
        return TraditionStage.ESTABLISHED
    if observation_days >= EMERGE_DAYS and strength >= EMERGE_STRENGTH:
        return TraditionStage.EMERGING
    if previous in (TraditionStage.EMERGING, TraditionStage.FADED):
        return previous
    return TraditionStage.CANDIDATE


def _parent_key(existing: Sequence[TraditionRecord], signature: PatternSignature) -> str | None:
    related = [
        r.core_id
        for r in existing
        if r.signature.anchor_value == signature.anchor_value
        and r.core_id != signature.core_id
        and (
            r.signature.dominant_behavior == signature.dominant_behavior
            or r.signature.dominant_event == signature.dominant_event
        )
    ]
    return f"pattern:{min(related)}" if related else None


class TraditionDiscovery:
    """Advances a ledger by one day of facts. Replaying the same days gives the same ledger."""

    def evaluate(self, ledger: TraditionLedger, facts: TraditionFacts) -> TraditionOutcome:
        if ledger.last_processed_day is not None and facts.day <= ledger.last_processed_day:
            return TraditionOutcome(ledger, ())

        existing = {r.core_id: r for r in ledger.records}
        observed = {c.signature.core_id: c for c in derive_candidates(facts)}
        updated: dict[str, TraditionRecord] = {}
        transitions: list[TraditionTransition] = []

        for core_id in sorted(set(existing) | set(observed)):
            before, candidate = existing.get(core_id), observed.get(core_id)
            if candidate is None:
                assert before is not None
                record = dataclasses.replace(
                    before, strength=max(0, before.strength - DECAY_PER_QUIET_DAY)
                )
            elif before is None:
                record = TraditionRecord(
                    signature=candidate.signature,
                    stage=TraditionStage.CANDIDATE,
                    strength=min(MAX_STRENGTH, candidate.signature.gain),
                    first_day=facts.day,
                    last_day=facts.day,
                    observation_days=1,
                    signature_changes=0,
                    origin=OriginTracking.begin(
                        facts.day,
                        candidate.carriers,
                        candidate.event_ids,
                        _parent_key(ledger.records, candidate.signature),
                    ),
                )
            else:
                record = dataclasses.replace(
                    before,
                    signature=candidate.signature,
                    strength=min(MAX_STRENGTH, before.strength + candidate.signature.gain),
                    last_day=facts.day,
                    observation_days=before.observation_days + 1,
                    signature_changes=before.signature_changes
                    + (before.signature.id != candidate.signature.id),
                    origin=before.origin.observe(facts.day, candidate.carriers),
                )
            stage = _next_stage(
                before.stage if before else TraditionStage.CANDIDATE,
                record.strength,
                record.observation_days,
                len(record.origin.contributor_ids),
                candidate is not None,
            )
            record = dataclasses.replace(record, stage=stage)
            previous = before.stage if before else None
            if stage is not previous and stage is not TraditionStage.CANDIDATE:
                transitions.append(
                    TraditionTransition(
                        facts.day,
                        record.key,
                        record.signature,
                        previous,
                        stage,
                        record.strength,
                        record.origin,
                    )
                )
            if record.stage is TraditionStage.CANDIDATE and record.strength == 0:
                continue
            updated[core_id] = record

        return TraditionOutcome(
            TraditionLedger(tuple(updated[k] for k in sorted(updated)), facts.day),
            tuple(transitions),
        )

    def replay(self, days: Sequence[TraditionFacts]) -> TraditionOutcome:
        ledger: TraditionLedger = TraditionLedger()
        transitions: list[TraditionTransition] = []
        for facts in sorted(days, key=lambda f: f.day):
            outcome = self.evaluate(ledger, facts)
            ledger = outcome.ledger
            transitions.extend(outcome.transitions)
        return TraditionOutcome(ledger, tuple(transitions))


def build_discovery_event(
    sect_id: uuid.UUID, transition: TraditionTransition, *, now: datetime
) -> Event:
    """Canonical, name-free event for the outbox; the existing DISCOVERY type carries it."""
    event_id = uuid.uuid5(
        TRADITION_NAMESPACE, f"{sect_id}:{transition.signature.core_id}:{transition.stage.value}"
    )
    sig, origin = transition.signature, transition.origin
    return Event(
        id=event_id,
        sect_id=sect_id,
        event_type=EventType.DISCOVERY,
        severity=_EVENT_SEVERITY[transition.stage],
        context={
            "system": "tradition",
            "tradition_key": transition.key,
            "signature_id": sig.id,
            "stage": transition.stage.value,
            "anchor_value": sig.anchor_value,
            "dominant_behavior": sig.dominant_behavior,
            "dominant_event": sig.dominant_event,
            "origin_groups": list(origin.groups),
            "cross_origin": origin.is_cross_origin,
            "parent_key": origin.parent_key,
            "day": transition.day,
        },
        occurred_at=now,
        participants=[
            EventParticipant(event_id, founder, EventParticipantRole.INITIATOR)
            for founder in origin.founders
        ],
    )


def with_discovered_traditions(
    summary: SectIdentitySummary, transitions: Sequence[TraditionTransition]
) -> SectIdentitySummary:
    """Record emerged traditions in the sect identity's existing `discovered_traditions` list."""
    keys = {
        t.key
        for t in transitions
        if t.stage in (TraditionStage.EMERGING, TraditionStage.ESTABLISHED)
    }
    merged = tuple(sorted(set(summary.discovered_traditions) | keys))
    return dataclasses.replace(summary, discovered_traditions=merged)
