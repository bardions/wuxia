"""Words for traditions, drawn from a culture pack. Presentation only: never changes a tradition."""

from __future__ import annotations

from dataclasses import dataclass

from wuxia.domain.culture.manifest import PackManifest
from wuxia.domain.culture.terms import TermResolver, apply_case
from wuxia.domain.generation.prng import DeterministicPRNG
from wuxia.domain.traditions import PatternSignature, required_tradition_realizations

RENDER_VERSION = 1
_SMALL_WORDS = frozenset({"of", "the", "and", "in", "for", "a"})


def _title(text: str) -> str:
    words = apply_case(text, "title").split(" ")
    return " ".join(
        w.lower() if i and w.lower() in _SMALL_WORDS else w for i, w in enumerate(words)
    )


@dataclass(frozen=True)
class RenderedTradition:
    key: str
    name: str
    line: str


def missing_tradition_fragments(pack: PackManifest) -> tuple[str, ...]:
    return tuple(
        f"{category}.{item_id}"
        for category, ids in required_tradition_realizations().items()
        for item_id in ids
        if not pack.realization(category, item_id)
    )


def _humanize(item_id: str) -> str:
    return item_id.replace("_", " ")


def render_tradition(
    signature: PatternSignature, pack: PackManifest | None = None
) -> RenderedTradition:
    """Pack fragments when the pack has them; otherwise neutral wording from the canonical ids."""
    parts = {
        "tradition_theme": signature.anchor_value,
        "tradition_practice": signature.dominant_behavior,
        "tradition_occasion": signature.dominant_event,
    }
    rng = DeterministicPRNG.from_seed(
        "tradition_render",
        RENDER_VERSION,
        signature.core_id,
        pack.key if pack else "neutral",
        str(pack.version) if pack else "-",
    )
    words = {}
    for category, item_id in parts.items():
        variants = pack.realization(category, item_id) if pack else ()
        words[category.removeprefix("tradition_")] = (
            rng.fork(category).choose(variants) if variants else _humanize(item_id)
        )

    name_forms = pack.realization("tradition_name", "form") if pack else ()
    line_forms = pack.realization("tradition_line", "form") if pack else ()
    if name_forms:
        name = _title(rng.fork("name").choose(name_forms).format_map(words))
    else:
        word = TermResolver(pack).resolve("tradition")
        name = _title(f"{words['theme']} {words['practice']} {word}")
    if line_forms:
        line = rng.fork("line").choose(line_forms).format_map(words)
    else:
        line = (
            f"{words['practice']} for the sake of {words['theme']}, "
            f"most often around {words['occasion']} events."
        )
    return RenderedTradition(signature.key, name, apply_case(line, "sentence"))
