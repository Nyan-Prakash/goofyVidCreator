"""Commentary niche pack for internet commentary and video essay content."""

import re

from vo2viz.niche_packs.base import NichePack


class CommentaryNichePack(NichePack):
    """Niche pack for internet commentary, video essays, and reaction content."""

    @property
    def name(self) -> str:
        return "commentary"

    def get_topic_modifiers(self) -> list[str]:
        return [
            "commentary",
            "video essay",
            "explained",
            "breakdown",
            "analysis",
            "reaction",
            "drama",
        ]

    def get_absurd_terms(self) -> list[str]:
        return [
            "among us meme",
            "vine boom sound effect",
            "emotional damage",
            "oof size large",
            "visible confusion",
            "parkour meme",
            "surprised pikachu",
            "stonks meme man",
            "galaxy brain",
            "curb your enthusiasm",
            "directed by robert b weide",
            "to be continued jojo",
        ]

    def get_reaction_terms(self) -> list[str]:
        return [
            "reaction face meme",
            "facepalm compilation",
            "confused reaction",
            "shocked face meme",
            "disappointed reaction",
            "cringe reaction",
            "bruh moment",
            "visible frustration",
            "dramatic zoom face",
        ]

    def get_literal_gag_terms(self) -> list[str]:
        return [
            "clown makeup meme",
            "circus music",
            "train wreck footage",
            "dumpster fire literal",
            "sinking ship",
            "car crash slow motion",
            "falling dominos",
            "jenga tower collapse",
        ]

    def get_entity_patterns(self) -> list[re.Pattern]:
        return [
            # Internet culture
            re.compile(r"\b(?:meme|viral|trending|twitter|tiktok|reddit|youtube)\b", re.I),
            # Content types
            re.compile(r"\b(?:drama|controversy|beef|cancelled|exposed|called out)\b", re.I),
            # Commentary terms
            re.compile(r"\b(?:take|opinion|hot take|unpopular opinion|rant)\b", re.I),
        ]

    def get_texture_queries(self) -> list[str]:
        return [
            "vaporwave aesthetic",
            "glitch effect footage",
            "neon lights background",
            "lo-fi background",
            "retro tv static",
            "aesthetic compilation",
            "internet culture montage",
        ]
