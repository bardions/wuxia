"""Chronicle grounding: every name, event and relationship in prose must trace to committed facts.

The validator is deterministic and fails closed. It cannot prove a chronicle is true, but it can
prove that a chronicle introduces nothing the fact set does not contain: unknown names, events
with no matching fact, relationships between people who have no such bond, and invented numbers.
Anything it cannot verify (an unsupported language) counts as ungrounded.
"""

from __future__ import annotations

import re
import unicodedata
import uuid
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from wuxia.domain.agents.identity import CharacterIdentity
from wuxia.domain.agents.models import RelationshipType
from wuxia.domain.events.models import Event, EventType

SUPPORTED_LANGUAGES = frozenset({"en"})

_WORD = r"[^\W\d_](?:[\w'’-]*[\w])?"
_WORD_RE = re.compile(_WORD)
_NUMBER_RE = re.compile(r"(?<![\w.])\d+(?![\w])")
_SENTENCE_RE = re.compile(r"(?<=[.!?…])[\"”’')\]]*\s+|\n+")
_NEGATIONS = frozenset(
    {"no", "not", "never", "without", "nor", "neither", "nothing", "none", "cannot", "hardly"}
)
_NEGATION_WINDOW = 3
_CONNECTORS = frozenset({"of", "the", "de", "von", "van", "al", "bin", "ibn", "da", "du"})

DEFAULT_TITLES = frozenset(
    {
        "elder", "master", "disciple", "sect", "clan", "order", "lineage", "chieftain", "magister",
        "prior", "keeper", "founder", "founding", "envoy", "merchant", "traveler", "guest",
        "lord", "lady", "sir", "brother", "sister", "senior", "junior",
    }
)  # fmt: skip

COMMON_WORDS = frozenset(
    {
        "a", "an", "the", "this", "that", "these", "those", "there", "here", "it", "its", "he",
        "she", "they", "them", "their", "his", "her", "we", "our", "you", "your", "i", "my", "me",
        "in", "on", "at", "by", "for", "from", "with", "without", "within", "across", "under",
        "over", "through", "into", "onto", "upon", "toward", "towards", "among", "between",
        "beyond", "beside", "behind", "before", "after", "during", "while", "when", "whenever",
        "where", "wherever", "as", "than", "because", "although", "though", "if", "unless",
        "since", "until", "once", "and", "but", "or", "nor", "so", "yet", "then", "now", "soon",
        "still", "also", "however", "meanwhile", "later", "earlier", "today", "yesterday",
        "tomorrow", "tonight", "morning", "evening", "night", "each", "every", "some", "many",
        "few", "all", "both", "none", "no", "not", "never", "ever", "only", "even", "just", "one",
        "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "first", "second",
        "third", "last", "next", "another", "other", "others", "more", "most", "much", "what",
        "which", "who", "whom", "whose", "why", "how", "perhaps", "maybe", "indeed", "thus",
        "therefore", "nothing", "something", "everyone", "everything", "someone", "anyone",
        "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "january",
        "february", "march", "april", "may", "june", "july", "august", "september", "october",
        "november", "december", "spring", "summer", "autumn", "winter", "yes", "oh",
    }
)  # fmt: skip


class ViolationKind(StrEnum):
    EMPTY = "empty"
    UNSUPPORTED_LOCALE = "unsupported_locale"
    UNKNOWN_ENTITY = "unknown_entity"
    FABRICATED_NAME = "fabricated_name"
    UNKNOWN_EVENT = "unknown_event"
    EVENT_PARTICIPANT_MISMATCH = "event_participant_mismatch"
    UNKNOWN_RELATIONSHIP = "unknown_relationship"
    UNKNOWN_MEMORY = "unknown_memory"
    UNKNOWN_NUMBER = "unknown_number"


class EntityKind(StrEnum):
    AGENT = "agent"
    OTHER = "other"  # sect, place, building: a real name that is not a person


