"""Word-level timing utilities for precise video synchronization.

This module provides functions to break beats into word-level segments,
detecting silence/pauses to prevent sync drift.
"""

import logging
from typing import Optional

from vo2viz.models.beat import Beat
from vo2viz.models.transcript import Word

logger = logging.getLogger(__name__)


class TimingSegment:
    """Represents a continuous speech segment without significant pauses."""

    def __init__(
        self,
        start: float,
        end: float,
        words: list[Word],
        beat_id: str,
    ):
        """Initialize a timing segment.

        Args:
            start: Start time in seconds (first word's start)
            end: End time in seconds (last word's end)
            words: Words in this segment
            beat_id: ID of the parent beat
        """
        self.start = start
        self.end = end
        self.words = words
        self.beat_id = beat_id

    @property
    def duration(self) -> float:
        """Duration of this segment in seconds."""
        return self.end - self.start

    @property
    def text(self) -> str:
        """Text content of this segment."""
        return " ".join(w.text for w in self.words)


def detect_silence_gaps(
    words: list[Word],
    silence_threshold: float = 0.5,
) -> list[tuple[float, float]]:
    """Detect silence gaps between words.

    Args:
        words: List of words with timing information
        silence_threshold: Minimum gap duration (in seconds) to consider as silence

    Returns:
        List of (start, end) tuples representing silence periods
    """
    if len(words) < 2:
        return []

    gaps = []
    for i in range(len(words) - 1):
        current_word = words[i]
        next_word = words[i + 1]

        gap_duration = next_word.start - current_word.end

        if gap_duration >= silence_threshold:
            gaps.append((current_word.end, next_word.start))
            logger.debug(
                f"Detected {gap_duration:.2f}s silence gap between "
                f"'{current_word.text}' and '{next_word.text}'"
            )

    return gaps


def split_beat_by_silence(
    beat: Beat,
    silence_threshold: float = 0.5,
    min_segment_duration: float = 0.3,
) -> list[TimingSegment]:
    """Split a beat into timing segments based on silence gaps.

    This is the core function that enables word-level timing. It breaks
    a beat into continuous speech segments, separated by pauses.

    Args:
        beat: Beat to split
        silence_threshold: Minimum gap duration to split on (seconds)
        min_segment_duration: Minimum duration for a segment (seconds)

    Returns:
        List of timing segments (at least one, even if no splits)
    """
    if not beat.words:
        # Fallback: create single segment from beat timing
        logger.warning(f"Beat {beat.beat_id} has no words, using beat-level timing")
        return [TimingSegment(
            start=beat.start,
            end=beat.end,
            words=[],
            beat_id=beat.beat_id,
        )]

    # Detect silence gaps
    gaps = detect_silence_gaps(beat.words, silence_threshold)

    if not gaps:
        # No significant pauses - return beat as single segment
        return [TimingSegment(
            start=beat.words[0].start,
            end=beat.words[-1].end,
            words=beat.words,
            beat_id=beat.beat_id,
        )]

    # Split words into segments at gap boundaries
    segments = []
    current_segment_words = []
    gap_iter = iter(gaps)
    next_gap = next(gap_iter, None)

    for word in beat.words:
        # Check if we've hit a gap boundary
        if next_gap and word.start >= next_gap[1]:
            # Finalize current segment
            if current_segment_words:
                segment = TimingSegment(
                    start=current_segment_words[0].start,
                    end=current_segment_words[-1].end,
                    words=current_segment_words,
                    beat_id=beat.beat_id,
                )

                # Only add if it meets minimum duration
                if segment.duration >= min_segment_duration:
                    segments.append(segment)
                else:
                    logger.debug(
                        f"Skipping short segment ({segment.duration:.2f}s): {segment.text}"
                    )

                current_segment_words = []

            # Move to next gap
            next_gap = next(gap_iter, None)

        current_segment_words.append(word)

    # Finalize last segment
    if current_segment_words:
        segment = TimingSegment(
            start=current_segment_words[0].start,
            end=current_segment_words[-1].end,
            words=current_segment_words,
            beat_id=beat.beat_id,
        )

        if segment.duration >= min_segment_duration:
            segments.append(segment)
        elif segments:
            # Merge with previous segment if too short
            prev_segment = segments[-1]
            prev_segment.words.extend(current_segment_words)
            prev_segment.end = current_segment_words[-1].end
        else:
            # Keep it anyway if it's the only segment
            segments.append(segment)

    logger.debug(
        f"Split beat {beat.beat_id} into {len(segments)} segments "
        f"(original duration: {beat.duration:.2f}s)"
    )

    return segments


def split_beats_by_silence(
    beats: list[Beat],
    silence_threshold: float = 0.5,
    min_segment_duration: float = 0.3,
) -> list[TimingSegment]:
    """Split all beats into word-level timing segments.

    This processes an entire list of beats and returns all timing segments,
    which can then be used for precise video clip placement.

    Args:
        beats: List of beats to process
        silence_threshold: Minimum gap duration to split on (seconds)
        min_segment_duration: Minimum duration for a segment (seconds)

    Returns:
        Flat list of all timing segments across all beats
    """
    all_segments = []

    for beat in beats:
        segments = split_beat_by_silence(
            beat,
            silence_threshold=silence_threshold,
            min_segment_duration=min_segment_duration,
        )
        all_segments.extend(segments)

    logger.info(
        f"Split {len(beats)} beats into {len(all_segments)} timing segments "
        f"(avg {len(all_segments) / max(len(beats), 1):.1f} segments per beat)"
    )

    return all_segments


def get_active_speech_duration(beat: Beat, silence_threshold: float = 0.5) -> float:
    """Calculate the actual speech duration, excluding pauses.

    Args:
        beat: Beat to analyze
        silence_threshold: Minimum gap duration to count as pause (seconds)

    Returns:
        Total duration of actual speech (excluding silence)
    """
    segments = split_beat_by_silence(beat, silence_threshold)
    return sum(seg.duration for seg in segments)
