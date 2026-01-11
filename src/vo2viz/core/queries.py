"""Query generation for YouTube video search."""

import logging
from typing import TYPE_CHECKING

from vo2viz.models.beat import Beat, BeatType, CutawayQuery, CutawayStyle
from vo2viz.models.config import CutawayLevel

if TYPE_CHECKING:
    from vo2viz.niche_packs.base import NichePack

logger = logging.getLogger(__name__)


# Default texture queries for generic b-roll
TEXTURE_QUERIES = [
    "stock footage background",
    "abstract motion graphics",
    "city timelapse",
    "nature b roll",
    "office work footage",
]

# Cutaway query templates by style
CUTAWAY_TEMPLATES: dict[CutawayStyle, list[str]] = {
    CutawayStyle.REACTION: [
        "reaction meme confused",
        "facepalm reaction",
        "shocked reaction face",
        "surprised pikachu meme",
        "dramatic look meme",
        "why meme",
    ],
    CutawayStyle.ABSURD_STOCK: [
        "stock footage chaos panic funny",
        "dramatic zoom stock footage",
        "man screaming pillow stock footage",
        "confused math meme",
        "explosion walking away",
        "dramatic hamster",
    ],
    CutawayStyle.IRONIC_CONTRAST: [
        "luxury yacht lifestyle",
        "dumpster fire stock footage",
        "money falling celebration",
        "sad violin meme",
        "stonks meme",
        "this is fine dog",
    ],
    CutawayStyle.LITERAL_GAG: [
        "empty wallet close up",
        "credit card declined",
        "calculator typing",
        "receipt long",
        "piggy bank empty",
        "tears money",
    ],
}


def _select_cutaway_style(beat: Beat) -> CutawayStyle:
    """Select the most appropriate cutaway style for a beat."""
    text_lower = beat.text.lower()

    # Check for money/financial context -> LITERAL_GAG
    money_words = {"money", "price", "cost", "expensive", "cheap", "dollar", "payment", "bill"}
    if any(w in text_lower for w in money_words):
        return CutawayStyle.LITERAL_GAG

    # Check for contrast/irony context -> IRONIC_CONTRAST
    contrast_words = {"but", "however", "actually", "instead", "reality", "truth"}
    positive_words = {"great", "amazing", "wonderful", "perfect", "success"}
    if any(c in text_lower for c in contrast_words) and any(p in text_lower for p in positive_words):
        return CutawayStyle.IRONIC_CONTRAST

    # Check for absurd/exaggerated context -> ABSURD_STOCK
    absurd_words = {"crazy", "insane", "wild", "ridiculous", "literally", "explode", "chaos"}
    if any(w in text_lower for w in absurd_words):
        return CutawayStyle.ABSURD_STOCK

    # Default to reaction
    return CutawayStyle.REACTION


def _generate_topic_queries(beat: Beat, niche_pack: "NichePack | None") -> list[str]:
    """Generate topic/b-roll queries for a beat."""
    queries = []

    # Base query from keywords
    if beat.keywords:
        base_query = " ".join(beat.keywords[:4])

        # Add b-roll suffix
        queries.append(f"{base_query} b roll footage")

        # Add without suffix for broader results
        queries.append(base_query)

    # Add niche-specific modifiers
    if niche_pack:
        modifiers = niche_pack.get_topic_modifiers()
        if beat.keywords and modifiers:
            modified_query = f"{beat.keywords[0]} {modifiers[0]}"
            queries.append(modified_query)

    # Fallback to texture query if no keywords
    if not queries:
        # Pick a texture query based on beat position
        texture_idx = hash(beat.beat_id) % len(TEXTURE_QUERIES)
        queries.append(TEXTURE_QUERIES[texture_idx])

    return queries[:3]  # Limit to 3 queries


def _generate_cutaway_queries(
    beat: Beat,
    cutaway_level: CutawayLevel,
    niche_pack: "NichePack | None",
) -> list[CutawayQuery]:
    """Generate cutaway queries for a beat."""
    if beat.punchline_score < 0.3 and cutaway_level != CutawayLevel.HIGH:
        return []

    # Determine threshold based on cutaway level
    thresholds = {
        CutawayLevel.LOW: 0.7,
        CutawayLevel.MEDIUM: 0.5,
        CutawayLevel.HIGH: 0.3,
    }
    threshold = thresholds[cutaway_level]

    if beat.punchline_score < threshold:
        return []

    queries = []

    # Select primary style
    primary_style = _select_cutaway_style(beat)

    # Get templates for primary style
    templates = CUTAWAY_TEMPLATES[primary_style]

    # Add 1-2 queries from primary style
    for template in templates[:2]:
        queries.append(CutawayQuery(query=template, style=primary_style))

    # For high cutaway level, add from secondary style
    if cutaway_level == CutawayLevel.HIGH:
        secondary_style = CutawayStyle.REACTION if primary_style != CutawayStyle.REACTION else CutawayStyle.ABSURD_STOCK
        secondary_templates = CUTAWAY_TEMPLATES[secondary_style]
        queries.append(CutawayQuery(query=secondary_templates[0], style=secondary_style))

    # Add niche-specific cutaway terms
    if niche_pack:
        absurd_terms = niche_pack.get_absurd_terms()
        if absurd_terms:
            niche_query = f"{absurd_terms[0]} meme"
            queries.append(CutawayQuery(query=niche_query, style=CutawayStyle.ABSURD_STOCK))

    return queries[:4]  # Limit to 4 cutaway queries


def generate_queries_for_beat(
    beat: Beat,
    cutaway_level: CutawayLevel = CutawayLevel.MEDIUM,
    niche_pack: "NichePack | None" = None,
) -> Beat:
    """Generate all queries for a single beat.

    Modifies beat in place and returns it.
    """
    # Generate topic queries
    beat.topic_queries = _generate_topic_queries(beat, niche_pack)

    # Generate cutaway queries if appropriate
    beat.cutaway_queries = _generate_cutaway_queries(beat, cutaway_level, niche_pack)

    return beat


def generate_all_queries(
    beats: list[Beat],
    cutaway_level: CutawayLevel = CutawayLevel.MEDIUM,
    niche_pack: "NichePack | None" = None,
    min_cutaway_spacing: float = 8.0,
) -> list[Beat]:
    """Generate queries for all beats with cutaway spacing.

    Enforces minimum spacing between cutaway beats.

    Args:
        beats: List of analyzed beats
        cutaway_level: Frequency of cutaway suggestions
        niche_pack: Optional niche-specific configuration
        min_cutaway_spacing: Minimum seconds between cutaway beats

    Returns:
        Beats with populated query fields
    """
    logger.info(f"Generating queries for {len(beats)} beats (cutaway_level={cutaway_level.value})")

    last_cutaway_time = -float("inf")
    cutaway_count = 0

    for beat in beats:
        # Generate topic queries (always)
        beat.topic_queries = _generate_topic_queries(beat, niche_pack)

        # Check cutaway spacing
        time_since_cutaway = beat.start - last_cutaway_time

        if time_since_cutaway >= min_cutaway_spacing:
            # Generate cutaway queries
            beat.cutaway_queries = _generate_cutaway_queries(beat, cutaway_level, niche_pack)

            if beat.cutaway_queries:
                last_cutaway_time = beat.start
                cutaway_count += 1
        else:
            beat.cutaway_queries = []

    logger.info(
        f"Query generation complete: {cutaway_count} beats with cutaway queries "
        f"(avg spacing: {beats[-1].end / max(cutaway_count, 1):.1f}s)"
    )

    return beats