# Event cues are regexes over lowercase words. A cue demands a matching fact; a word that is the
# pack's own flavor vocabulary (voice lexicon) is exempt.
EVENT_CUES: dict[EventType, str] = {
    EventType.CONFLICT: r"duel\w*|fight\w*|fought|clash\w*|battle\w*|brawl\w*|skirmish\w*"
    r"|quarrel\w*|attack\w*|assault\w*|combat\w*",
    EventType.ALLIANCE: r"alliance\w*|allied|allies|ally|pact\w*|joined forces",
    EventType.BREAKTHROUGH: r"breakthrough\w*|broke through|ascend\w*|transcend\w*|new realm",
    EventType.BETRAYAL: r"betray\w*|treacher\w*|treason\w*|backstab\w*",
    EventType.DISCOVERY: r"discover\w*|uncover\w*|unearth\w*|revelation\w*",
    EventType.RECORD_REVIEW_REQUESTED: (
        r"request\w*.*review|request\w*.*record|asked for (?:a )?review"
    ),
    EventType.RECORD_REVIEW_COMPLETED: r"review (?:process )?completed|completed the review",
    EventType.RECORD_REVIEW_BLOCKED: (
        r"review (?:process )?(?:was )?blocked|blocked the review|review could not proceed"
    ),
    EventType.RECORD_REVIEW_ABANDONED: (
        r"review (?:process )?(?:was )?abandoned|abandoned the review"
    ),
    EventType.RITUAL: r"ritual\w*|ceremon\w*|rites?|consecrat\w*",
    EventType.TRAINING: r"train(?:ed|ing|s)?|drill\w*|lessons?|instruct\w*",
    EventType.DEATH: r"died|dies|dying|death\w*|dead|perish\w*|slain|kill\w*|funeral\w*|mourn\w*"
    r"|buried|burial",
    EventType.DIPLOMACY: r"envoy\w*|treat(?:y|ies)|diplomat\w*|negotiat\w*|delegation\w*"
    r"|emissar\w*|parley\w*",
    EventType.TRADE: r"trade[sd]?|trading|merchant\w*|caravan\w*|barter\w*|commerce",
    EventType.ESPIONAGE: r"spy|spies|spied|espionage|infiltrat\w*|sabotag\w*|eavesdrop\w*",
    EventType.COMPETITION: r"tournament\w*|contest\w*|competi\w*|tourney\w*",
}
_EVENT_COMPATIBLE: dict[EventType, frozenset[EventType]] = {
    EventType.CONFLICT: frozenset({EventType.CONFLICT, EventType.COMPETITION}),
    EventType.COMPETITION: frozenset({EventType.COMPETITION, EventType.CONFLICT}),
    EventType.ALLIANCE: frozenset({EventType.ALLIANCE, EventType.DIPLOMACY}),
    EventType.DIPLOMACY: frozenset({EventType.DIPLOMACY, EventType.ALLIANCE}),
}

R = RelationshipType
RELATIONSHIP_CUES: dict[RelationshipType, str] = {
    R.TRUSTED_COMPANION: r"trusted companion\w*|inseparable|unbreakable bond",
    R.FRIEND: r"friend\w*|befriend\w*|companion\w*",
    R.RIVAL: r"rival\w*",
    R.ENEMY: r"enem(?:y|ies)|feud\w*|nemesis",
    R.MENTOR: r"mentor\w*|teacher\w*|tutor\w*",
    R.DISCIPLE: r"(?:disciple|student|apprentice|pupil)s? of",
}
_RELATIONSHIP_COMPATIBLE: dict[RelationshipType, frozenset[RelationshipType]] = {
    R.FRIEND: frozenset({R.FRIEND, R.TRUSTED_COMPANION}),
    R.TRUSTED_COMPANION: frozenset({R.TRUSTED_COMPANION}),
    R.RIVAL: frozenset({R.RIVAL, R.ENEMY}),
    R.ENEMY: frozenset({R.ENEMY}),
    R.MENTOR: frozenset({R.MENTOR, R.DISCIPLE}),
    R.DISCIPLE: frozenset({R.DISCIPLE, R.MENTOR}),
}
_EVENT_PATTERNS = {t: re.compile(rf"(?<!\w)(?:{p})(?!\w)") for t, p in EVENT_CUES.items()}
_RELATIONSHIP_PATTERNS = {
    t: re.compile(rf"(?<!\w)(?:{p})(?!\w)") for t, p in RELATIONSHIP_CUES.items()
}


