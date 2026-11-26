"""Tradition emergence: simulation decides formation from value, behavior and event patterns."""

from __future__ import annotations

import ast
import copy
import hashlib
import inspect
import json
import os
import random
import subprocess
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from wuxia.application.tradition_rendering import (
    missing_tradition_fragments,
    render_tradition,
)
from wuxia.domain.culture import PackLoader, PackValidationError
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.culture.voice import banned_matches
from wuxia.domain.events.models import (
    RECORD_REVIEW_EVENT_TYPES,
    EventParticipantRole,
    EventType,
)
from wuxia.domain.sect.models import SectIdentitySummary
from wuxia.domain.traditions import (
    AgentFacts,
    EventFact,
    PatternSignature,
    TraditionDiscovery,
    TraditionFacts,
    TraditionLedger,
    TraditionStage,
    build_discovery_event,
    common_tradition_keys,
    derive_candidates,
    with_discovered_traditions,
)
from wuxia.domain.traditions import discovery as discovery_module
from wuxia.domain.traditions.discovery import (
    EMERGE_DAYS,
    ESTABLISH_CONTRIBUTORS,
    MIN_CARRIERS,
    SECONDARY_MEAN,
)
from wuxia.domain.traditions.models import (
    OCCASIONS,
    PRACTICES,
    THEMES,
    OriginTracking,
    SignatureError,
    TraditionRecord,
    required_tradition_realizations,
)

ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = ROOT / "src" / "wuxia"
PACKS = ("wuxia", "nordic", "scholar", "great_river")
SECT = uuid.UUID(int=900)
NOW = datetime(2026, 1, 1, tzinfo=UTC)
GOLDEN_SIGNATURE = ("e44b85740f7c7a34", "24841dd79c530083")
GOLDEN_LEDGER_DIGEST = "83d5e97c5eb6bece0c86b397ca8245acd298f0b9803af945588186ba8f023b3a"


def _id(n: int) -> uuid.UUID:
    return uuid.UUID(int=n)


SAMPLE = PatternSignature.of(
    {"honor": 3, "order": 1}, {"challenge": 3}, {"conflict": 2, "ritual": 1}
)


def _agent(n: int, *, honor: int = 0, order: int = 0, behaviors=None, origin=None) -> AgentFacts:
    return AgentFacts.of(_id(n), {"honor": honor, "order": order}, behaviors or {}, origin=origin)


def village(day: int, *, extra=(), events=None, carriers=(1, 2, 3)) -> TraditionFacts:
    """Three honor-bound agents who mostly challenge and are mostly at conflicts."""
    agents = [_agent(n, honor=80, behaviors={"challenge": 2, "train": 1}) for n in carriers]
    agents += [_agent(4, honor=10), _agent(5, honor=20), *extra]
    if events is None:
        events = [
            EventFact(_id(100 + i), EventType.CONFLICT, (_id(1), _id(4))) for i in range(3)
        ] + [EventFact(_id(110), EventType.RITUAL, (_id(2),))]
    return TraditionFacts(day, tuple(agents), tuple(events))


def run(days, facts_for=village):
    return TraditionDiscovery().replay([facts_for(d) for d in days])


def ledger_digest(ledger: TraditionLedger) -> str:
    return hashlib.sha256(json.dumps(ledger.to_dict(), sort_keys=True).encode("utf-8")).hexdigest()


# --- PatternSignature -------------------------------------------------------------------------


def test_signature_is_canonical_and_stable() -> None:
    assert (SAMPLE.core_id, SAMPLE.id) == GOLDEN_SIGNATURE
    shuffled = PatternSignature.of(
        {"honor": 3, "order": 1}, {"challenge": 3}, {"ritual": 1, "conflict": 2}
    )
    assert shuffled == SAMPLE and shuffled.id == SAMPLE.id
    assert SAMPLE.key == f"pattern:{SAMPLE.core_id}"
    assert (SAMPLE.anchor_value, SAMPLE.dominant_behavior, SAMPLE.dominant_event) == (
        "honor",
        "challenge",
        "conflict",
    )
    assert SAMPLE.gain == 3 + 3 + 2


