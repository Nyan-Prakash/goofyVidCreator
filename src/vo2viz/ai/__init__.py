"""AI-powered features."""

from vo2viz.ai.suggestions import AIVideoSuggester, generate_search_queries_with_ai
from vo2viz.ai.smart_segmenter import SmartSegmenter, SmartClipMatcher, SmartBeat
from vo2viz.ai.pipeline import IntelligentVideoPipeline
from vo2viz.ai.meme_database import get_meme_info, suggest_alternative_searches, MEME_DATABASE

__all__ = [
    "AIVideoSuggester",
    "generate_search_queries_with_ai",
    "SmartSegmenter",
    "SmartClipMatcher",
    "SmartBeat",
    "IntelligentVideoPipeline",
    "get_meme_info",
    "suggest_alternative_searches",
    "MEME_DATABASE",
]
