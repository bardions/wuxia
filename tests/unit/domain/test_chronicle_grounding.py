"""Chronicle Grounding Validator: names, events, relationships and numbers must trace to facts."""

from __future__ import annotations

import time
import uuid
from datetime import UTC, date, datetime

import pytest

from wuxia.application.chronicle_pipeline import RelationshipSignal
from wuxia.domain.agents.identity import CharacterIdentity
from wuxia.domain.chronicle import (
    ChronicleGroundingValidator,
    FactSet,
    MemoryFactRecord,
    ViolationKind,
    enforce_grounding,
)
from wuxia.domain.events.models import Event, EventParticipantRole, EventType

A, B, C, D, E, F, G, H = (uuid.UUID(int=i) for i in range(1, 9))
NAMES = {
    A: "Lin Mei",
    B: "Han Zhen",
    C: "Bjorn of Stonefjord",
    D: "Ari von Vale",
    E: "Zoë Álvarez",
    F: "Mary-Anne Hale",
    G: "Shen Tao",
    H: "Shen Li",
}
V = ViolationKind


def event(kind: EventType, who, ctx=None, n: int = 0) -> Event:
    e = Event(
        id=uuid.UUID(int=1000 + n),
        sect_id=uuid.UUID(int=9),
        event_type=kind,
        severity=0.5,
        context=ctx or {"summary": "a quiet gate"},
        occurred_at=datetime(2026, 9, 2, tzinfo=UTC),
        simulation_date=date(2026, 9, 2),
    )
    for person in who:
        e.add_participant(person, EventParticipantRole.INITIATOR)
    return e


def rel(a, b, kind, previous="neutral") -> RelationshipSignal:
    return RelationshipSignal(a, b, 0, kind, previous, None)


EVENTS = [
    event(EventType.CONFLICT, [A, B], {"summary": "a duel at the Jade Gate", "rounds": 3}, 1),
    event(EventType.BREAKTHROUGH, [C], n=2),
    event(EventType.DEATH, [C], n=3),
    event(EventType.ALLIANCE, [C, D], n=4),
    event(EventType.TRAINING, [A, E, F], n=5),
]
RELATIONSHIPS = [
    rel(A, B, "rival"),
    rel(C, D, "trusted_companion", "friend"),
    rel(D, C, "friend"),
    rel(G, H, "neutral"),
]


def facts(**kw) -> FactSet:
    base = {"events": EVENTS, "agent_names": NAMES, "relationships": RELATIONSHIPS}
    return FactSet.from_chronicle_inputs(**{**base, **kw})


VALIDATOR = ChronicleGroundingValidator()


def check(text: str, fact_set: FactSet | None = None, validator=VALIDATOR):
    return validator.validate(fact_set or facts(), text)


def kinds(text: str, fact_set: FactSet | None = None, validator=VALIDATOR) -> set[ViolationKind]:
    return {v.kind for v in check(text, fact_set, validator).violations}


# --- grounded prose passes ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "Lin Mei and Han Zhen fought a duel at the Jade Gate. They parted as rivals.",
        "Lin Mei and Han Zhen were rivals.",
        "Han Zhen and Lin Mei were rivals.",
        "Bjorn of Stonefjord broke through at dawn.",
        "Bjorn broke through at dawn.",
        "Chieftain Bjorn broke through.",
        "Elder Lin Mei fought Han Zhen.",
        "Lin Mei's duel with Han Zhen ended at dusk.",
        "LIN MEI AND HAN ZHEN FOUGHT.",
        "lin mei and han zhen fought.",
        "Han Zhen, Lin Mei and the gate-keepers watched.",
        '"Fight," said Lin Mei, "or yield." Han Zhen fought.',
        "Ari von Vale and Bjorn of Stonefjord swore an alliance.",
        "Ari and Bjorn were friends.",
        "Bjorn and Ari were trusted companions.",
        "Lin Mei, Zoë Álvarez and Mary-Anne Hale trained at dawn.",
        "Zoë trained. Mary-Anne trained too.",
        "The gate stood quiet.",
        "Nothing of note happened.",
        "On 2 September 2026 the gate stood quiet.",
        "Three duels were not fought, but 3 rounds were.",
    ],
)
def test_grounded_chronicles_pass(text: str) -> None:
    report = check(text)
    assert report.ok, report.violations