def test_core_id_survives_level_drift_but_the_fingerprint_does_not() -> None:
    drifted = PatternSignature.of({"honor": 2}, {"challenge": 2, "train": 1}, {"conflict": 1})
    assert drifted.core_id == SAMPLE.core_id and drifted.id != SAMPLE.id
    other_anchor = PatternSignature.of({"order": 3, "honor": 1}, {"challenge": 3}, {"conflict": 2})
    assert other_anchor.core_id != SAMPLE.core_id


@pytest.mark.parametrize(
    "value, behavior, event",
    [
        ({}, {"train": 1}, {"conflict": 1}),
        ({"honor": 1}, {}, {"conflict": 1}),
        ({"honor": 1}, {"train": 1}, {}),
        ({"not_a_value": 1}, {"train": 1}, {"conflict": 1}),
        ({"honor": 1}, {"dance": 1}, {"conflict": 1}),
        ({"honor": 1}, {"train": 1}, {"party": 1}),
        ({"honor": 4}, {"train": 1}, {"conflict": 1}),
        ({"honor": 0}, {"train": 1}, {"conflict": 1}),
        ({"honor": 1, "order": 1, "faith": 1}, {"train": 1}, {"conflict": 1}),
    ],
)
def test_signatures_must_use_canonical_vocabulary_in_all_three_channels(
    value, behavior, event
) -> None:
    with pytest.raises(SignatureError):
        PatternSignature.of(value, behavior, event)


def test_signature_round_trips_and_versions() -> None:
    assert PatternSignature.from_dict(SAMPLE.to_dict()) == SAMPLE
    with pytest.raises(SignatureError):
        PatternSignature(SAMPLE.value, SAMPLE.behavior, SAMPLE.event, version=2)
    with pytest.raises(SignatureError):
        PatternSignature(SAMPLE.value, (("train", 1), ("meditate", 2)), SAMPLE.event)


# --- formation: all three channels are required ---------------------------------------------


def test_a_shared_value_with_matching_behavior_and_events_is_a_candidate() -> None:
    (candidate,) = derive_candidates(village(1))
    sig = candidate.signature
    assert sig.value == (("honor", 2),)
    assert sig.behavior == (("challenge", 3), ("train", 1))
    assert sig.event == (("conflict", 3), ("ritual", 1))
    assert [a for a, _ in candidate.carriers] == [_id(1), _id(2), _id(3)]
    assert candidate.event_ids == tuple(sorted((_id(100), _id(101), _id(102)), key=str))


def test_each_channel_is_necessary() -> None:
    no_events = village(1, events=[])
    assert derive_candidates(no_events) == ()
    one_event = village(1, events=[EventFact(_id(1), EventType.CONFLICT, (_id(1),))])
    assert derive_candidates(one_event) == ()
    no_behavior = TraditionFacts(
        1, tuple(_agent(n, honor=80) for n in (1, 2, 3)), village(1).events
    )
    assert derive_candidates(no_behavior) == ()
    no_value = TraditionFacts(
        1,
        tuple(_agent(n, honor=40, behaviors={"train": 2}) for n in (1, 2, 3)),
        village(1).events,
    )
    assert derive_candidates(no_value) == ()


def test_review_lifecycle_events_cannot_form_tradition_evidence() -> None:
    events = tuple(
        EventFact(_id(900 + index), event_type, (_id(1), _id(2)))
        for index, event_type in enumerate(
            sorted(RECORD_REVIEW_EVENT_TYPES, key=lambda item: item.value)
        )
    )

    assert derive_candidates(village(1, events=events)) == ()
    unrelated = [EventFact(_id(200 + i), EventType.TRADE, (_id(4), _id(5))) for i in range(4)]
    assert derive_candidates(village(1, events=unrelated)) == ()


def test_a_pattern_needs_several_carriers_and_a_real_share_of_the_sect() -> None:
    assert MIN_CARRIERS == 2
    assert derive_candidates(village(1, carriers=(1,))) == ()
    crowd = tuple(_agent(50 + n, honor=10) for n in range(10))
    diluted = village(1)
    diluted = TraditionFacts(1, diluted.agents + crowd, diluted.events)
    assert derive_candidates(diluted) == ()  # 3 of 15 carriers is under the share floor


