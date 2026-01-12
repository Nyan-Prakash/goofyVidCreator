"""NLP analysis for beat intent detection and punchline scoring."""

import logging
import re

from vo2viz.models.beat import Beat, BeatType
from typing import Optional

logger = logging.getLogger(__name__)

# Flag to track if NLTK data has been downloaded
_nltk_data_downloaded = False


def _ensure_nltk_data() -> None:
    """Ensure required NLTK data is downloaded."""
    global _nltk_data_downloaded
    if _nltk_data_downloaded:
        return

    try:
        import nltk

        # Check if punkt_tab is available, download if not
        try:
            nltk.data.find("tokenizers/punkt_tab")
        except LookupError:
            logger.info("Downloading required NLTK data...")
            nltk.download("punkt_tab", quiet=True)
            nltk.download("averaged_perceptron_tagger_eng", quiet=True)

        _nltk_data_downloaded = True
    except Exception as e:
        logger.warning(f"Could not download NLTK data: {e}")

# Punchline trigger words and patterns
PUNCHLINE_TRIGGERS = {
    # Contrast/reversal words
    "but",
    "except",
    "however",
    "actually",
    "though",
    "although",
    "yet",
    "unfortunately",
    "surprisingly",
    # Setup indicators
    "the thing is",
    "here's the catch",
    "here's the thing",
    "plot twist",
    "spoiler",
    # Exaggeration markers
    "literally",
    "insane",
    "unreal",
    "crazy",
    "ridiculous",
    "absolutely",
    "completely",
    "totally",
    # Dismissive/ironic
    "so yeah",
    "anyway",
    "whatever",
    "great",
    "cool",
    "nice",
    "fun",
    "amazing",
}

# Example indicator patterns
EXAMPLE_PATTERNS = [
    r"\bfor example\b",
    r"\bfor instance\b",
    r"\blike\s+when\b",
    r"\bsuch as\b",
    r"\btake\s+\w+\s+for\b",
    r"\bconsider\b",
    r"\bimagine\b",
]

# Emphasis indicator patterns
EMPHASIS_PATTERNS = [
    r"\bimportant(?:ly)?\b",
    r"\bcrucial(?:ly)?\b",
    r"\bkey\s+(?:point|thing|takeaway)\b",
    r"\bremember\b",
    r"\bnote\s+that\b",
    r"\bpay\s+attention\b",
    r"\bthis\s+is\s+(?:the|a)\b",
]


def _get_sentiment(text: str) -> float:
    """Get sentiment score for text using TextBlob.

    Returns:
        Sentiment polarity from -1 (negative) to 1 (positive)
    """
    try:
        _ensure_nltk_data()
        from textblob import TextBlob

        blob = TextBlob(text)
        return blob.sentiment.polarity
    except (ImportError, LookupError) as e:
        logger.warning(f"TextBlob not available: {e}, returning neutral sentiment")
        return 0.0


def _extract_keywords(text: str) -> list[str]:
    """Extract keywords (nouns and verbs) from text.

    Uses simple POS tagging approach.
    """
    try:
        _ensure_nltk_data()
        from textblob import TextBlob

        blob = TextBlob(text)
        keywords = []

        for word, tag in blob.tags:
            # Include nouns (NN*) and verbs (VB*), excluding common ones
            if tag.startswith(("NN", "VB")) and len(word) > 2:
                word_lower = word.lower()
                # Skip common words
                if word_lower not in {"is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did", "the", "this", "that"}:
                    keywords.append(word_lower)

        # Deduplicate while preserving order
        seen = set()
        unique_keywords = []
        for kw in keywords:
            if kw not in seen:
                seen.add(kw)
                unique_keywords.append(kw)

        return unique_keywords[:10]  # Limit to top 10
    except ImportError:
        # Fallback: simple word extraction
        words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
        stopwords = {"the", "and", "but", "for", "with", "this", "that", "from", "have", "has", "was", "were", "are", "been", "being", "will", "would", "could", "should"}
        keywords = [w for w in words if w not in stopwords]
        return list(dict.fromkeys(keywords))[:10]