def test_the_report_counts_sentences_and_is_deterministic() -> None:
    text = "Lin Mei fought Han Zhen.\n\nBjorn broke through… Ari and Bjorn were friends!"
    first, second = check(text), check(text)
    assert first == second and first.ok and first.sentences_checked == 3


def test_fact_order_does_not_change_the_verdict() -> None:
    text = "Lin Mei fought Han Zhen. Bjorn died."
    reordered = facts(events=list(reversed(EVENTS)), relationships=list(reversed(RELATIONSHIPS)))
    assert check(text).violations == check(text, reordered).violations


def test_exact_attributed_selected_memory_is_grounded() -> None:
    memory = MemoryFactRecord(
        memory_id=uuid.UUID(int=901),
        agent_id=A,
        agent_name=NAMES[A],
        source_event_id=EVENTS[0].id,
        summary="Lin Mei felt heard before the circle decided.",
    )
    fact_set = facts(memories=[memory])
    assert check(
        "Lin Mei remembers: Lin Mei felt heard before the circle decided.",
        fact_set,
    ).ok


@pytest.mark.parametrize(
    "text",
    [
        "Lin Mei remembers winning the duel.",
        "Lin Mei recalls being heard privately.",
        "Han Zhen remembers: Lin Mei felt heard before the circle decided.",
    ],
)
def test_memory_claim_must_be_exact_and_attributed_to_its_owner(text: str) -> None:
    memory = MemoryFactRecord(
        memory_id=uuid.UUID(int=902),
        agent_id=A,
        agent_name=NAMES[A],
        source_event_id=EVENTS[0].id,
        summary="Lin Mei felt heard before the circle decided.",
    )
    fact_set = facts(memories=[memory])
    assert ViolationKind.UNKNOWN_MEMORY in kinds(text, fact_set)


# --- locale and empty input -------------------------------------------------------------------


@pytest.mark.parametrize("locale", ["en-US", "en-GB", "en", "EN_us"])
def test_english_locales_are_supported(locale: str) -> None:
    assert check("The gate stood quiet.", facts(locale=locale)).ok


@pytest.mark.parametrize("locale", ["zh-CN", "fr-FR", "ja", "", "xx"])
def test_unverifiable_languages_fail_closed(locale: str) -> None:
    assert kinds("The gate stood quiet.", facts(locale=locale)) == {V.UNSUPPORTED_LOCALE}


@pytest.mark.parametrize("text", ["", "   ", "\n\n\t", None])
def test_empty_chronicles_are_rejected(text) -> None:
    assert kinds(text) == {V.EMPTY}


# --- entities ---------------------------------------------------------------------------------


def violating(text: str, kind: ViolationKind, **kw) -> list[str]:
    return [v.text for v in check(text, **kw).violations if v.kind is kind]


def test_an_unknown_person_is_rejected() -> None:
    assert violating("Lin Mei met Zhao Wen at the gate.", V.UNKNOWN_ENTITY) == ["Zhao Wen"]
    assert violating("Then Marcus arrived.", V.UNKNOWN_ENTITY) == ["Marcus"]


def test_unknown_groups_and_places_are_rejected_as_one_phrase() -> None:
    assert violating("Lin Mei fled the Crimson Wolf Gang.", V.UNKNOWN_ENTITY) == [
        "Crimson Wolf Gang"
    ]
    assert violating("They marched on Red Cliffs.", V.UNKNOWN_ENTITY) == ["Red Cliffs"]


