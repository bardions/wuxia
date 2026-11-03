"""Culture-aware rendering for canonical event data."""

from __future__ import annotations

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
        template_map = templates.get(event_type, {})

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

        motif = (culture.get("motifs") or ["moonlight"])[0]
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
