"""
Meme database - disabled to use AI-generated timestamps only.
All clip selection and timestamp decisions are now handled by the AI in smart_segmenter.py.
"""

from typing import Optional

MEME_DATABASE = {}
CLIP_CATEGORIES = {}


def get_meme_info(meme_name: str) -> Optional[dict]:
    """Get info about a known meme - disabled, always returns None."""
    return None


def suggest_alternative_searches(clip_description: str) -> list[str]:
    """Suggest alternative search queries - disabled, always returns empty list."""
    return []
