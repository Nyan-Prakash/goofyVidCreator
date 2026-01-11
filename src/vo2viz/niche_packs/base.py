"""Base class for niche packs."""

import re
from abc import ABC, abstractmethod


class NichePack(ABC):
    """Base class for niche-specific query configurations."""

    @property
    @abstractmethod
    def name(self) -> str:
        """The niche pack name."""
        pass

    @abstractmethod
    def get_topic_modifiers(self) -> list[str]:
        """Get terms to append to topic queries for this niche."""
        pass

    @abstractmethod
    def get_absurd_terms(self) -> list[str]:
        """Get absurd/meme terms for ABSURD_STOCK cutaway style."""
        pass

    @abstractmethod
    def get_reaction_terms(self) -> list[str]:
        """Get reaction-specific terms for this niche."""
        pass

    @abstractmethod
    def get_literal_gag_terms(self) -> list[str]:
        """Get terms for LITERAL_GAG cutaway style."""
        pass

    @abstractmethod
    def get_entity_patterns(self) -> list[re.Pattern]:
        """Get regex patterns for niche-specific entities."""
        pass

    def get_texture_queries(self) -> list[str]:
        """Get generic b-roll texture queries for this niche."""
        return [
            "stock footage background",
            "abstract motion graphics",
            "office work footage",
        ]


class GeneralNichePack(NichePack):
    """Default/general purpose niche pack."""

    @property
    def name(self) -> str:
        return "general"

    def get_topic_modifiers(self) -> list[str]:
        return [
            "b roll footage",
            "stock footage",
            "video background",
        ]

    def get_absurd_terms(self) -> list[str]:
        return [
            "confused meme",
            "dramatic zoom",
            "chaos stock footage",
            "explosion walk away",
        ]

    def get_reaction_terms(self) -> list[str]:
        return [
            "reaction face",
            "facepalm",
            "shocked reaction",
            "confused reaction",
        ]

    def get_literal_gag_terms(self) -> list[str]:
        return [
            "stock footage funny",
            "meme video",
            "fail compilation",
        ]

    def get_entity_patterns(self) -> list[re.Pattern]:
        return []


def get_niche_pack(name: str) -> NichePack:
    """Get a niche pack by name.

    Args:
        name: Niche pack name (finance, tech, history, commentary, general)

    Returns:
        The appropriate NichePack instance
    """
    from vo2viz.niche_packs.commentary import CommentaryNichePack
    from vo2viz.niche_packs.finance import FinanceNichePack
    from vo2viz.niche_packs.history import HistoryNichePack
    from vo2viz.niche_packs.tech import TechNichePack

    packs: dict[str, type[NichePack]] = {
        "general": GeneralNichePack,
        "finance": FinanceNichePack,
        "tech": TechNichePack,
        "history": HistoryNichePack,
        "commentary": CommentaryNichePack,
    }

    pack_class = packs.get(name.lower(), GeneralNichePack)
    return pack_class()
