"""History niche pack for historical and documentary content."""

import re

from vo2viz.niche_packs.base import NichePack


class HistoryNichePack(NichePack):
    """Niche pack for history, documentary, and educational historical content."""

    @property
    def name(self) -> str:
        return "history"

    def get_topic_modifiers(self) -> list[str]:
        return [
            "historical footage",
            "documentary",
            "archive",
            "history",
            "vintage",
            "old footage",
            "historical event",
        ]

    def get_absurd_terms(self) -> list[str]:
        return [
            "oversimplified meme",
            "history channel aliens",
            "narrator dramatic pause",
            "dramatic reenactment funny",
            "old timey music",
            "sepia filter meme",
            "ancient discovery",
        ]

    def get_reaction_terms(self) -> list[str]:
        return [
            "historian reaction",
            "discovery shocked",
            "archaeological find reaction",
            "museum reveal",
            "document found reaction",
        ]

    def get_literal_gag_terms(self) -> list[str]:
        return [
            "explosion historical",
            "battle scene dramatic",
            "old map animation",
            "timeline scroll",
            "portrait zoom dramatic",
            "dusty book opening",
            "artifact reveal",
        ]

    def get_entity_patterns(self) -> list[re.Pattern]:
        return [
            # Historical periods
            re.compile(r"\b(?:medieval|renaissance|victorian|ancient|roman|greek|egyptian)\b", re.I),
            # Wars
            re.compile(r"\b(?:world war|civil war|revolution|wwi|wwii|ww1|ww2)\b", re.I),
            # Historical figures (common)
            re.compile(r"\b(?:napoleon|caesar|cleopatra|lincoln|churchill|hitler|stalin)\b", re.I),
            # Centuries
            re.compile(r"\b\d{1,2}(?:st|nd|rd|th)\s+century\b", re.I),
        ]

    def get_texture_queries(self) -> list[str]:
        return [
            "archival footage vintage",
            "old photographs slideshow",
            "map animation historical",
            "sepia tone footage",
            "museum artifacts",
            "ancient ruins b roll",
            "historical documents",
            "period costumes footage",
        ]
