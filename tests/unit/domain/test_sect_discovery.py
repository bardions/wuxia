"""
Unit tests for Realm Discovery and Sect Recognition State Machine (ALPHA-21).
"""

import uuid
from datetime import UTC, datetime

from wuxia.domain.sect.discovery import (
    SectDiscoveryDossier,
    SectRecognitionStage,
    advance_discovery_dossier,
    derive_recognition_stage,
)


def test_derive_recognition_stage_thresholds():
    assert derive_recognition_stage(visibility_score=5.0) == SectRecognitionStage.UNKNOWN
    assert derive_recognition_stage(visibility_score=15.0) == SectRecognitionStage.RUMOR
    assert derive_recognition_stage(visibility_score=45.0) == SectRecognitionStage.RECOGNITION
    assert derive_recognition_stage(visibility_score=75.0) == SectRecognitionStage.DISCOVERY
    assert (
        derive_recognition_stage(visibility_score=20.0, has_contact_event=True)
        == SectRecognitionStage.CONTACT
    )
    assert (
        derive_recognition_stage(visibility_score=20.0, has_active_relation=True)
        == SectRecognitionStage.RELATIONSHIP
    )


def test_advance_discovery_dossier_lifecycle():
    observer_id = uuid.uuid4()
    target_id = uuid.uuid4()
    t0 = datetime(2026, 9, 14, 10, 0, tzinfo=UTC)

    dossier = SectDiscoveryDossier(
        id=uuid.uuid4(),
        observer_sect_id=observer_id,
        target_sect_id=target_id,
        target_sect_name="Nine Suns Citadel",
        stage=SectRecognitionStage.UNKNOWN,
        visibility_score=0.0,
    )

    # 1. Rumor signal (+15 visibility)
    e1 = uuid.uuid4()
    dossier = advance_discovery_dossier(
        dossier,
        signal_strength=15.0,
        event_id=e1,
        event_time=t0,
        revealed_doctrine="Solar alchemy and righteous fire.",
    )
    assert dossier.stage == SectRecognitionStage.RUMOR
    assert dossier.visibility_score == 15.0
    assert dossier.known_doctrine == "Solar alchemy and righteous fire."
    assert dossier.provenance_event_ids == (e1,)

    # 2. Recognition signal (+25 visibility -> 40.0)
    e2 = uuid.uuid4()
    dossier = advance_discovery_dossier(
        dossier,
        signal_strength=25.0,
        event_id=e2,
        event_time=t0,
        revealed_traditions=["fire", "alchemy"],
    )
    assert dossier.stage == SectRecognitionStage.RECOGNITION
    assert dossier.visibility_score == 40.0
    assert dossier.known_traditions == ("alchemy", "fire")
    assert dossier.provenance_event_ids == (e1, e2)

    # 3. Direct Contact event
    e3 = uuid.uuid4()
    dossier = advance_discovery_dossier(
        dossier,
        signal_strength=10.0,
        event_id=e3,
        event_time=t0,
        is_contact_event=True,
    )
    assert dossier.stage == SectRecognitionStage.CONTACT
    assert dossier.visibility_score == 50.0

    # 4. Active Relationship established
    e4 = uuid.uuid4()
    dossier = advance_discovery_dossier(
        dossier,
        signal_strength=20.0,
        event_id=e4,
        event_time=t0,
        is_relation_active=True,
    )
    assert dossier.stage == SectRecognitionStage.RELATIONSHIP
    assert dossier.visibility_score == 70.0
    assert len(dossier.provenance_event_ids) == 4