def test_weak_shares_are_dropped_and_a_secondary_value_needs_a_real_mean() -> None:
    skewed = [
        _agent(n, honor=80, order=SECONDARY_MEAN - 6, behaviors={"challenge": 9, "train": 1})
        for n in (1, 2, 3)
    ]
    facts = TraditionFacts(1, tuple(skewed), village(1).events)
    (candidate,) = derive_candidates(facts)
    assert candidate.signature.value == (("honor", 2),)
    assert candidate.signature.behavior == (("challenge", 3),)
    shared = [_agent(n, honor=80, order=66, behaviors={"challenge": 2}) for n in (1, 2, 3)]
    honor = next(
        c
        for c in derive_candidates(TraditionFacts(1, tuple(shared), village(1).events))
        if c.signature.anchor_value == "honor"
    )
    assert honor.signature.value == (("honor", 2), ("order", 1))


def test_formation_ignores_input_order() -> None:
    base = village(1)
    rng = random.Random(3)
    for _ in range(10):
        agents, events = list(base.agents), list(base.events)
        rng.shuffle(agents)
        rng.shuffle(events)
        assert derive_candidates(TraditionFacts(1, tuple(agents), tuple(events))) == (
            derive_candidates(base)
        )


def test_several_shared_values_give_several_traditions_in_a_stable_order() -> None:
    agents = [
        AgentFacts.of(_id(n), {"honor": 80, "faith": 80}, {"challenge": 2, "meditate": 2})
        for n in (1, 2, 3)
    ]
    events = tuple(EventFact(_id(300 + i), EventType.RITUAL, (_id(1),)) for i in range(3))
    candidates = derive_candidates(TraditionFacts(1, tuple(agents), events))
    assert len(candidates) == 2
    ids = [c.signature.core_id for c in candidates]
    assert ids == sorted(ids)
    assert {c.signature.anchor_value for c in candidates} == {"honor", "faith"}


# --- discovery over time ---------------------------------------------------------------------


def test_a_tradition_emerges_then_is_established_on_fixed_days() -> None:
    outcome = run(range(1, 13))
    assert [(t.day, t.stage) for t in outcome.transitions] == [
        (EMERGE_DAYS, TraditionStage.EMERGING),
        (8, TraditionStage.ESTABLISHED),
    ]
    (record,) = outcome.ledger.records
    assert record.stage is TraditionStage.ESTABLISHED
    assert (record.first_day, record.last_day, record.observation_days) == (1, 12, 12)
    assert record.strength == 96
    assert outcome.ledger.last_processed_day == 12


def test_establishment_needs_enough_distinct_contributors() -> None:
    assert ESTABLISH_CONTRIBUTORS == 3
    two = run(range(1, 15), lambda d: village(d, carriers=(1, 2)))
    (record,) = two.ledger.records
    assert record.stage is TraditionStage.EMERGING
    assert [t.stage for t in two.transitions] == [TraditionStage.EMERGING]


def test_a_single_sighting_is_only_a_candidate_and_leaves_no_transition() -> None:
    outcome = run([1])
    assert outcome.transitions == ()
    assert outcome.ledger.records[0].stage is TraditionStage.CANDIDATE


def test_traditions_fade_when_the_pattern_stops_and_can_return() -> None:
    quiet = lambda d: village(d, events=[])  # noqa: E731
    days = list(range(1, 9))
    ledger = run(days).ledger
    discovery = TraditionDiscovery()
    stages = []
    for day in range(9, 70):
        outcome = discovery.evaluate(ledger, quiet(day))
        ledger = outcome.ledger
        stages += [(t.day, t.stage) for t in outcome.transitions]
    assert stages == [(40, TraditionStage.FADED)]
    assert ledger.records[0].strength == 0 and ledger.records[0].stage is TraditionStage.FADED
    back = []
    for day in range(70, 76):
        outcome = discovery.evaluate(ledger, village(day))
        ledger = outcome.ledger
        back += [(t.day, t.stage) for t in outcome.transitions]
    assert back == [(72, TraditionStage.EMERGING), (75, TraditionStage.ESTABLISHED)]


