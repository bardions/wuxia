"""Resolve the display terminology for a sect at the API boundary. Reads only; never writes."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.culture.errors import PackError
from wuxia.domain.culture.manifest import PackManifest
from wuxia.domain.culture.terms import TermResolver
from wuxia.domain.culture.version import PackPin
from wuxia.infrastructure.database.orm.agents import AgentORM

# Sects created before culture packs existed have no pin; they were always Wuxia-flavored.
LEGACY_PACK_KEY = "wuxia"


async def resolve_sect_pack(session: AsyncSession, sect_id: uuid.UUID) -> PackManifest:
    registry = builtin_registry()
    rows = (
        await session.scalars(
            select(AgentORM.traits)
            .where(AgentORM.sect_id == sect_id)
            .order_by(AgentORM.created_at.asc(), AgentORM.id.asc())
            .limit(1)
        )
    ).all()
    for traits in rows:
        pin = traits[0].get("culture_pack") if isinstance(traits, list) and traits else None
        if isinstance(pin, dict):
            try:
                return registry.resolve(PackPin.from_dict(pin))
            except PackError:
                break  # unknown or altered pin: fall back rather than fail the page
    return registry.latest(LEGACY_PACK_KEY)


async def resolve_sect_terms(session: AsyncSession, sect_id: uuid.UUID) -> TermResolver:
    return TermResolver(await resolve_sect_pack(session, sect_id))
