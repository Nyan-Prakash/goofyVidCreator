"""Tech niche pack for technology and software content."""

import re

from vo2viz.niche_packs.base import NichePack


class TechNichePack(NichePack):
    """Niche pack for technology, software, and programming content."""

    @property
    def name(self) -> str:
        return "tech"

    def get_topic_modifiers(self) -> list[str]:
        return [
            "programming",
            "software",
            "technology",
            "coding",
            "developer",
            "computer science",
            "tech industry",
        ]

    def get_absurd_terms(self) -> list[str]:
        return [
            "hackerman meme",
            "it crowd fire",
            "blue screen death",
            "sudo rm rf",
            "stack overflow copy paste",
            "programmer typing fast",
            "robot uprising meme",
            "ai taking over",
            "spaghetti code",
        ]

    def get_reaction_terms(self) -> list[str]:
        return [
            "developer reaction",
            "programmer frustrated",
            "code working surprised",
            "bug found reaction",
            "deploy friday reaction",
            "production down panic",
        ]

    def get_literal_gag_terms(self) -> list[str]:
        return [
            "server room fire",
            "tangled cables mess",
            "old computer slow",
            "spinning loading cursor",
            "error message popup",
            "crashed computer",
            "keyboard smash",
            "monitor throw",
        ]

    def get_entity_patterns(self) -> list[re.Pattern]:
        return [
            # Programming languages
            re.compile(r"\b(?:python|javascript|rust|golang|java|typescript|react|node)\b", re.I),
            # Tech companies
            re.compile(r"\b(?:google|apple|microsoft|amazon|meta|openai|nvidia)\b", re.I),
            # Tech concepts
            re.compile(r"\b(?:ai|ml|machine learning|api|cloud|kubernetes|docker)\b", re.I),
            # Platforms
            re.compile(r"\b(?:github|stackoverflow|linux|windows|macos)\b", re.I),
        ]

    def get_texture_queries(self) -> list[str]:
        return [
            "coding screen timelapse",
            "server room b roll",
            "data center footage",
            "typing keyboard close up",
            "circuit board macro",
            "tech office startup",
            "robot arm industrial",
        ]
