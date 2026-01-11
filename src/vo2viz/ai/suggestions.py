"""OpenAI-powered contextual video suggestions."""

import json
import logging
from typing import Any

from openai import OpenAI

logger = logging.getLogger(__name__)


class AIVideoSuggester:
    """Use OpenAI to generate contextually relevant and funny video suggestions."""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        """Initialize the AI suggester.
        
        Args:
            api_key: OpenAI API key
            model: Model to use (gpt-4o, gpt-4-turbo, etc.)
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def suggest_videos_for_beat(
        self,
        beat_text: str,
        beat_tone: str,
        punchline_score: float,
        context_before: str = "",
        context_after: str = "",
    ) -> dict[str, Any]:
        """Generate video suggestions for a specific beat.
        
        Args:
            beat_text: The text of this beat
            beat_tone: Tone of the beat (neutral, emphasis, etc.)
            punchline_score: Score indicating if this is a punchline
            context_before: Text from previous beat for context
            context_after: Text from next beat for context
            
        Returns:
            Dictionary with video suggestions and search queries
        """
        is_punchline = punchline_score >= 0.5
        
        prompt = self._build_prompt(
            beat_text,
            beat_tone,
            is_punchline,
            context_before,
            context_after,
        )
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert video editor who suggests funny, relevant B-roll footage for voiceover narration. Your suggestions should be creative, contextually appropriate, and enhance the comedic or informative value of the content.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.8,
            )
            
            result = json.loads(response.choices[0].message.content)
            logger.info(f"AI suggested: {result.get('primary_suggestion', {}).get('description', 'N/A')}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to get AI suggestions: {e}")
            return self._fallback_suggestion(beat_text)

    def _build_prompt(
        self,
        beat_text: str,
        beat_tone: str,
        is_punchline: bool,
        context_before: str,
        context_after: str,
    ) -> str:
        """Build the prompt for OpenAI."""
        return f"""Analyze this voiceover segment and suggest relevant, funny YouTube video clips to use as B-roll.

**Current Segment:** "{beat_text}"
**Tone:** {beat_tone}
**Is Punchline:** {is_punchline}
**Context Before:** "{context_before}"
**Context After:** "{context_after}"

Provide video suggestions that:
1. Are visually relevant to what's being said
2. Add humor or emphasize the point being made
3. Would make sense to a viewer watching the content
4. Are likely to be found on YouTube

{"⚠️ This is a PUNCHLINE moment - suggest funny cutaway/reaction clips!" if is_punchline else ""}

Return your response as JSON with this exact structure:
{{
  "primary_suggestion": {{
    "description": "Brief description of what video to show (e.g., 'someone doing a backflip', 'excited reaction', 'cat falling off table')",
    "search_query": "YouTube search query to find this type of video",
    "reasoning": "Why this clip fits the narration",
    "visual_style": "stock footage, vlog, tutorial, meme, reaction, etc."
  }},
  "alternative_suggestions": [
    {{
      "description": "Alternative video idea",
      "search_query": "Alternative search query",
      "reasoning": "Why this also works"
    }}
  ],
  "cutaway_suggestion": {{
    "description": "Funny cutaway/reaction if this is a punchline moment",
    "search_query": "Search query for cutaway",
    "cutaway_style": "reaction, absurd, ironic, etc."
  }}
}}"""

    def _fallback_suggestion(self, beat_text: str) -> dict[str, Any]:
        """Fallback suggestion if AI fails."""
        words = beat_text.lower().split()
        query = " ".join(words[:5]) if len(words) >= 5 else beat_text
        
        return {
            "primary_suggestion": {
                "description": f"Generic footage related to: {beat_text[:50]}",
                "search_query": f"{query} b-roll footage",
                "reasoning": "Fallback suggestion (AI unavailable)",
                "visual_style": "stock footage",
            },
            "alternative_suggestions": [],
            "cutaway_suggestion": None,
        }

    def enhance_storyboard(
        self,
        beats: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Enhance all beats in a storyboard with AI suggestions.
        
        Args:
            beats: List of beat dictionaries
            
        Returns:
            Enhanced beats with AI suggestions
        """
        enhanced_beats = []
        
        for i, beat in enumerate(beats):
            # Get context
            context_before = beats[i - 1]["text"] if i > 0 else ""
            context_after = beats[i + 1]["text"] if i < len(beats) - 1 else ""
            
            # Get AI suggestions
            suggestions = self.suggest_videos_for_beat(
                beat_text=beat["text"],
                beat_tone=beat.get("tone", "neutral"),
                punchline_score=beat.get("punchline_score", 0.0),
                context_before=context_before,
                context_after=context_after,
            )
            
            # Add suggestions to beat
            beat["ai_suggestions"] = suggestions
            enhanced_beats.append(beat)
            
            logger.info(
                f"Beat {beat['beat_id']}: '{beat['text'][:50]}...' -> "
                f"Suggested: {suggestions['primary_suggestion']['description']}"
            )
        
        return enhanced_beats


def generate_search_queries_with_ai(
    beats: list[dict[str, Any]],
    openai_api_key: str,
    model: str = "gpt-4o",
) -> list[dict[str, Any]]:
    """Generate AI-powered search queries for beats.
    
    Args:
        beats: List of beat dictionaries
        openai_api_key: OpenAI API key
        model: Model to use
        
    Returns:
        Beats with enhanced queries from AI suggestions
    """
    suggester = AIVideoSuggester(openai_api_key, model)
    enhanced_beats = suggester.enhance_storyboard(beats)
    
    # Convert AI suggestions to query format
    for beat in enhanced_beats:
        ai_sugg = beat.get("ai_suggestions", {})
        primary = ai_sugg.get("primary_suggestion", {})
        alternatives = ai_sugg.get("alternative_suggestions", [])
        cutaway = ai_sugg.get("cutaway_suggestion")
        
        # Replace topic queries with AI-generated ones
        queries = []
        if primary.get("search_query"):
            queries.append(primary["search_query"])
        queries.extend([alt.get("search_query", "") for alt in alternatives if alt.get("search_query")])
        beat["topic_queries"] = queries
        
        # Add cutaway query if suggested
        beat["cutaway_queries"] = []  # Initialize empty list
        if cutaway and cutaway.get("search_query"):
            from vo2viz.models.beat import CutawayQuery, CutawayStyle
            
            # Map AI style string to enum
            style_map = {
                "reaction": CutawayStyle.REACTION,
                "absurd": CutawayStyle.ABSURD_STOCK,
                "ironic": CutawayStyle.IRONIC_CONTRAST,
                "literal": CutawayStyle.LITERAL_GAG,
            }
            style_str = cutaway.get("cutaway_style", "reaction").lower()
            style = style_map.get(style_str, CutawayStyle.REACTION)
            
            beat["cutaway_queries"] = [
                CutawayQuery(
                    query=cutaway["search_query"],
                    style=style,
                )
            ]
    
    return enhanced_beats