def test_a_name_assembled_from_two_real_people_is_fabricated() -> None:
    assert violating("Lin Han spoke.", V.FABRICATED_NAME) == ["Lin Han"]
    assert violating("Han Mei spoke.", V.FABRICATED_NAME) == ["Han Mei"]
    assert not violating("Bjorn Stonefjord spoke.", V.FABRICATED_NAME)  # parts of one person
    assert not violating("Lin Mei, Han Zhen spoke.", V.FABRICATED_NAME)  # separated by a comma


def test_longer_or_lookalike_names_do_not_match_a_real_one() -> None:
    assert V.UNKNOWN_ENTITY in kinds("Lin Meiying spoke.")
    assert V.UNKNOWN_ENTITY in kinds("Lin Mei-Ling spoke.")
    assert V.UNKNOWN_ENTITY in kinds("Han Zhenn spoke.")
    assert V.UNKNOWN_ENTITY in kinds("Lin M\u0435i spoke.")  # Cyrillic e


def test_a_sentence_opener_is_only_a_name_when_the_text_uses_it_as_one() -> None:
    assert check("Steel rang at the gate. Dawn came.").ok
    assert check("Quietly, Lin Mei left.").ok
    assert violating("Marauders came. Lin Mei fled the Marauders.", V.UNKNOWN_ENTITY)
    strict = ChronicleGroundingValidator(strict_sentence_start=True)
    assert V.UNKNOWN_ENTITY in kinds("Marauders came.", validator=strict)
    assert kinds("The gate stood quiet.", validator=strict) == set()


def test_capitalized_names_are_still_caught_but_shouted_sentences_carry_no_signal() -> None:
    assert violating("Lin Mei met ZHAO WEN.", V.UNKNOWN_ENTITY) == ["ZHAO WEN"]
    assert check("LIN MEI MET ZHAO WEN.").ok  # known limit: all-caps text cannot be told from names


def test_shared_name_parts_resolve_to_either_person() -> None:
    assert check("Shen spoke first.").ok
    assert check("Shen Tao and Shen Li met.").ok


def test_titles_months_and_allowed_terms_are_not_names() -> None:
    assert check("In March the Elder and the Master spoke.").ok
    assert V.UNKNOWN_ENTITY in kinds("The Annal records a quiet day.")
    assert check("The Annal records a quiet day.", facts(allowed_terms=["Annal"])).ok


def test_words_that_the_facts_themselves_use_are_grounded() -> None:
    assert check("A Duel at the Jade Gate ended.", facts(allowed_terms=["Jade", "Gate"])).ok
    assert check("The Jade Gate stood quiet.").violations == ()  # from the event summary


def test_other_named_things_can_be_declared() -> None:
    sect = facts(other_names=["Iron Fist Sect"])
    assert check("Lin Mei left the Iron Fist Sect.", sect).ok
    assert V.UNKNOWN_ENTITY in kinds("Lin Mei left the Iron Fist Sect.")


def test_identity_forms_are_accepted_as_references() -> None:
    identity = CharacterIdentity.compose(
        given_name="Mei",
        lineage_name="Lin",
        courtesy_name="Yuelan",
        epithet="the Quiet",
        title="Elder",
    )
    only = FactSet.from_chronicle_inputs(
        events=[], agent_names={}, identities={A: identity}, locale="en-US"
    )
    for text in (
        "Mei spoke.",
        "Yuelan spoke.",
        "Mei Lin spoke.",
        "Elder Mei Lin spoke.",
        "The Quiet one is Mei.",
    ):
        assert check(text, only).ok, text


def test_participant_names_supply_missing_agents() -> None:
    e = event(EventType.CONFLICT, [A, B], n=77)
    only = FactSet.from_chronicle_inputs(
        events=[e], agent_names={}, participant_names_by_event={str(e.id): ["Kay Orr", "Dee Fox"]}
    )
    assert check("Kay Orr fought Dee Fox.", only).ok
    mismatched = FactSet.from_chronicle_inputs(
        events=[e], agent_names={}, participant_names_by_event={str(e.id): ["Only One"]}
    )
    assert V.UNKNOWN_ENTITY in kinds("Kay Orr fought.", mismatched)


