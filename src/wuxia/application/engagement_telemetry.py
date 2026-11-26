from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.core.config import settings
from wuxia.infrastructure.database.orm.player_engagement_events import PlayerEngagementEventORM


def record_engagement_event(
    *,
    session: AsyncSession,
    player_id: uuid.UUID,
    sect_id: uuid.UUID | None,
    event_type: str,
    metadata: dict[str, object] | None = None,
) -> None:
    if not settings.enable_server_telemetry:
        return
    session.add(
        PlayerEngagementEventORM(
            player_id=player_id,
            sect_id=sect_id,
            event_type=event_type,
            payload=metadata,
            created_at=datetime.now(tz=UTC),
        )
    )
