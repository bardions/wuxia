"""Render-only voice directive derived from a pack's voice card. Never read by the simulation."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

FORM_INSTRUCTIONS: dict[str, str] = {
    "annal": "Write as an annal: dated deeds in short declarative sentences, seasonal imagery, "
    "restraint about feeling.",
    "saga": "Write as a saga: deeds, kin and oaths first; show feeling only through action; "
    "plain nouns over ornament.",
    "record": "Write as an official record: formal and attributed; every sentence rests on a "
    "stated fact.",
    "oral_history": "Write as an oral history: name who tells and who remembers; keep a spoken "
    "cadence.",
    "chronicle": "Write as a dated chronicle: formal, plain verbs, careful attribution.",
    "court_record": "Write as a court record: formal, composed and records-oriented.",
}

_PROMPT_SUMMARY_CHARS = 400
_PROMPT_ITEM_CHARS = 60


def _fold(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def _flat(value: str, limit: int) -> str:
    """Keep pack text on one line and free of prompt-structure characters."""
    text = value.replace("|", "/").replace("<", "(").replace(">", ")")
    return " ".join(text.split())[:limit]


def banned_matches(text: str, banned: Iterable[str]) -> tuple[str, ...]:
    """Banned words or phrases present in `text`; whole-word, case- and width-insensitive."""
    haystack = _fold(text)
    hits = []
    for phrase in banned:
        folded = _fold(phrase).strip()
        if not folded:
            continue
        pattern = r"\s+".join(re.escape(part) for part in folded.split())
        if re.search(rf"(?<!\w){pattern}(?!\w)", haystack):
            hits.append(phrase)
    return tuple(hits)


@dataclass(frozen=True)
class VoiceDirective:
    pack_key: str
    pack_version: str
    form: str
    form_label: str
    summary: str
    tone: tuple[str, ...]
    calendar: str
    lexicon: tuple[str, ...]
    banned: tuple[str, ...]
    wording: tuple[tuple[str, str], ...]  # (system word, pack word); only pairs that differ

    def violations(self, text: str) -> tuple[str, ...]:
        return banned_matches(text, self.banned)

    def prompt_block(self) -> str:
        lines = [
            f"Voice: {_flat(self.form_label, _PROMPT_ITEM_CHARS)}",
            FORM_INSTRUCTIONS.get(self.form, ""),
        ]
        if self.tone:
            lines.append("Tone: " + ", ".join(_flat(t, _PROMPT_ITEM_CHARS) for t in self.tone))
        if self.summary:
            lines.append("Notes: " + _flat(self.summary, _PROMPT_SUMMARY_CHARS))
        if self.calendar:
            lines.append("Calendar: " + _flat(self.calendar, _PROMPT_ITEM_CHARS))
        if self.lexicon:
            lines.append(
                "Favoured vocabulary: "
                + ", ".join(_flat(w, _PROMPT_ITEM_CHARS) for w in self.lexicon)
            )
        if self.wording:
            lines.append(
                "Wording: "
                + "; ".join(
                    f"say '{_flat(new, _PROMPT_ITEM_CHARS)}' for '{_flat(old, _PROMPT_ITEM_CHARS)}'"
                    for old, new in self.wording
                )
            )
        if self.banned:
            lines.append(
                "Never use: " + ", ".join(_flat(b, _PROMPT_ITEM_CHARS) for b in self.banned)
            )
        lines.append("Voice shapes wording only. It never adds, removes or changes facts.")
        return "\n".join(line for line in lines if line)