# --- events -----------------------------------------------------------------------------------

UNSUPPORTED_CUES = {
    EventType.BETRAYAL: "A betrayal shook the hall.",
    EventType.DISCOVERY: "A scroll was discovered.",
    EventType.RITUAL: "The ritual began at dusk.",
    EventType.DIPLOMACY: "An envoy arrived with a treaty.",
    EventType.TRADE: "A merchant caravan came to trade.",
    EventType.ESPIONAGE: "A spy was caught.",
    EventType.COMPETITION: "The tournament began.",
}


@pytest.mark.parametrize("event_type, text", UNSUPPORTED_CUES.items())
def test_an_event_without_a_matching_fact_is_rejected(event_type: EventType, text: str) -> None:
    fact_set = facts(events=[event(EventType.CONFLICT, [A, B])])
    expected = {V.UNKNOWN_EVENT}
    if event_type is EventType.COMPETITION:
        expected = set()  # a conflict fact can stand behind a contest
    assert kinds(text, fact_set) == expected


@pytest.mark.parametrize("event_type, text", UNSUPPORTED_CUES.items())
def test_the_same_event_is_accepted_once_a_fact_exists(event_type: EventType, text: str) -> None:
    assert kinds(text, facts(events=[event(event_type, [A])])) == set()


def test_review_lifecycle_chronology_requires_its_matching_event_type() -> None:
    review_texts = {
        EventType.RECORD_REVIEW_REQUESTED: "The claimant requested a review of the record.",
        EventType.RECORD_REVIEW_COMPLETED: "The review process completed.",
        EventType.RECORD_REVIEW_BLOCKED: "The review process was blocked.",
        EventType.RECORD_REVIEW_ABANDONED: "The review process was abandoned.",
    }
    for event_type, text in review_texts.items():
        assert kinds(text, facts(events=[])) == {V.UNKNOWN_EVENT}
        assert kinds(text, facts(events=[event(event_type, [A])])) == set()


def test_event_cues_cover_inflections() -> None:
    nothing = facts(events=[])
    for text in (
        "They fought.",
        "The battle raged.",
        "He betrayed them.",
        "She was killed.",
        "He died.",
        "Spies lurked.",
        "Merchants traded.",
        "They trained.",
    ):
        assert V.UNKNOWN_EVENT in kinds(text, nothing), text


def test_related_event_types_can_stand_in_for_each_other() -> None:
    assert check("An alliance was sworn.", facts(events=[event(EventType.DIPLOMACY, [A, C])])).ok
    assert check("A duel was fought.", facts(events=[event(EventType.COMPETITION, [A, B])])).ok
    assert V.UNKNOWN_EVENT in kinds(
        "A death was mourned.", facts(events=[event(EventType.CONFLICT, [A])])
    )


def test_named_people_must_have_been_part_of_the_event() -> None:
    assert check("Bjorn died.").ok
    assert kinds("Lin Mei died.") == {V.EVENT_PARTICIPANT_MISMATCH}
    assert kinds("Lin Mei killed Han Zhen.") == {V.EVENT_PARTICIPANT_MISMATCH}
    assert check("Lin Mei and Han Zhen fought.").ok
    assert kinds("Lin Mei and Bjorn fought.") == {V.EVENT_PARTICIPANT_MISMATCH}
    assert kinds("Lin Mei and Ari fought.") == {V.EVENT_PARTICIPANT_MISMATCH}
    assert check("Lin Mei, Zoë and Mary-Anne trained.").ok
    assert kinds("Lin Mei, Zoë and Ari trained.") == {V.EVENT_PARTICIPANT_MISMATCH}


