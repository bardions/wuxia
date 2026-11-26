"""Culture-aware rendering for canonical event data."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from wuxia.domain.culture.seed_data import CULTURE_PACKS


@dataclass(frozen=True)
class CulturePackRenderer:
    """Render a canonical event into a culture-aligned narrative sentence."""

    culture_slug: str = "eastern_realm"
    locale: str = "en-US"

    def render(
        self,
        *,
        event_type: str,
        subject: str,
        target: str | None = None,
        detail: str = "a measured act of discipline",
        context: dict[str, Any] | None = None,
    ) -> str:
        """Convert canonical data into culture-aware prose without inventing gameplay facts."""

        culture = CULTURE_PACKS.get(self.culture_slug, CULTURE_PACKS["eastern_realm"])
        templates = culture["templates"]
        if not isinstance(templates, Mapping):
            raise TypeError("Culture pack templates must be a mapping")
        template_map = templates.get(event_type, {})
        if not isinstance(template_map, Mapping):
            raise TypeError(f"Culture templates for {event_type!r} must be a mapping")

        locale_candidates = [self.locale, culture["default_locale"], "en-US"]
        chosen = next(
            (template_map[loc] for loc in locale_candidates if loc in template_map),
            next(
                iter(template_map.values()),
                "{subject} took action in a {event_type}-related moment.",
            ),
        )

        if isinstance(chosen, dict):
            chosen = next(iter(chosen.values()))
        if not isinstance(chosen, str):
            raise TypeError("Culture template must resolve to a string")

        motifs = culture.get("motifs")
        if motifs is None:
            motif = "moonlight"
        elif isinstance(motifs, list) and motifs and isinstance(motifs[0], str):
            motif = motifs[0]
        else:
            raise TypeError("Culture pack motifs must be a non-empty list of strings")
        effective_context = context or {}
        target_text = target or effective_context.get("target", "the assembled sect")
        detail_text = detail or effective_context.get("detail", "a measured act of discipline")

        return chosen.format(
            subject=subject,
            target=target_text,
            detail=detail_text,
            motif=motif,
            event_type=event_type,
        )


def render_event_text(
    *,
    event_type: str,
    subject: str,
    target: str | None = None,
    detail: str = "a measured act of discipline",
    culture_slug: str = "eastern_realm",
    locale: str = "en-US",
    context: dict[str, Any] | None = None,
) -> str:
    renderer = CulturePackRenderer(culture_slug=culture_slug, locale=locale)
    return renderer.render(
        event_type=event_type,
        subject=subject,
        target=target,
        detail=detail,
        context=context,
    )
