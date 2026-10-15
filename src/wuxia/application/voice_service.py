"""Build the render-only voice directive for a sect's pinned culture pack. Reads only."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.term_service import resolve_sect_pack
from wuxia.domain.culture.manifest import PackManifest
from wuxia.domain.culture.terms import TermResolver
from wuxia.domain.culture.voice import VoiceDirective

# The words the simulation and its events expose, per canonical term key.
SYSTEM_WORDS: tuple[tuple[str, str], ...] = (
    ("community_kind", "sect"),
    ("founder", "sect master"),
    ("founding_elder", "founding elder"),
    ("elder", "elder"),
    ("disciple", "disciple"),
    ("practitioner", "cultivator"),
    ("cultivation", "cultivation"),
    ("qi", "qi"),
    ("chronicle", "chronicle"),
)


def build_voice_directive(pack: PackManifest) -> VoiceDirective:
    terms = TermResolver(pack)
    voice = pack.voice_card
    wording = tuple(
        (system, shown)
        for key, system in SYSTEM_WORDS
        if (shown := terms.resolve(key)).casefold() != system.casefold()
    )
    return VoiceDirective(
        pack_key=pack.key,
        pack_version=str(pack.version),
        form=voice.form,
        form_label=terms.resolve("chronicle", case="title"),
        summary=voice.summary,
        tone=voice.tone,
        calendar=voice.calendar,
        lexicon=voice.lexicon,
        banned=voice.banned,
        wording=wording,
    )


async def resolve_sect_voice(session: AsyncSession, sect_id: uuid.UUID) -> VoiceDirective:
    return build_voice_directive(await resolve_sect_pack(session, sect_id))