def test_negated_events_are_not_claims() -> None:
    nothing = facts(events=[])
    for text in (
        "No betrayal occurred.",
        "Nothing was discovered.",
        "Han Zhen never betrayed anyone.",
        "There was no duel, and no one died.",
        "They did not fight.",
        "They couldn't fight.",
        "Without a battle, the day ended.",
    ):
        assert check(text, nothing).ok, text
    assert V.UNKNOWN_EVENT in kinds("Not long after, a betrayal occurred.", nothing)


def test_flavor_vocabulary_is_exempt_from_event_cues() -> None:
    assert V.UNKNOWN_EVENT in kinds("The trade winds blew.", facts(events=[]))
    assert check("The trade winds blew.", facts(events=[], flavor_words=["trade"])).ok


def test_event_words_inside_declared_names_are_not_claims() -> None:
    guild = facts(events=[], other_names=["Merchant Guild"])
    assert check("The Merchant Guild watched.", guild).ok
    assert V.UNKNOWN_EVENT in kinds("The Merchant Guild watched.", facts(events=[]))


def test_a_name_that_is_also_an_event_word_is_still_a_name() -> None:
    odd = facts(agent_names={A: "Battle Mei"}, events=[])
    assert check("Battle Mei arrived.", odd).ok


# --- relationships ----------------------------------------------------------------------------


def test_a_relationship_needs_a_matching_bond_between_the_people_named() -> None:
    assert check("Lin Mei and Han Zhen were rivals.").ok
    assert check("Han Zhen was the rival of Lin Mei.").ok
    assert kinds("Lin Mei and Han Zhen were friends.") == {V.UNKNOWN_RELATIONSHIP}
    assert kinds("Lin Mei and Han Zhen were sworn enemies.") == {V.UNKNOWN_RELATIONSHIP}
    assert kinds("Lin Mei was the mentor of Han Zhen.") == {V.UNKNOWN_RELATIONSHIP}
    assert kinds("Lin Mei and Zoë were rivals.") == {V.UNKNOWN_RELATIONSHIP}


def test_related_bond_types_are_compatible_and_previous_types_count() -> None:
    assert check("Bjorn and Ari were friends.").ok
    assert check("Bjorn and Ari were trusted companions.").ok
    assert kinds("Lin Mei and Han Zhen were enemies.") == {V.UNKNOWN_RELATIONSHIP}
    enemies = facts(relationships=[rel(A, B, "enemy")])
    assert check("Lin Mei and Han Zhen were rivals.", enemies).ok
    mentor = facts(relationships=[rel(C, D, "mentor"), rel(D, C, "disciple")])
    assert check("Ari was a disciple of Bjorn.", mentor).ok
    assert check("Bjorn was the mentor of Ari.", mentor).ok


def test_a_relationship_with_one_named_person_cannot_be_checked_and_is_left_alone() -> None:
    assert check("Lin Mei made a rival that day.").ok


def test_groups_need_every_person_to_be_bonded_to_the_group() -> None:
    triple = facts(relationships=[rel(A, B, "friend"), rel(B, C, "friend")])
    assert check("Lin Mei, Han Zhen and Bjorn were friends.", triple).ok
    loose = facts(relationships=[rel(A, B, "friend")])
    assert kinds("Lin Mei, Han Zhen and Bjorn were friends.", loose) == {V.UNKNOWN_RELATIONSHIP}


def test_negated_relationships_are_not_claims() -> None:
    assert check("Lin Mei and Han Zhen were not friends.").ok
    assert check("Lin Mei and Han Zhen were never allies.", facts(events=[])).ok
    assert V.UNKNOWN_RELATIONSHIP in kinds("Lin Mei and Han Zhen were, it seems, friends.")


def test_unknown_relationship_types_in_signals_are_ignored() -> None:
    odd = facts(relationships=[rel(A, B, "frenemy", "mystery")])
    assert V.UNKNOWN_RELATIONSHIP in kinds("Lin Mei and Han Zhen were rivals.", odd)


# --- numbers ----------------------------------------------------------------------------------


