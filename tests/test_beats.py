"""Tests for beat segmentation."""

import pytest

from vo2viz.core.beats import segment_into_beats
from vo2viz.models.config import BeatConfig
from vo2viz.models.transcript import Segment, Transcript, Word


def _make_words(texts: list[str], start: float = 0.0, word_duration: float = 0.3) -> list[Word]:
    """Helper to create words with sequential timing."""
    words = []
    current = start
    for text in texts:
        words.append(Word(text=text, start=current, end=current + word_duration))
        current += word_duration + 0.05  # Small gap between words
    return words


def _make_transcript(text: str, duration: float) -> Transcript:
    """Helper to create a simple transcript."""
    words = _make_words(text.split())
    return Transcript(
        segments=[Segment(text=text, start=0.0, end=duration, words=words)],
        duration=duration,
        language="en",
    )


class TestSegmentIntoBeats:
    """Tests for segment_into_beats function."""

    def test_empty_transcript_returns_empty(self):
        """Empty transcript should return no beats."""
        transcript = Transcript(segments=[], duration=0.0)
        beats = segment_into_beats(transcript)
        assert beats == []

    def test_single_short_segment(self):
        """Short transcript should produce single beat."""
        transcript = _make_transcript("Hello world.", 1.0)
        beats = segment_into_beats(transcript, BeatConfig(min_duration=0.5, max_duration=5.0))

        assert len(beats) == 1
        assert beats[0].beat_id == "b0000"
        assert "Hello" in beats[0].text

    def test_respects_sentence_boundaries(self):
        """Beats should prefer to end at sentence boundaries."""
        # Create transcript with multiple sentences
        text = "This is sentence one. This is sentence two. This is sentence three."
        words = _make_words(text.replace(".", " .").split(), word_duration=0.5)

        transcript = Transcript(
            segments=[Segment(text=text, start=0.0, end=words[-1].end, words=words)],
            duration=words[-1].end,
            language="en",
        )

        config = BeatConfig(min_duration=2.0, max_duration=8.0, target_duration=4.0)
        beats = segment_into_beats(transcript, config)

        # Each beat should end with a period
        for beat in beats:
            assert beat.text.rstrip().endswith(".")

    def test_no_gaps_in_coverage(self):
        """Beats should cover entire transcript without gaps."""
        text = "Word one two three four five six seven eight nine ten eleven twelve."
        words = _make_words(text.replace(".", " .").split(), word_duration=0.4)

        transcript = Transcript(
            segments=[Segment(text=text, start=0.0, end=words[-1].end, words=words)],
            duration=words[-1].end,
            language="en",
        )

        config = BeatConfig(min_duration=1.0, max_duration=3.0, target_duration=2.0)
        beats = segment_into_beats(transcript, config)

        # Check no gaps
        assert beats[0].start == 0.0
        for i in range(1, len(beats)):
            assert beats[i].start == beats[i - 1].end

    def test_respects_max_duration(self):
        """No beat should exceed max duration (with small tolerance)."""
        text = " ".join(["word"] * 50) + "."  # Long text
        words = _make_words(text.replace(".", " .").split(), word_duration=0.3)

        transcript = Transcript(
            segments=[Segment(text=text, start=0.0, end=words[-1].end, words=words)],
            duration=words[-1].end,
            language="en",
        )

        config = BeatConfig(min_duration=1.0, max_duration=3.0, target_duration=2.0)
        beats = segment_into_beats(transcript, config)

        for beat in beats:
            # Allow small tolerance for sentence boundary preference
            assert beat.duration <= config.max_duration * 1.2

    def test_merges_short_trailing_beats(self):
        """Very short trailing segments should be merged."""
        text = "This is a longer sentence with many words. Short."
        words = _make_words(text.replace(".", " .").split(), word_duration=0.4)

        transcript = Transcript(
            segments=[Segment(text=text, start=0.0, end=words[-1].end, words=words)],
            duration=words[-1].end,
            language="en",
        )

        config = BeatConfig(min_duration=2.0, max_duration=10.0, target_duration=4.0)
        beats = segment_into_beats(transcript, config)

        # Should not have a tiny final beat
        for beat in beats:
            assert beat.duration >= config.min_duration * 0.8

    def test_beat_ids_are_sequential(self):
        """Beat IDs should be sequential and formatted correctly."""
        text = "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five."
        words = _make_words(text.replace(".", " .").split(), word_duration=0.5)

        transcript = Transcript(
            segments=[Segment(text=text, start=0.0, end=words[-1].end, words=words)],
            duration=words[-1].end,
            language="en",
        )

        config = BeatConfig(min_duration=1.0, max_duration=5.0, target_duration=2.0)
        beats = segment_into_beats(transcript, config)

        for i, beat in enumerate(beats):
            assert beat.beat_id == f"b{i:04d}"
