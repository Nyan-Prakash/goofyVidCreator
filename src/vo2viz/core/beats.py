"""Beat segmentation - convert transcript into timed visual beats."""

import logging
import re

from vo2viz.models.beat import Beat
from vo2viz.models.config import BeatConfig
from vo2viz.models.transcript import Transcript, Word
from typing import Optional

logger = logging.getLogger(__name__)

# Sentence boundary patterns
SENTENCE_END_PATTERN = re.compile(r"[.!?]+\s*$")
CLAUSE_BREAK_PATTERN = re.compile(r"[,;:]\s*$")


def _is_sentence_end(text: str) -> bool:
    """Check if text ends with sentence-ending punctuation."""
    return bool(SENTENCE_END_PATTERN.search(text.strip()))


def _is_clause_break(text: str) -> bool:
    """Check if text ends with clause-breaking punctuation."""
    return bool(CLAUSE_BREAK_PATTERN.search(text.strip()))


def _find_split_point(words: list[Word], target_time: float) -> int:
    """Find the best word index to split at near the target time.

    Prefers splitting at punctuation boundaries.
    """
    if not words:
        return 0

    # Find word closest to target time
    best_idx = 0
    best_distance = float("inf")

    for i, word in enumerate(words):
        distance = abs(word.end - target_time)
        word_text = word.text.strip()

        # Prefer sentence boundaries
        if _is_sentence_end(word_text) and distance < best_distance * 1.5:
            best_idx = i + 1
            best_distance = distance
        # Accept clause boundaries if closer
        elif _is_clause_break(word_text) and distance < best_distance:
            best_idx = i + 1
            best_distance = distance
        # Fall back to closest word
        elif distance < best_distance:
            best_idx = i + 1
            best_distance = distance

    return min(best_idx, len(words))


def _words_to_text(words: list[Word]) -> str:
    """Convert list of words to text string."""
    return " ".join(w.text.strip() for w in words)


def _create_beat(beat_id: str, words: list[Word]) -> Beat:
    """Create a Beat from a list of words."""
    if not words:
        raise ValueError("Cannot create beat from empty word list")

    return Beat(
        beat_id=beat_id,
        start=words[0].start,
        end=words[-1].end,
        text=_words_to_text(words),
        words=words,
    )


def segment_into_beats(
    transcript: Transcript,
    config: Optional[BeatConfig] = None,
    audio_path: Optional[str] = None,
) -> list[Beat]:
    """Segment a transcript into beats with target durations.

    The algorithm:
    1. Collects words until reaching target duration
    2. Tries to split at sentence boundaries when possible
    3. Forces splits if max duration would be exceeded
    4. Merges short trailing segments
    5. (NEW) Optionally snaps beat boundaries to natural pauses in audio

    Args:
        transcript: The transcribed audio with word timestamps
        config: Beat configuration (uses defaults if None)
        audio_path: Optional path to audio file for audio-aware segmentation

    Returns:
        List of beats covering the entire transcript
    """
    if config is None:
        config = BeatConfig()

    all_words = transcript.all_words
    if not all_words:
        logger.warning("Transcript has no words, returning empty beat list")
        return []

    beats: list[Beat] = []
    current_words: list[Word] = []
    beat_counter = 0

    def finalize_beat() -> None:
        """Finalize current words as a beat."""
        nonlocal beat_counter, current_words
        if current_words:
            beat_id = f"b{beat_counter:04d}"
            beats.append(_create_beat(beat_id, current_words))
            beat_counter += 1
            current_words = []

    for word in all_words:
        current_words.append(word)

        # Calculate current duration
        if len(current_words) > 1:
            duration = current_words[-1].end - current_words[0].start
        else:
            duration = word.end - word.start

        # Check if we should finalize this beat
        word_text = word.text.strip()
        is_sentence_end = _is_sentence_end(word_text)
        is_clause_break = _is_clause_break(word_text)

        # Force split if exceeding max duration
        if duration >= config.max_duration:
            # Try to find a better split point within the words
            if len(current_words) > 2:
                target_time = current_words[0].start + config.target_duration
                split_idx = _find_split_point(current_words[:-1], target_time)
                if split_idx > 0 and split_idx < len(current_words):
                    # Split and keep remainder
                    beat_words = current_words[:split_idx]
                    remaining = current_words[split_idx:]
                    current_words = beat_words
                    finalize_beat()
                    current_words = remaining
                    continue

            finalize_beat()

        # Natural sentence boundary and we've reached minimum
        elif is_sentence_end and duration >= config.min_duration:
            finalize_beat()

        # Clause break and we're near target duration
        elif is_clause_break and duration >= config.target_duration * 0.8:
            finalize_beat()

    # Finalize any remaining words
    if current_words:
        # If the last segment is too short, merge with previous
        duration = current_words[-1].end - current_words[0].start
        if duration < config.min_duration and beats:
            # Merge with previous beat
            prev_beat = beats.pop()
            merged_words = prev_beat.words + current_words
            beat_id = prev_beat.beat_id
            beats.append(_create_beat(beat_id, merged_words))
        else:
            finalize_beat()

    # Post-process: merge any beats that are still too short
    beats = _merge_short_beats(beats, config.min_duration)

    # NEW: Audio-aware boundary adjustment
    if audio_path:
        beats = _snap_beats_to_audio_pauses(beats, audio_path)

    logger.info(
        f"Created {len(beats)} beats from {len(all_words)} words "
        f"(avg duration: {transcript.duration / max(len(beats), 1):.1f}s, "
        f"audio_aware: {audio_path is not None})"
    )

    return beats