def test_numerals_must_appear_in_the_facts() -> None:
    assert check("They fought for 3 rounds.").ok
    assert check("There were 5 events.").ok  # the number of committed events
    assert violating("47 warriors fought.", V.UNKNOWN_NUMBER) == ["47"]
    assert violating("Lin Mei trained 12 times.", V.UNKNOWN_NUMBER) == ["12"]
    assert check("The year 2026 began.").ok


def test_digits_inside_words_and_names_are_not_numbers() -> None:
    assert check("Cell B12 was quiet.").ok
    assert violating("Version 7.5 was quiet.", V.UNKNOWN_NUMBER) == ["7"]


# --- robustness ------------------------------------------------------------------------------


def test_hostile_and_odd_text_never_crashes() -> None:
    for text in (
        "Lin Mei" * 500,
        "((((" * 200,
        "\x00\x01 Lin Mei \x7f",
        "Lin Mei\u200b Han Zhen",
        "𝕃𝕚𝕟 𝕄𝕖𝕚 fought.",
        "Ünknown Çharacter spoke.",
        "a" * 50_000,
        "```python\nprint('Lin Mei')\n```",
        "Lin Mei " + "and Han Zhen " * 2000 + "fought.",
    ):
        check(text)


def test_validation_is_fast_on_long_chronicles() -> None:
    text = " ".join(["Lin Mei and Han Zhen fought a duel at the Jade Gate."] * 400)
    start = time.perf_counter()
    assert check(text).ok
    assert time.perf_counter() - start < 2.0


def test_violations_carry_the_offending_sentence() -> None:
    report = check("Lin Mei fought Han Zhen. Zhao Wen betrayed everyone. Bjorn died.")
    assert {v.kind for v in report.violations} == {V.UNKNOWN_ENTITY, V.UNKNOWN_EVENT}
    assert all(v.sentence == "Zhao Wen betrayed everyone." for v in report.violations)
    assert report.kinds() == ("unknown_entity", "unknown_event")
    assert report.sentences_checked == 3


def test_every_hallucination_in_one_sentence_is_reported() -> None:
    report = check("Zhao Wen betrayed Lin Mei and 99 others, and Lin Mei and Zoë were rivals.")
    assert {v.kind for v in report.violations} >= {
        V.UNKNOWN_ENTITY,
        V.UNKNOWN_EVENT,
        V.UNKNOWN_NUMBER,
        V.UNKNOWN_RELATIONSHIP,
    }


# --- fallback --------------------------------------------------------------------------------


def test_a_grounded_chronicle_is_returned_untouched_and_the_fallback_never_runs() -> None:
    calls = []
    result = enforce_grounding(
        "Lin Mei fought Han Zhen.", facts(), lambda: calls.append(1) or "fallback"
    )
    assert (
        result.grounded and not result.used_fallback and result.text == "Lin Mei fought Han Zhen."
    )
    assert calls == [] and result.fallback_report is None


@pytest.mark.parametrize(
    "bad",
    [
        "Zhao Wen fought.",
        "Lin Mei betrayed Han Zhen.",
        "Lin Mei and Han Zhen were friends.",
        "47 fought.",
        "",
    ],
)
def test_an_ungrounded_chronicle_is_replaced_by_the_deterministic_renderer(bad: str) -> None:
    result = enforce_grounding(bad, facts(), lambda: "Lin Mei and Han Zhen fought a duel.")
    assert result.used_fallback and not result.grounded
    assert result.text == "Lin Mei and Han Zhen fought a duel."
    assert not result.report.ok
    assert result.fallback_report is not None and result.fallback_report.ok


def test_a_fallback_that_is_itself_ungrounded_is_still_used_but_reported() -> None:
    result = enforce_grounding("Zhao Wen fought.", facts(), lambda: "Dawn over the roofs.")
    assert result.used_fallback and result.text == "Dawn over the roofs."
    assert result.fallback_report is not None