def _calculate_punchline_score(
    beat: Beat,
    prev_beat: Optional[Beat],
) -> float:
    """Calculate punchline likelihood score (0.0 to 1.0).

    Score components:
    - Trigger words (0.25 weight)
    - Sentiment flip (0.25 weight)
    - Length contrast (0.20 weight)
    - Syntactic markers (0.15 weight)
    - Position signal (0.15 weight)
    """
    score = 0.0
    text_lower = beat.text.lower()

    # 1. Trigger words (0.25)
    trigger_count = sum(1 for trigger in PUNCHLINE_TRIGGERS if trigger in text_lower)
    trigger_score = min(trigger_count * 0.15, 0.25)
    score += trigger_score

    # 2. Sentiment flip (0.25)
    if prev_beat is not None:
        current_sentiment = _get_sentiment(beat.text)
        prev_sentiment = _get_sentiment(prev_beat.text)
        sentiment_delta = abs(current_sentiment - prev_sentiment)

        # Strong flip = high score
        if sentiment_delta > 0.5:
            score += 0.25
        elif sentiment_delta > 0.3:
            score += 0.15
        elif sentiment_delta > 0.1:
            score += 0.05

    # 3. Length contrast (0.20)
    if prev_beat is not None:
        current_len = len(beat.text)
        prev_len = len(prev_beat.text)

        if prev_len > 0:
            ratio = current_len / prev_len
            # Short beat after long beat
            if ratio < 0.3:
                score += 0.20
            elif ratio < 0.5:
                score += 0.10

    # 4. Syntactic markers (0.15)
    syntactic_score = 0.0

    # Exclamation marks
    if "!" in beat.text:
        syntactic_score += 0.05

    # All caps words (2+ letters)
    caps_words = re.findall(r"\b[A-Z]{2,}\b", beat.text)
    if caps_words:
        syntactic_score += min(len(caps_words) * 0.03, 0.05)

    # Question followed by short statement pattern
    if prev_beat and "?" in prev_beat.text and len(beat.text) < 50:
        syntactic_score += 0.05

    score += min(syntactic_score, 0.15)

    # 5. Position signal (0.15) - end of beat patterns
    position_score = 0.0

    # Ends with ellipsis or dash (trailing off)
    if beat.text.rstrip().endswith(("...", "—", "-")):
        position_score += 0.05

    # Contains parenthetical aside
    if "(" in beat.text and ")" in beat.text:
        position_score += 0.05

    score += min(position_score, 0.15)

    return min(score, 1.0)


def _classify_beat_type(beat: Beat) -> BeatType:
    """Classify the beat type based on content analysis."""
    text_lower = beat.text.lower()

    # Check for punchline first
    if beat.punchline_score >= 0.7:
        return BeatType.PUNCHLINE

    # Check for example patterns
    for pattern in EXAMPLE_PATTERNS:
        if re.search(pattern, text_lower):
            return BeatType.EXAMPLE

    # Check for emphasis patterns
    for pattern in EMPHASIS_PATTERNS:
        if re.search(pattern, text_lower):
            return BeatType.EMPHASIS

    # Check for transition indicators
    transition_words = {"now", "next", "moving on", "so", "anyway", "speaking of", "on that note"}
    if any(text_lower.startswith(tw) or f" {tw} " in text_lower for tw in transition_words):
        # Short beats with transition words are likely transitions
        if beat.duration < 3.0 or len(beat.text) < 50:
            return BeatType.TRANSITION

    # Default to explain
    return BeatType.EXPLAIN