def _merge_short_beats(beats: list[Beat], min_duration: float) -> list[Beat]:
    """Merge beats that are shorter than minimum duration."""
    if not beats:
        return beats

    result: list[Beat] = []
    pending_words: list[Word] = []
    beat_counter = 0

    for beat in beats:
        pending_words.extend(beat.words)
        pending_duration = pending_words[-1].end - pending_words[0].start

        # If we've accumulated enough duration, create a beat
        if pending_duration >= min_duration:
            beat_id = f"b{beat_counter:04d}"
            result.append(_create_beat(beat_id, pending_words))
            beat_counter += 1
            pending_words = []

    # Handle any remaining words
    if pending_words:
        if result:
            # Merge with last beat
            last_beat = result.pop()
            merged_words = last_beat.words + pending_words
            result.append(_create_beat(last_beat.beat_id, merged_words))
        else:
            # Single beat for everything
            result.append(_create_beat("b0000", pending_words))

    return result


def _snap_beats_to_audio_pauses(beats: list[Beat], audio_path: str) -> list[Beat]:
    """Snap beat boundaries to natural audio pauses for better timing.

    Args:
        beats: List of beats to adjust
        audio_path: Path to audio file

    Returns:
        Adjusted beats with boundaries snapped to silence
    """
    if not beats:
        return beats

    try:
        from vo2viz.core.audio_analysis import AudioTimingAnalyzer

        logger.info("Snapping beat boundaries to audio pauses...")
        analyzer = AudioTimingAnalyzer(audio_path)

        adjusted_count = 0

        for beat in beats:
            # Find natural pause near beat start
            natural_start = analyzer.find_natural_beat_boundary(
                beat.start, window=0.5
            )

            if natural_start is not None and abs(natural_start - beat.start) < 0.5:
                # Only adjust if the change is reasonable
                adjustment = natural_start - beat.start

                # Adjust beat start time
                beat.start = natural_start

                # Also adjust first word's start to match
                if beat.words:
                    beat.words[0].start = natural_start

                logger.debug(
                    f"Snapped beat {beat.beat_id} start: "
                    f"{natural_start:.2f}s (adjustment: {adjustment:+.2f}s)"
                )

                adjusted_count += 1

        logger.info(f"Adjusted {adjusted_count}/{len(beats)} beat boundaries to natural pauses")

    except Exception as e:
        logger.warning(f"Could not snap beats to audio pauses: {e}")

    return beats