def _fold(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


# --- facts -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class EntityFact:
    entity_id: str
    kind: EntityKind
    forms: tuple[str, ...]


@dataclass(frozen=True)
class EventFactRecord:
    event_id: uuid.UUID
    event_type: EventType
    participants: frozenset[str]


@dataclass(frozen=True)
class RelationshipFactRecord:
    source: str
    target: str
    types: frozenset[RelationshipType]


@dataclass(frozen=True)
class MemoryFactRecord:
    memory_id: uuid.UUID
    agent_id: uuid.UUID
    agent_name: str
    source_event_id: uuid.UUID
    summary: str


def _flatten(value: object) -> Iterable[object]:
    if isinstance(value, Mapping):
        for item in value.values():
            yield from _flatten(item)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for item in value:
            yield from _flatten(item)
    else:
        yield value


def _relationship_type(value: str | None) -> RelationshipType | None:
    try:
        return RelationshipType(value) if value else None
    except ValueError:
        return None


@dataclass(frozen=True)
class FactSet:
    entities: tuple[EntityFact, ...] = ()
    events: tuple[EventFactRecord, ...] = ()
    relationships: tuple[RelationshipFactRecord, ...] = ()
    memories: tuple[MemoryFactRecord, ...] = ()
    allowed_terms: frozenset[str] = frozenset()  # folded words that may appear capitalized
    vocabulary: frozenset[str] = frozenset()  # folded words seen in the facts' own text
    numbers: frozenset[int] = frozenset()
    flavor_words: frozenset[str] = frozenset()  # folded words exempt from event/relationship cues
    locale: str = "en-US"

    @classmethod
    def from_chronicle_inputs(
        cls,
        *,
        events: Sequence[Event],
        agent_names: Mapping[uuid.UUID, str],
        relationships: Sequence[Any] = (),
        memories: Sequence[MemoryFactRecord] = (),
        identities: Mapping[uuid.UUID, CharacterIdentity] | None = None,
        other_names: Iterable[str] = (),
        allowed_terms: Iterable[str] = (),
        flavor_words: Iterable[str] = (),
        participant_names_by_event: Mapping[str, Sequence[str]] | None = None,
        locale: str = "en-US",
    ) -> FactSet:
        entities: dict[str, set[str]] = {}
        for agent_id, name in agent_names.items():
            entities.setdefault(str(agent_id), set()).add(name)
        for agent_id, identity in (identities or {}).items():
            forms = entities.setdefault(str(agent_id), set())
            forms.update(
                part
                for part in (
                    identity.given_name,
                    identity.lineage_name,
                    identity.courtesy_name,
                    identity.epithet,
                    *identity.display_forms.to_dict().values(),
                )
                if part
            )
        for event in events:
            names = (participant_names_by_event or {}).get(str(event.id), ())
            if len(names) == len(event.participants):
                for participant, name in zip(event.participants, names, strict=True):
                    entities.setdefault(str(participant.agent_id), set()).add(name)

        agent_entities = tuple(
            EntityFact(i, EntityKind.AGENT, tuple(sorted(f))) for i, f in sorted(entities.items())
        )
        other = tuple(
            EntityFact(f"other:{n}", EntityKind.OTHER, (n,)) for n in sorted(set(other_names))
        )

        words: set[str] = set()
        numbers: set[int] = {len(events)}
        for event in events:
            numbers.add(len(event.participants))
            if event.simulation_date is not None:
                numbers.update(
                    {
                        event.simulation_date.year,
                        event.simulation_date.month,
                        event.simulation_date.day,
                    }
                )
            for item in _flatten(event.context):
                if isinstance(item, bool):
                    continue
                if isinstance(item, int):
                    numbers.add(item)
                elif isinstance(item, float) and item == int(item):
                    numbers.add(int(item))
                elif isinstance(item, str):
                    words.update(_fold(w) for w in _WORD_RE.findall(item))
                    numbers.update(int(n) for n in _NUMBER_RE.findall(item))
        for rel in relationships:
            numbers.add(int(getattr(rel, "score", 0)))

        relationship_facts = []
        for rel in relationships:
            types = {
                t
                for t in (
                    _relationship_type(getattr(rel, "relationship_type", None)),
                    _relationship_type(getattr(rel, "previous_type", None)),
                )
                if t
            }
            if types:
                relationship_facts.append(
                    RelationshipFactRecord(
                        str(rel.agent_id), str(rel.target_agent_id), frozenset(types)
                    )
                )
        return cls(
            entities=agent_entities + other,
            events=tuple(
                EventFactRecord(
                    e.id, e.event_type, frozenset(str(p.agent_id) for p in e.participants)
                )
                for e in events
            ),
            relationships=tuple(relationship_facts),
            memories=tuple(
                memory
                for memory in memories
                if memory.memory_id
                and memory.agent_id
                and memory.source_event_id
                and memory.summary
            ),
            allowed_terms=frozenset(_fold(t) for t in (*DEFAULT_TITLES, *allowed_terms)),
            vocabulary=frozenset(words),
            numbers=frozenset(numbers),
            flavor_words=frozenset(_fold(w) for w in flavor_words),
            locale=locale,
        )


# --- results ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class GroundingViolation:
    kind: ViolationKind
    text: str
    sentence: str
    detail: str


@dataclass(frozen=True)
class GroundingReport:
    violations: tuple[GroundingViolation, ...] = ()
    sentences_checked: int = 0

    @property
    def ok(self) -> bool:
        return not self.violations

    def kinds(self) -> tuple[str, ...]:
        return tuple(sorted({v.kind.value for v in self.violations}))


@dataclass(frozen=True)
class GroundingResult:
    text: str
    grounded: bool
    used_fallback: bool
    report: GroundingReport
    fallback_report: GroundingReport | None = None


@dataclass(frozen=True)
class _Mention:
    start: int
    end: int
    text: str
    ids: frozenset[str]
    token_level: bool


@dataclass(frozen=True)
class _Index:
    full_pattern: re.Pattern[str] | None
    token_pattern: re.Pattern[str] | None
    full: dict[str, frozenset[str]]
    tokens: dict[str, frozenset[str]]
    kinds: dict[str, EntityKind]
    known_capitalized: frozenset[str]


def _build_index(facts: FactSet) -> _Index:
    full: dict[str, set[str]] = {}
    tokens: dict[str, set[str]] = {}
    kinds: dict[str, EntityKind] = {}
    for entity in facts.entities:
        kinds[entity.entity_id] = entity.kind
        for form in entity.forms:
            parts = _WORD_RE.findall(form)
            if not parts:
                continue
            full.setdefault(_fold(" ".join(form.split())), set()).add(entity.entity_id)
            for part in parts:
                if part.casefold() not in _CONNECTORS and part[:1].isupper():
                    tokens.setdefault(part, set()).add(entity.entity_id)

    def compile_(forms: Iterable[str], *, ignore_case: bool) -> re.Pattern[str] | None:
        ordered = sorted(forms, key=len, reverse=True)
        if not ordered:
            return None
        body = "|".join(r"\s+".join(re.escape(p) for p in f.split()) for f in ordered)
        flags = re.IGNORECASE if ignore_case else 0
        return re.compile(rf"(?<![\w-])(?:{body})(?![\w])(?!-\w)", flags)

    return _Index(
        full_pattern=compile_(full, ignore_case=True),
        token_pattern=compile_(tokens, ignore_case=False),
        full={k: frozenset(v) for k, v in full.items()},
        tokens={k: frozenset(v) for k, v in tokens.items()},
        kinds=kinds,
        known_capitalized=frozenset(tokens),
    )


class ChronicleGroundingValidator:
    """Checks a chronicle against a fact set. Pure: same inputs, same report."""

    def __init__(self, *, strict_sentence_start: bool = False) -> None:
        self._strict_start = strict_sentence_start

    def validate(self, facts: FactSet, chronicle: str) -> GroundingReport:
        if _fold(facts.locale).split("-")[0].split("_")[0] not in SUPPORTED_LANGUAGES:
            return GroundingReport(
                (
                    GroundingViolation(
                        ViolationKind.UNSUPPORTED_LOCALE,
                        facts.locale,
                        "",
                        "grounding cannot be verified for this language",
                    ),
                )
            )
        text = unicodedata.normalize("NFC", chronicle or "")
        if not text.strip():
            return GroundingReport(
                (GroundingViolation(ViolationKind.EMPTY, "", "", "chronicle has no text"),)
            )

        index = _build_index(facts)
        sentences = [s.strip() for s in _SENTENCE_RE.split(text) if s and s.strip()]
        capitalized_elsewhere = self._capitalized_mid_sentence(sentences)
        violations: list[GroundingViolation] = []
        for sentence in sentences:
            violations.extend(self._check_sentence(facts, index, sentence, capitalized_elsewhere))
        return GroundingReport(tuple(violations), len(sentences))

    # --- per sentence ----------------------------------------------------------------------

    def _check_sentence(
        self, facts: FactSet, index: _Index, sentence: str, name_like: frozenset[str]
    ) -> list[GroundingViolation]:
        found: list[GroundingViolation] = []

        folded_sentence = _fold(" ".join(sentence.split())).strip('"“” ')
        for memory in facts.memories:
            exact_recollection = _fold(f"{memory.agent_name} remembers: {memory.summary}").strip(
                '"“” '
            )
            if folded_sentence.rstrip(".!?…") == exact_recollection.rstrip(".!?…"):
                return []
        lowered_sentence = _fold(sentence)
        if re.search(r"\b(?:remember(?:s|ed)?|recall(?:s|ed)?)\b", lowered_sentence):
            return [
                GroundingViolation(
                    ViolationKind.UNKNOWN_MEMORY,
                    sentence,
                    sentence,
                    "memory claims must exactly match a selected, attributed memory fact",
                )
            ]

        def add(kind: ViolationKind, text: str, detail: str) -> None:
            found.append(GroundingViolation(kind, text, sentence, detail))

        mentions = self._mentions(index, sentence)
        for left, right in zip(mentions, mentions[1:], strict=False):
            if (
                left.token_level
                and right.token_level
                and not sentence[left.end : right.start].strip()
                and not (left.ids & right.ids)
            ):
                add(
                    ViolationKind.FABRICATED_NAME,
                    f"{left.text} {right.text}",
                    "adjacent name parts belong to different people",
                )

        masked = list(sentence)
        for m in mentions:
            masked[m.start : m.end] = " " * (m.end - m.start)
        residue = "".join(masked)

        for text in self._unknown_entities(facts, sentence, residue, name_like):
            add(ViolationKind.UNKNOWN_ENTITY, text, "no entity with this name in the fact set")

        agents = {i for m in mentions for i in m.ids if index.kinds.get(i) is EntityKind.AGENT}
        lowered = _fold(residue)
        found.extend(self._event_violations(facts, sentence, lowered, agents))
        found.extend(self._relationship_violations(facts, sentence, lowered, agents))
        for number in _NUMBER_RE.findall(residue):
            if int(number) not in facts.numbers:
                add(ViolationKind.UNKNOWN_NUMBER, number, "number appears in no fact")
        return found

    def _mentions(self, index: _Index, sentence: str) -> list[_Mention]:
        taken: list[tuple[int, int]] = []
        mentions: list[_Mention] = []

        def free(start: int, end: int) -> bool:
            return all(end <= a or start >= b for a, b in taken)

        if index.full_pattern:
            for match in index.full_pattern.finditer(sentence):
                key = _fold(" ".join(match.group(0).split()))
                ids = index.full.get(key)
                if ids and free(match.start(), match.end()):
                    taken.append((match.start(), match.end()))
                    mentions.append(
                        _Mention(match.start(), match.end(), match.group(0), ids, False)
                    )
        if index.token_pattern:
            for match in index.token_pattern.finditer(sentence):
                ids = index.tokens.get(match.group(0))
                if ids and free(match.start(), match.end()):
                    taken.append((match.start(), match.end()))
                    mentions.append(_Mention(match.start(), match.end(), match.group(0), ids, True))
        return sorted(mentions, key=lambda m: m.start)

    @staticmethod
    def _capitalized_mid_sentence(sentences: Sequence[str]) -> frozenset[str]:
        seen: set[str] = set()
        for sentence in sentences:
            for position, match in enumerate(_WORD_RE.finditer(sentence)):
                word = match.group(0)
                if position and word[0].isupper() and not word.isupper():
                    seen.add(word)
        return frozenset(seen)

    def _unknown_entities(
        self, facts: FactSet, sentence: str, residue: str, name_like: frozenset[str]
    ) -> list[str]:
        """Capitalized words left after known names are removed, merged into phrases."""
        phrases: list[str] = []
        last_end: int | None = None
        opener = _WORD_RE.search(sentence)
        opener_start = opener.start() if opener else -1
        shouting = sentence.upper() == sentence  # all caps carries no proper-noun signal
        for match in _WORD_RE.finditer(residue):
            word = match.group(0)
            folded = _fold(word)
            if not word[0].isupper() or len(word) == 1 or (word.isupper() and shouting):
                continue
            if any(ch.isdigit() for ch in word):
                continue
            if (
                folded in facts.allowed_terms
                or folded in COMMON_WORDS
                or folded in facts.vocabulary
            ):
                continue
            # A sentence opener is capitalized by grammar, so it counts as a name only when the
            # chronicle capitalizes the same word mid-sentence elsewhere (or in strict mode).
            if match.start() == opener_start and not self._strict_start and word not in name_like:
                continue
            joined = last_end is not None and not residue[last_end : match.start()].strip(" ")
            if joined and phrases:
                phrases[-1] = f"{phrases[-1]} {sentence[match.start() : match.end()]}"
            else:
                phrases.append(sentence[match.start() : match.end()])
            last_end = match.end()
        return phrases

    @staticmethod
    def _negated(text: str, start: int) -> bool:
        before = _WORD_RE.findall(text[:start])[-_NEGATION_WINDOW:]
        return any(w in _NEGATIONS or w.endswith("n't") for w in before)

    def _event_violations(
        self, facts: FactSet, sentence: str, lowered: str, agents: set[str]
    ) -> list[GroundingViolation]:
        found = []
        for event_type, pattern in _EVENT_PATTERNS.items():
            for match in pattern.finditer(lowered):
                word = match.group(0)
                if word in facts.flavor_words or self._negated(lowered, match.start()):
                    continue
                accepted = _EVENT_COMPATIBLE.get(event_type, frozenset({event_type}))
                candidates = [e for e in facts.events if e.event_type in accepted]
                if not candidates:
                    found.append(
                        GroundingViolation(
                            ViolationKind.UNKNOWN_EVENT,
                            word,
                            sentence,
                            f"the fact set has no {event_type.value} event",
                        )
                    )
                elif agents and not self._participants_match(candidates, agents):
                    found.append(
                        GroundingViolation(
                            ViolationKind.EVENT_PARTICIPANT_MISMATCH,
                            word,
                            sentence,
                            f"named people do not match any {event_type.value} event",
                        )
                    )
                break
        return found

    @staticmethod
    def _participants_match(candidates: Sequence[EventFactRecord], agents: set[str]) -> bool:
        if len(agents) <= 2:
            return any(agents <= e.participants for e in candidates)
        return all(any(a in e.participants for e in candidates) for a in agents)

    def _relationship_violations(
        self, facts: FactSet, sentence: str, lowered: str, agents: set[str]
    ) -> list[GroundingViolation]:
        if len(agents) < 2:
            return []
        found = []
        for rel_type, pattern in _RELATIONSHIP_PATTERNS.items():
            for match in pattern.finditer(lowered):
                word = match.group(0)
                if word in facts.flavor_words or self._negated(lowered, match.start()):
                    continue
                accepted = _RELATIONSHIP_COMPATIBLE[rel_type]
                pairs = [
                    r
                    for r in facts.relationships
                    if r.source in agents and r.target in agents and r.types & accepted
                ]
                linked = {r.source for r in pairs} | {r.target for r in pairs}
                grounded = bool(pairs) if len(agents) == 2 else agents <= linked
                if not grounded:
                    found.append(
                        GroundingViolation(
                            ViolationKind.UNKNOWN_RELATIONSHIP,
                            word,
                            sentence,
                            f"no {rel_type.value} bond links the people named here",
                        )
                    )
                break
        return found


def enforce_grounding(
    chronicle: str,
    facts: FactSet,
    fallback: Callable[[], str],
    validator: ChronicleGroundingValidator | None = None,
) -> GroundingResult:
    """Return the chronicle if grounded, else the deterministic fallback text."""
    checker = validator or ChronicleGroundingValidator()
    report = checker.validate(facts, chronicle)
    if report.ok:
        return GroundingResult(chronicle, True, False, report)
    text = fallback()
    return GroundingResult(text, False, True, report, checker.validate(facts, text))


__all__ = [
    "COMMON_WORDS",
    "DEFAULT_TITLES",
    "ChronicleGroundingValidator",
    "EntityFact",
    "EntityKind",
    "FactSet",
    "GroundingReport",
    "GroundingResult",
    "GroundingViolation",
    "ViolationKind",
    "enforce_grounding",
]