def test_a_one_off_pattern_is_forgotten_without_ever_becoming_a_tradition() -> None:
    discovery = TraditionDiscovery()
    ledger = discovery.evaluate(TraditionLedger(), village(1)).ledger
    for day in range(2, 8):
        ledger = discovery.evaluate(ledger, village(day, events=[])).ledger
    assert ledger.records == ()


def test_replay_is_idempotent_and_matches_incremental_evaluation() -> None:
    discovery = TraditionDiscovery()
    full = run(range(1, 13)).ledger
    ledger = TraditionLedger()
    for day in range(1, 13):
        ledger = discovery.evaluate(ledger, village(day)).ledger
        again = discovery.evaluate(ledger, village(day))
        assert again.ledger == ledger and again.transitions == ()
    assert ledger == full
    stale = discovery.evaluate(full, village(5))
    assert stale.ledger == full and stale.transitions == ()
    shuffled_days = [village(d) for d in range(1, 13)]
    random.Random(1).shuffle(shuffled_days)
    assert discovery.replay(shuffled_days).ledger == full


def test_the_ledger_digest_is_golden_and_independent_of_hash_seed() -> None:
    assert ledger_digest(run(range(1, 13)).ledger) == GOLDEN_LEDGER_DIGEST
    code = (
        "import hashlib, json, sys\n"
        f"sys.path.insert(0, {str(Path(__file__).parent)!r})\n"
        "from test_tradition_emergence import run, ledger_digest\n"
        "print(ledger_digest(run(range(1, 13)).ledger))\n"
    )
    digests = set()
    for seed in ("1", "2"):
        env = {**os.environ, "PYTHONHASHSEED": seed}
        digests.add(
            subprocess.run(
                [sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True
            ).stdout.strip()
        )
    assert digests == {GOLDEN_LEDGER_DIGEST}


def test_the_ledger_round_trips_through_plain_data() -> None:
    ledger = run(range(1, 13)).ledger
    restored = TraditionLedger.from_dict(json.loads(json.dumps(ledger.to_dict())))
    assert restored == ledger
    assert TraditionLedger.from_dict(TraditionLedger().to_dict()) == TraditionLedger()


# --- origin tracking -------------------------------------------------------------------------


def test_origin_records_first_day_founders_and_first_events() -> None:
    (record,) = run(range(1, 6)).ledger.records
    origin = record.origin
    assert origin.first_day == 1
    assert origin.founders == (_id(1), _id(2), _id(3))
    assert origin.first_event_ids == tuple(sorted((_id(100), _id(101), _id(102)), key=str))
    assert origin.groups == ("native",) and not origin.is_cross_origin
    assert origin.parent_key is None


def test_origin_stays_fixed_while_contributors_accumulate() -> None:
    def later(day: int) -> TraditionFacts:
        extra = (_agent(6, honor=90, behaviors={"challenge": 3}),) if day >= 4 else ()
        return village(day, extra=extra)

    (record,) = run(range(1, 8), later).ledger.records
    assert record.origin.founders == (_id(1), _id(2), _id(3))
    assert _id(6) in record.origin.contributor_ids
    assert record.origin.first_day == 1


def test_a_tradition_adopted_by_outsiders_becomes_cross_origin_with_dates() -> None:
    def mixed(day: int) -> TraditionFacts:
        extra = (
            (_agent(7, honor=85, behaviors={"challenge": 3}, origin="sect-x"),) if day >= 4 else ()
        )
        return village(day, extra=extra)

    (record,) = run(range(1, 8), mixed).ledger.records
    assert record.origin.origin_groups == (("native", 1), ("sect-x", 4))
    assert record.origin.is_cross_origin
    assert record.key == run(range(1, 8)).ledger.records[0].key  # same tradition, wider origin


def test_a_tradition_started_by_a_mixed_group_records_both_groups_on_day_one() -> None:
    extra = (_agent(8, honor=85, behaviors={"challenge": 3}, origin="sect-y"),)
    (record,) = run([1], lambda d: village(d, extra=extra)).ledger.records
    assert record.origin.origin_groups == (("native", 1), ("sect-y", 1))


def test_a_variant_of_an_existing_tradition_points_to_its_parent() -> None:
    def shifting(day: int) -> TraditionFacts:
        if day <= 6:
            return village(day)
        ritual_heavy = [
            EventFact(_id(400 + i), EventType.RITUAL, (_id(1), _id(2))) for i in range(4)
        ]
        return village(day, events=ritual_heavy)

    ledger = run(range(1, 11), shifting).ledger
    parent = next(r for r in ledger.records if r.signature.dominant_event == "conflict")
    child = next(r for r in ledger.records if r.signature.dominant_event == "ritual")
    assert child.origin.parent_key == parent.key
    assert parent.origin.parent_key is None


def test_origin_tracking_is_bounded_and_serializable() -> None:
    carriers = [(_id(n), "native") for n in range(200)]
    origin = OriginTracking.begin(1, carriers, [_id(500 + n) for n in range(20)])
    assert len(origin.founders) == 5 and len(origin.first_event_ids) == 5
    grown = origin.observe(2, [(_id(1000 + n), "far") for n in range(200)])
    assert len(grown.contributor_ids) == 64
    assert OriginTracking.from_dict(json.loads(json.dumps(grown.to_dict()))) == grown


# --- cross-cultural ---------------------------------------------------------------------------


def test_formation_does_not_depend_on_any_culture() -> None:
    sources = [
        ast.parse(p.read_text(encoding="utf-8"))
        for p in (SRC_ROOT / "domain" / "traditions").glob("*.py")
    ]
    allowed = ("wuxia.domain.agents", "wuxia.domain.events", "wuxia.domain.sect")
    allowed += ("wuxia.domain.traditions", "wuxia.domain.generation.cast_taxonomy")
    for tree in sources:
        for node in ast.walk(tree):
            module = node.module if isinstance(node, ast.ImportFrom) else None
            if module and module.startswith("wuxia."):
                assert module.startswith(allowed), module
                assert "culture" not in module


def test_independent_sects_in_different_cultures_arrive_at_the_same_tradition_keys() -> None:
    a = run(range(1, 13)).ledger
    b = run(range(1, 13), lambda d: village(d, carriers=(1, 2, 3))).ledger
    assert a == b
    assert common_tradition_keys(a, b) == a.keys(TraditionStage.ESTABLISHED)
    assert common_tradition_keys() == frozenset()
    assert common_tradition_keys(a, TraditionLedger()) == frozenset()


@pytest.mark.parametrize("pack_key", PACKS)
def test_every_pack_words_every_tradition(pack_key: str) -> None:
    pack = builtin_registry().latest(pack_key)
    assert missing_tradition_fragments(pack) == ()
    assert set(required_tradition_realizations()) == {
        "tradition_theme",
        "tradition_practice",
        "tradition_occasion",
        "tradition_name",
        "tradition_line",
    }
    banned = pack.voice_card.banned
    for theme in THEMES:
        for practice in PRACTICES:
            for occasion in OCCASIONS:
                sig = PatternSignature.of({theme: 2}, {practice: 2}, {occasion: 2})
                shown = render_tradition(sig, pack)
                assert shown.key == sig.key and shown.name and shown.line
                assert banned_matches(f"{shown.name} {shown.line}", banned) == ()
                assert shown == render_tradition(sig, pack)


def test_the_same_tradition_is_worded_differently_by_each_culture() -> None:
    renders = {k: render_tradition(SAMPLE, builtin_registry().latest(k)) for k in PACKS}
    assert len({r.name for r in renders.values()}) == 4
    assert len({r.line for r in renders.values()}) == 4
    assert len({r.key for r in renders.values()}) == 1
    assert renders["nordic"].name in {"Oath Holmgang", "Holmgang of the Oath"}
    assert renders["great_river"].line.startswith("Contest of boats")


def test_wording_cannot_change_formation() -> None:
    before = run(range(1, 13)).ledger
    for key in PACKS:
        render_tradition(before.records[0].signature, builtin_registry().latest(key))
    assert run(range(1, 13)).ledger == before


def test_a_pack_without_fragments_falls_back_to_neutral_wording() -> None:
    neutral = render_tradition(SAMPLE, None)
    assert neutral.name == "Honor Challenge Tradition"
    assert neutral.line.startswith("Challenge for the sake of honor")
    bare = PackLoader().load_mapping(_without_realizations("nordic_1_0_0.json"))
    assert missing_tradition_fragments(bare)
    assert render_tradition(SAMPLE, bare).name == "Honor Challenge Custom"  # the pack's own word


def _without_realizations(filename: str) -> dict:
    data = json.loads((SRC_ROOT / "domain" / "culture" / "packs" / filename).read_text("utf-8"))
    data.pop("content_hash", None)
    data.pop("realizations", None)
    return data


# --- pack schema -------------------------------------------------------------------------------


def _nordic_with(realizations: dict) -> dict:
    data = _without_realizations("nordic_1_0_0.json")
    data["realizations"] = realizations
    return data


def test_tradition_templates_accept_only_their_placeholders() -> None:
    ok = {"tradition_name": {"form": ["{theme} {practice} at {occasion}"]}}
    PackLoader().load_mapping(_nordic_with(ok))
    for bad in (
        {"tradition_name": {"form": ["{elder} {practice}"]}},
        {"tradition_line": {"form": ["{theme!r}"]}},
        {"tradition_theme": {"honor": ["{theme}"]}},
        {"nonsense_category": {"x": ["y"]}},
    ):
        with pytest.raises(PackValidationError):
            PackLoader().load_mapping(_nordic_with(bad))


def test_tradition_wording_honors_the_voice_card_bans() -> None:
    with pytest.raises(PackValidationError, match="banned"):
        PackLoader().load_mapping(_nordic_with({"tradition_theme": {"honor": ["the sect way"]}}))


# --- event, identity and the absence of manual selection --------------------------------------


def test_discovery_events_are_canonical_and_free_of_names() -> None:
    transition = run(range(1, 9)).transitions[0]
    event = build_discovery_event(SECT, transition, now=NOW)
    assert event.event_type is EventType.DISCOVERY
    assert event.id == build_discovery_event(SECT, transition, now=NOW).id
    assert event.context["system"] == "tradition"
    assert event.context["tradition_key"] == transition.key
    assert event.context["cross_origin"] is False
    assert {p.agent_id for p in event.participants} == {_id(1), _id(2), _id(3)}
    assert all(p.role is EventParticipantRole.INITIATOR for p in event.participants)
    assert not any(
        pack_word in json.dumps(event.context)
        for pack_word in ("Oath", "Honor", "clan", "sect", "Saga")
    )
    other = build_discovery_event(uuid.UUID(int=901), transition, now=NOW)
    assert other.id != event.id


def test_discovered_keys_join_the_existing_identity_summary() -> None:
    outcome = run(range(1, 13))
    summary = with_discovered_traditions(
        SectIdentitySummary(discovered_traditions=("old_tradition",)), outcome.transitions
    )
    key = outcome.ledger.records[0].key
    assert summary.discovered_traditions == tuple(sorted(("old_tradition", key)))
    assert with_discovered_traditions(summary, outcome.transitions) == summary
    fading = [t for t in outcome.transitions if t.stage is TraditionStage.FADED]
    assert with_discovered_traditions(SectIdentitySummary(), fading).discovered_traditions == ()


def test_there_is_no_way_to_choose_or_grant_a_tradition() -> None:
    public = {
        n for n, _ in inspect.getmembers(TraditionDiscovery, inspect.isfunction) if n[0] != "_"
    }
    assert public == {"evaluate", "replay"}
    params = inspect.signature(TraditionDiscovery.evaluate).parameters
    assert list(params) == ["self", "ledger", "facts"]
    verbs = ("select", "choose", "pick", "grant", "assign", "adopt", "declare", "set_")
    names = [n for n in dir(discovery_module) if not n.startswith("_")]
    assert not [n for n in names if any(v in n.lower() for v in verbs)]
    with pytest.raises(TypeError):
        TraditionDiscovery().evaluate(TraditionLedger(), village(1), chosen=SAMPLE)  # type: ignore[call-arg]


def test_a_ledger_can_only_hold_records_the_discovery_service_produced() -> None:
    record = run(range(1, 6)).ledger.records[0]
    assert isinstance(record, TraditionRecord)
    forged = copy.deepcopy(record.to_dict())
    forged["stage"] = "mythic"
    with pytest.raises(ValueError):
        TraditionRecord.from_dict(forged)
