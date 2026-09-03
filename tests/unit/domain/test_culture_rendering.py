"""Focused tests for culture-pack rendering and canonical interaction invariants."""

from __future__ import annotations

import uuid

from wuxia.domain.culture.models import (
    InteractionLane,
    InteractionStatus,
    contract_for_interaction,
)
from wuxia.domain.culture.rendering import render_event_text


def test_render_event_text_uses_culture_specific_templates() -> None:
    eastern = render_event_text(
        event_type="training",
        subject="Lin Hui",
        detail="a strict form of breath control",
        culture_slug="eastern_realm",
        locale="zh-Hans",
    )
    western = render_event_text(
        event_type="training",
        subject="Lady Elowen",
        detail="a strict form of breath control",
        culture_slug="western_kingdom",
        locale="en-GB",
    )

    assert "Lin Hui" in eastern
    assert "Lady Elowen" in western
    assert "training" not in eastern.lower() or "practice" in eastern.lower()
    assert "training" not in western.lower() or "trained" in western.lower()


def test_render_event_text_maintains_canonical_subject_target_shape() -> None:
    text = render_event_text(
        event_type="conflict",
        subject="Alder",
        target="Riven",
        culture_slug="eastern_realm",
        locale="en-US",
    )

    assert "Alder" in text
    assert "Riven" in text
    assert "conflict" not in text.lower()


def test_interaction_contract_remains_canonical_across_cultures() -> None:
    contract = contract_for_interaction(
        source_sect_id=uuid.uuid4(),
        target_sect_id=uuid.uuid4(),
        lane=InteractionLane.DIPLOMACY,
        intensity=0.72,
        status=InteractionStatus.ACTIVE,
        summary="A formal envoy arrives.",
    )

    assert contract.canonical_event_type == "diplomacy"
    assert contract.lane is InteractionLane.DIPLOMACY
    assert 0.0 <= contract.intensity <= 1.0
    assert contract.status is InteractionStatus.ACTIVE


def test_interaction_contract_rejects_invalid_intensity() -> None:
    try:
        contract_for_interaction(
            source_sect_id=uuid.uuid4(),
            target_sect_id=uuid.uuid4(),
            lane=InteractionLane.ESPIONAGE,
            intensity=1.7,
        )
        raise AssertionError("Expected ValueError for invalid interaction intensity")
    except ValueError:
        pass


def test_culture_rendering_preserves_canonical_event_semantics() -> None:
    eastern = render_event_text(
        event_type="diplomacy",
        subject="Ashen Sect",
        target="Cloud Harbor",
        culture_slug="eastern_realm",
        locale="zh-Hans",
    )
    western = render_event_text(
        event_type="diplomacy",
        subject="Ashen Sect",
        target="Cloud Harbor",
        culture_slug="western_kingdom",
        locale="en-GB",
    )

    assert "Ashen Sect" in eastern
    assert "Cloud Harbor" in eastern
    assert "Ashen Sect" in western
    assert "Cloud Harbor" in western
    assert "diplomacy" not in eastern.lower()
    assert "diplomacy" not in western.lower()
    assert "envoy" in eastern.lower() or "emissary" in western.lower()


def test_locale_output_remains_presentation_only() -> None:
    eastern = render_event_text(
        event_type="trade",
        subject="Verdant Hall",
        target="Stone Market",
        culture_slug="eastern_realm",
        locale="zh-Hans",
    )
    western = render_event_text(
        event_type="trade",
        subject="Verdant Hall",
        target="Stone Market",
        culture_slug="western_kingdom",
        locale="en-GB",
    )

    assert eastern != western
    assert "Verdant Hall" in eastern
    assert "Stone Market" in eastern
    assert "Verdant Hall" in western
    assert "Stone Market" in western
    for forbidden in ("gain", "lose", "resource", "xp", "power", "gold", "reputation"):
        assert forbidden not in eastern.lower()
        assert forbidden not in western.lower()
