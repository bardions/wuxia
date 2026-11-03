"""Unit tests for rival sect chronicle prompt generation."""

import uuid
from datetime import UTC, datetime, timedelta

from wuxia.domain.sect.rival_sects import RivalSectDailyEvent, RivalSectEventType
from wuxia.infrastructure.ai.storyteller import (
    ChronicleStyle,
    RivalSectChronicleRequest,
    build_rival_sect_chronicle_prompt,
)


def _event(kind: RivalSectEventType, severity: float, offset: int) -> RivalSectDailyEvent:
    return RivalSectDailyEvent(
        id=uuid.uuid4(),
        player_sect_id=uuid.uuid4(),
        rival_sect_id=uuid.uuid4(),
        event_type=kind,
        severity=severity,
        headline=f"{kind} headline",
        summary=f"{kind} summary",
        payload={"signal": severity},
        occurred_at=datetime.now(UTC) + timedelta(minutes=offset),
    )


def test_build_rival_sect_prompt_sorts_and_limits_events():
    events = [
        _event(RivalSectEventType.TRADE, 0.45, 10),
        _event(RivalSectEventType.ESPIONAGE, 0.88, 20),
        _event(RivalSectEventType.DIPLOMACY, 0.52, 30),
    ]

    prompt, trimmed = build_rival_sect_chronicle_prompt(
        RivalSectChronicleRequest(
            sect_name="Iron Fist Sect",
            rival_sect_name="Azure Crane Pavilion",
            events=events,
            style=ChronicleStyle.DRAMATIC,
            locale="zh-CN",
            max_events=2,
        )
    )

    assert len(trimmed) == 2
    assert trimmed[0].event_type is RivalSectEventType.ESPIONAGE
    assert "Primary sect: Iron Fist Sect" in prompt
    assert "Rival sect: Azure Crane Pavilion" in prompt
    assert "Locale: zh-CN" in prompt
    assert "Style: dramatic" in prompt
