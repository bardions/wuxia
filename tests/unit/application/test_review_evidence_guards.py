from __future__ import annotations

import uuid
from unittest.mock import AsyncMock

import pytest

from wuxia.application.discovery_contest_service import DiscoveryContestService
from wuxia.application.legendary_discovery_service import LegendaryDiscoveryService
from wuxia.application.world_history_engine import WorldHistoryEngine
from wuxia.domain.discoveries.legendary import LegendaryEvidenceKind, LegendaryPolarity
from wuxia.domain.event_sourcing.events import RECORD_REVIEW_EVENT_KINDS
from wuxia.domain.events.models import RECORD_REVIEW_EVENT_TYPES
from wuxia.domain.history.engine import HistoryEvidenceKind, HistoryPolarity
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM


@pytest.mark.asyncio
async def test_review_event_kinds_cannot_be_discovery_contest_sources() -> None:
    sect_id = uuid.uuid4()
    for index, event_kind in enumerate(
        sorted(RECORD_REVIEW_EVENT_KINDS, key=lambda item: item.value)
    ):
        event_id = uuid.UUID(int=900 + index)
        service = DiscoveryContestService(AsyncMock())
        service._require_world_event = AsyncMock(
            return_value=WorldEventORM(
                event_id=event_id,
                sect_id=sect_id,
                kind=event_kind.value,
                payload={
                    "interpretation_evidence": [
                        {
                            "discovery_id": str(uuid.uuid4()),
                            "candidate_key": "supported_reading",
                            "evidence_kind": "primary_record",
                            "polarity": "supports",
                        }
                    ]
                },
            )
        )

        with pytest.raises(ValueError, match="review lifecycle events"):
            await service._candidate_from_sources(
                contest_id=uuid.uuid4(),
                discovery_id=uuid.uuid4(),
                sect_id=sect_id,
                candidate_key="supported_reading",
                evidence_event_ids=(event_id,),
                synthesized_from=(),
            )


def test_review_events_cannot_be_legendary_counterevidence() -> None:
    sect_id = uuid.uuid4()
    declaration = {"counterevidence_basis": "record_conflict"}
    for index, event_type in enumerate(
        sorted(RECORD_REVIEW_EVENT_TYPES, key=lambda item: item.value)
    ):
        source = EventORM(
            id=uuid.UUID(int=1000 + index),
            sect_id=sect_id,
            event_type=event_type,
            context={"legendary_evidence": [declaration]},
        )

        assert not LegendaryDiscoveryService._source_qualifies(
            evidence_kind=LegendaryEvidenceKind.COUNTER_EVIDENCE,
            polarity=LegendaryPolarity.CONTRADICTS,
            source_type="event",
            source=source,
            declaration=declaration,
        )


def test_review_event_store_kinds_cannot_be_legendary_counterevidence() -> None:
    sect_id = uuid.uuid4()
    declaration = {"counterevidence_basis": "record_conflict"}
    for index, event_kind in enumerate(
        sorted(RECORD_REVIEW_EVENT_KINDS, key=lambda item: item.value)
    ):
        source = WorldEventORM(
            event_id=uuid.UUID(int=1100 + index),
            sect_id=sect_id,
            kind=event_kind.value,
            payload={"legendary_evidence": [declaration]},
        )

        assert not LegendaryDiscoveryService._source_qualifies(
            evidence_kind=LegendaryEvidenceKind.COUNTER_EVIDENCE,
            polarity=LegendaryPolarity.CONTRADICTS,
            source_type="world",
            source=source,
            declaration=declaration,
        )


@pytest.mark.asyncio
async def test_review_events_cannot_be_world_history_evidence() -> None:
    sect_id = uuid.uuid4()
    entity_id = uuid.uuid4()
    generation_id = uuid.uuid4()
    engine = WorldHistoryEngine(AsyncMock())
    sources = [
        (
            "world",
            WorldEventORM(
                event_id=uuid.uuid4(),
                sect_id=sect_id,
                kind=event_kind.value,
                payload={},
            ),
        )
        for event_kind in RECORD_REVIEW_EVENT_KINDS
    ] + [
        (
            "event",
            EventORM(
                id=uuid.uuid4(),
                sect_id=sect_id,
                event_type=event_type,
                context={},
            ),
        )
        for event_type in RECORD_REVIEW_EVENT_TYPES
    ]
    for source_type, source in sources:
        payload = source.payload if source_type == "world" else source.context
        payload["world_history_evidence"] = [
            {
                "entity_id": str(entity_id),
                "generation_id": str(generation_id),
                "evidence_kind": HistoryEvidenceKind.COUNTER_EVIDENCE.value,
                "polarity": HistoryPolarity.CONTRADICTS.value,
                "weight": 1,
            }
        ]
        payload["history_counter_evidence"] = {
            "entity_id": str(entity_id),
            "basis_key": "record_conflict",
        }

        assert not await engine._source_qualifies(
            source=source,
            source_type=source_type,
            entity_id=entity_id,
            evidence_kind=HistoryEvidenceKind.COUNTER_EVIDENCE,
            polarity=HistoryPolarity.CONTRADICTS,
            generation_id=generation_id,
            weight=1,
        )
