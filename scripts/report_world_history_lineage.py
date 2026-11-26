"""Report readiness of explicitly supplied generation IDs using a read-only database transaction."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from wuxia.application.world_history_engine import WorldHistoryEngine


async def report(
    database_url: str,
    *,
    sect_id: uuid.UUID,
    actor_id: uuid.UUID,
    generation_id: uuid.UUID,
    ancestor_ids: tuple[uuid.UUID, ...],
) -> dict[str, object]:
    engine = create_async_engine(database_url)
    try:
        async with AsyncSession(engine) as session:
            await session.execute(text("SET TRANSACTION READ ONLY"))
            readiness = await WorldHistoryEngine(session).inspect_generation_lineage(
                sect_id=sect_id,
                actor_id=actor_id,
                generation_id=generation_id,
                source_generation_ids=ancestor_ids,
            )
        return {
            "sect_id": str(sect_id),
            "generation_id": str(generation_id),
            "supported": [str(item) for item in readiness.supported],
            "unavailable": [str(item) for item in readiness.unavailable],
            "rejected": [str(item) for item in readiness.rejected],
            "latest_simulation_date": (
                readiness.latest_simulation_date.isoformat()
                if readiness.latest_simulation_date is not None
                else None
            ),
        }
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sect-id", type=uuid.UUID, required=True)
    parser.add_argument("--actor-id", type=uuid.UUID, required=True)
    parser.add_argument("--generation-id", type=uuid.UUID, required=True)
    parser.add_argument("--ancestor-id", type=uuid.UUID, action="append", required=True)
    args = parser.parse_args()
    database_url = os.environ.get("WORLD_HISTORY_READONLY_URL")
    if not database_url:
        parser.error("WORLD_HISTORY_READONLY_URL must be set")
    result = asyncio.run(
        report(
            database_url,
            sect_id=args.sect_id,
            actor_id=args.actor_id,
            generation_id=args.generation_id,
            ancestor_ids=tuple(args.ancestor_id),
        )
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