def _detect_tone(beat: Beat) -> str:
    """Detect the tone of a beat."""
    sentiment = _get_sentiment(beat.text)
    text_lower = beat.text.lower()

    # Check for ironic indicators
    ironic_words = {"great", "wonderful", "fantastic", "perfect", "lovely", "fun"}
    has_ironic_word = any(w in text_lower for w in ironic_words)
    has_negative_context = any(w in text_lower for w in {"not", "but", "however", "unfortunately"})

    if has_ironic_word and (has_negative_context or sentiment < -0.1):
        return "ironic"

    # Check for excited tone
    if "!" in beat.text and sentiment > 0.2:
        return "excited"

    # Check for stressed/urgent tone
    stressed_words = {"need", "must", "have to", "urgent", "critical", "important"}
    if any(w in text_lower for w in stressed_words):
        return "stressed"

    # Sentiment-based defaults
    if sentiment > 0.3:
        return "positive"
    elif sentiment < -0.3:
        return "negative"
    elif beat.punchline_score > 0.5:
        return "deadpan"

    return "neutral"


def _calculate_punchline_score_enhanced(
    beat: Beat,
    prev_beat: Optional[Beat],
    audio_analysis: dict[str, float | bool] | None = None,
) -> float:
    """Enhanced punchline scoring combining text and audio analysis.

    Args:
        beat: Current beat to score
        prev_beat: Previous beat for context
        audio_analysis: Optional audio timing analysis from AudioTimingAnalyzer

    Returns:
        Combined punchline score from 0-1
    """
    # Get text-based score (original algorithm)
    text_score = _calculate_punchline_score(beat, prev_beat)

    # If no audio analysis, return text score only
    if audio_analysis is None:
        return text_score

    # Get audio timing confidence
    audio_score = audio_analysis.get("timing_confidence", 0.0)
    if not isinstance(audio_score, (int, float)):
        audio_score = 0.0

    # Combined score (weighted: 60% text, 40% audio)
    combined = text_score * 0.60 + audio_score * 0.40

    # Boost if BOTH text and audio agree this is a punchline
    if text_score > 0.6 and audio_score > 0.6:
        combined = min(1.0, combined * 1.15)  # 15% boost for agreement

    logger.debug(
        f"Punchline score for '{beat.text[:50]}...': "
        f"text={text_score:.2f}, audio={audio_score:.2f}, "
        f"combined={combined:.2f}"
    )

    return combined


def analyze_beats(beats: list[Beat], audio_path: Optional[str] = None) -> list[Beat]:
    """Analyze all beats and populate their NLP fields.

    Optionally uses audio analysis for enhanced punchline detection.

    Modifies beats in place and returns them.

    Args:
        beats: List of beats to analyze
        audio_path: Optional path to audio file for timing analysis

    Returns:
        The same beats with populated analysis fields
    """
    logger.info(f"Analyzing {len(beats)} beats (audio_path: {audio_path is not None})")

    # Initialize audio analyzer if path provided
    audio_analyzer = None
    if audio_path:
        try:
            from vo2viz.core.audio_analysis import AudioTimingAnalyzer

            audio_analyzer = AudioTimingAnalyzer(audio_path)
            logger.info("Audio analyzer initialized for enhanced punchline detection")
        except Exception as e:
            logger.warning(f"Could not initialize audio analyzer: {e}")

    prev_beat: Optional[Beat] = None

    for beat in beats:
        # Extract keywords
        beat.keywords = _extract_keywords(beat.text)

        # Calculate sentiment
        beat.sentiment = _get_sentiment(beat.text)

        # Calculate punchline score (enhanced with audio if available)
        if audio_analyzer:
            audio_analysis = audio_analyzer.analyze_punchline_timing(beat, prev_beat)
            beat.punchline_score = _calculate_punchline_score_enhanced(
                beat, prev_beat, audio_analysis
            )
        else:
            beat.punchline_score = _calculate_punchline_score(beat, prev_beat)

        # Classify beat type
        beat.beat_type = _classify_beat_type(beat)

        # Detect tone
        beat.tone = _detect_tone(beat)

        prev_beat = beat

    # Log summary
    punchline_count = sum(1 for b in beats if b.beat_type == BeatType.PUNCHLINE)
    high_punchline_count = sum(1 for b in beats if b.punchline_score >= 0.5)

    logger.info(
        f"Analysis complete: {punchline_count} PUNCHLINE beats, "
        f"{high_punchline_count} beats with punchline_score >= 0.5"
    )

    return beats
