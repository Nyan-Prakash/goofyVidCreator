"""Finance niche pack for financial/investing content."""

import re

from vo2viz.niche_packs.base import NichePack


class FinanceNichePack(NichePack):
    """Niche pack for finance, investing, and economics content."""

    @property
    def name(self) -> str:
        return "finance"

    def get_topic_modifiers(self) -> list[str]:
        return [
            "stock market",
            "trading",
            "investing",
            "financial",
            "money",
            "economy",
            "business news",
        ]

    def get_absurd_terms(self) -> list[str]:
        return [
            "money printer go brrr",
            "stonks meme",
            "to the moon",
            "diamond hands",
            "ape strong together",
            "this is fine fire dog",
            "jerome powell printer",
            "wsb wallstreetbets",
            "bear vs bull",
        ]

    def get_reaction_terms(self) -> list[str]:
        return [
            "trader reaction",
            "market crash reaction",
            "stock surprised face",
            "investor shocked",
            "portfolio down reaction",
            "profit celebration",
        ]

    def get_literal_gag_terms(self) -> list[str]:
        return [
            "empty wallet",
            "burning money",
            "piggy bank smash",
            "credit card declined",
            "receipt long",
            "bills stack",
            "coins falling",
            "bank run",
            "atm error",
        ]

    def get_entity_patterns(self) -> list[re.Pattern]:
        return [
            # Stock tickers like $AAPL, $TSLA
            re.compile(r"\$[A-Z]{1,5}\b"),
            # Crypto mentions
            re.compile(r"\b(?:bitcoin|btc|ethereum|eth|crypto|nft)\b", re.I),
            # Financial terms
            re.compile(r"\b(?:inflation|recession|fed|interest rate|gdp)\b", re.I),
            # Company mentions (common)
            re.compile(r"\b(?:apple|tesla|amazon|google|meta|nvidia)\b", re.I),
        ]

    def get_texture_queries(self) -> list[str]:
        return [
            "stock market ticker tape",
            "trading floor footage",
            "money counting",
            "financial graphs charts",
            "wall street b roll",
            "bank building exterior",
            "cash register close up",
        ]
