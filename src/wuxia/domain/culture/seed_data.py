"""Seed metadata for culture packs. These are flavor-only data and must not alter mechanics."""

from __future__ import annotations

CULTURE_PACKS: dict[str, dict[str, object]] = {
    "eastern_realm": {
        "slug": "eastern_realm",
        "display_name": "Eastern Realm",
        "default_locale": "zh-Hans",
        "theme": "cultivation",
        "lore_summary": (
            'A disciplined realm shaped by sect lineage, ancestral memory'
            ', and measured ritual.'
        ),
        "version": "1.0.0",
        "is_active": True,
        "motifs": ["moonlight", "bamboo", "lantern smoke"],
        "titles": {
            "master": "师尊",
            "elder": "长老",
            "disciple": "弟子",
            "envoy": "使者",
            "lord": "宗主",
        },
        "templates": {
            "training": {
                "zh-Hans": (
                    '{subject} stood beneath the {motif}, the practice field brea'
                    'thing with disciplined rhythm as {detail}.'
                ),
                "en-US": (
                    '{subject} stood beneath the {motif}, the practice field movi'
                    'ng with disciplined rhythm as {detail}.'
                ),
            },
            "breakthrough": {
                "zh-Hans": (
                    '{subject} crossed a decisive threshold while the bell of the'
                    ' mountain temple answered the change.'
                ),
                "en-US": (
                    '{subject} crossed a decisive threshold while the mountain te'
                    'mple bell answered the change.'
                ),
            },
            "conflict": {
                "zh-Hans": (
                    'The courtyard fell still as {subject} met {target} in a clas'
                    'h that was measured before it was fierce.'
                ),
                "en-US": (
                    'The courtyard fell still as {subject} met {target} in a clas'
                    'h that was measured before it was fierce.'
                ),
            },
            "diplomacy": {
                "zh-Hans": (
                    'An envoy arrived with formal courtesy, and {subject} receive'
                    'd the overture from {target} beneath the lanterns.'
                ),
                "en-US": (
                    'An envoy arrived with formal courtesy, and {subject} receive'
                    'd the overture from {target} beneath the lanterns.'
                ),
            },
            "trade": {
                "zh-Hans": (
                    'The market road opened with careful exchange as {subject} ne'
                    'gotiated a trade with {target}.'
                ),
                "en-US": (
                    'The market road opened with careful exchange as {subject} ne'
                    'gotiated trade with {target}.'
                ),
            },
            "espionage": {
                "zh-Hans": (
                    'A quiet hand moved in the shadows while {subject} watched fo'
                    'r hidden signs from {target}.'
                ),
                "en-US": (
                    'A quiet hand moved in the shadows while {subject} watched fo'
                    'r hidden signs from {target}.'
                ),
            },
            "competition": {
                "zh-Hans": (
                    'The sect banners rose against the wind as {subject} and {tar'
                    'get} entered a public contest of prestige.'
                ),
                "en-US": (
                    'The sect banners rose against the wind as {subject} and {tar'
                    'get} entered a public contest of prestige.'
                ),
            },
            "discovery": {
                "zh-Hans": (
                    'A hidden path yielded its secret to {subject}, and the mount'
                    'ain seemed to approve the finding.'
                ),
                "en-US": (
                    'A hidden path yielded its secret to {subject}, and the mount'
                    'ain seemed to approve the finding.'
                ),
            },
        },
    },
    "western_kingdom": {
        "slug": "western_kingdom",
        "display_name": "Western Kingdom",
        "default_locale": "en-GB",
        "theme": "courtly",
        "lore_summary": (
            'A stately kingdom of banners, noble rivalry, and public ritu'
            'al under a crown.'
        ),
        "version": "1.0.0",
        "is_active": True,
        "motifs": ["bannered tower", "iron gate", "winter torchlight"],
        "titles": {
            "master": "Lord",
            "elder": "Steward",
            "disciple": "Retainer",
            "envoy": "Emissary",
            "lord": "Marshal",
        },
        "templates": {
            "training": {
                "en-GB": "{subject} trained beneath the {motif}, every move measured as {detail}.",
                "en-US": (
                    '{subject} trained beneath the {motif}, every movement measur'
                    'ed as {detail}.'
                ),
            },
            "breakthrough": {
                "en-GB": (
                    'At the gatehouse, {subject} crossed a decisive threshold and'
                    ' the court took notice.'
                ),
                "en-US": (
                    'At the gatehouse, {subject} crossed a decisive threshold and'
                    ' the court took notice.'
                ),
            },
            "conflict": {
                "en-GB": (
                    'The hall grew tense as {subject} met {target} in a clash wit'
                    'h the dignity of a formal challenge.'
                ),
                "en-US": (
                    'The hall grew tense as {subject} met {target} in a clash wit'
                    'h the dignity of a formal challenge.'
                ),
            },
            "diplomacy": {
                "en-GB": (
                    'An emissary arrived in full ceremony and {subject} received '
                    'the terms from {target} beneath the banners.'
                ),
                "en-US": (
                    'An emissary arrived in full ceremony and {subject} received '
                    'the terms from {target} beneath the banners.'
                ),
            },
            "trade": {
                "en-GB": (
                    'The market quarter opened its doors as {subject} negotiated '
                    'trade with {target} under royal watch.'
                ),
                "en-US": (
                    'The market quarter opened its doors as {subject} negotiated '
                    'trade with {target} under royal watch.'
                ),
            },
            "espionage": {
                "en-GB": (
                    'A covert whisper moved through the halls while {subject} wat'
                    'ched for hidden signs from {target}.'
                ),
                "en-US": (
                    'A covert whisper moved through the halls while {subject} wat'
                    'ched for hidden signs from {target}.'
                ),
            },
            "competition": {
                "en-GB": (
                    'The war drums sounded across the courtyard as {subject} and '
                    '{target} entered a public contest of prestige.'
                ),
                "en-US": (
                    'The war drums sounded across the courtyard as {subject} and '
                    '{target} entered a public contest of prestige.'
                ),
            },
            "discovery": {
                "en-GB": (
                    'A hidden passage yielded a secret to {subject}, and the cour'
                    't felt the weight of the finding.'
                ),
                "en-US": (
                    'A hidden passage yielded a secret to {subject}, and the cour'
                    't felt the weight of the finding.'
                ),
            },
        },
    },
}
