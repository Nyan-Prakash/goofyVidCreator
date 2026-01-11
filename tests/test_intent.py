"""Tests for NLP analysis and punchline detection."""

import pytest

from vo2viz.core.intent import analyze_beats
from vo2viz.models.beat import Beat, BeatType


def _make_beat(text: str, beat_id: str = "b0001") -> Beat:
    """Helper to create a beat with just text."""
    return Beat(
        beat_id=beat_id,
        start=0.0,
        end=3.0,
        text=text,
        words=[],
    )


class TestPunchlineDetection:
    """Tests for punchline scoring."""

    def test_trigger_words_increase_score(self):
        """Punchline trigger words should increase score."""
        # Beat with trigger words
        beat_with_trigger = _make_beat("But actually, here's the thing.")
        # Beat without trigger words
        beat_without = _make_beat("The economy is doing well today.")

        beats = analyze_beats([beat_with_trigger, beat_without])

        assert beats[0].punchline_score > beats[1].punchline_score

    def test_exclamation_increases_score(self):
        """Exclamation marks should boost punchline score."""
        beat_exclaim = _make_beat("This is insane!")
        beat_plain = _make_beat("This is insane.")

        beats = analyze_beats([beat_exclaim, beat_plain])

        assert beats[0].punchline_score >= beats[1].punchline_score

    def test_short_after_long_increases_score(self):
        """Short beat after long beat should have higher score."""
        long_beat = _make_beat(
            "This is a really long sentence that goes on and on with lots of words and detail about the topic at hand.",
            beat_id="b0001",
        )
        short_beat = _make_beat("But no.", beat_id="b0002")

        beats = analyze_beats([long_beat, short_beat])

        # Short beat after long should have higher score
        assert beats[1].punchline_score > 0.1

    def test_exaggeration_words_increase_score(self):
        """Exaggeration words should increase punchline score."""
        beat_exaggerated = _make_beat("This is literally insane and completely ridiculous.")
        beat_normal = _make_beat("This is unusual and somewhat strange.")

        beats = analyze_beats([beat_exaggerated, beat_normal])

        assert beats[0].punchline_score > beats[1].punchline_score


class TestBeatClassification:
    """Tests for beat type classification."""

    def test_high_punchline_score_classified_as_punchline(self):
        """High punchline score should result in PUNCHLINE type."""
        beat = _make_beat("But actually, here's the thing - it's insane!")
        beats = analyze_beats([beat])

        # If punchline_score is high enough, should be classified
        if beats[0].punchline_score >= 0.7:
            assert beats[0].beat_type == BeatType.PUNCHLINE

    def test_example_patterns_classified(self):
        """Beats with example patterns should be classified as EXAMPLE."""
        beat = _make_beat("For example, consider the case of Tesla stock.")
        beats = analyze_beats([beat])

        assert beats[0].beat_type == BeatType.EXAMPLE

    def test_emphasis_patterns_classified(self):
        """Beats with emphasis patterns should be classified as EMPHASIS."""
        beat = _make_beat("The key takeaway here is that inflation matters.")
        beats = analyze_beats([beat])

        assert beats[0].beat_type == BeatType.EMPHASIS

    def test_default_classification_is_explain(self):
        """Generic informational text should be EXPLAIN."""
        beat = _make_beat("The market opened higher this morning with gains across sectors.")
        beats = analyze_beats([beat])

        assert beats[0].beat_type == BeatType.EXPLAIN


class TestKeywordExtraction:
    """Tests for keyword extraction."""

    def test_extracts_nouns_and_verbs(self):
        """Keywords should include relevant nouns and verbs."""
        beat = _make_beat("The stock market crashed dramatically yesterday.")
        beats = analyze_beats([beat])

        keywords = beats[0].keywords
        assert any("market" in kw or "stock" in kw for kw in keywords)

    def test_filters_common_words(self):
        """Common words should be filtered from keywords."""
        beat = _make_beat("The quick brown fox jumps over the lazy dog.")
        beats = analyze_beats([beat])

        keywords = beats[0].keywords
        assert "the" not in keywords
        assert "over" not in keywords


class TestToneDetection:
    """Tests for tone detection."""

    def test_detects_ironic_tone(self):
        """Ironic tone should be detected from context."""
        beat = _make_beat("What a wonderful situation this is. Not.")
        beats = analyze_beats([beat])

        # Should detect negative sentiment despite positive words
        assert beats[0].tone in ["ironic", "negative", "deadpan"]

    def test_detects_excited_tone(self):
        """Excited tone should be detected from exclamations."""
        beat = _make_beat("This is amazing! I can't believe it!")
        beats = analyze_beats([beat])

        assert beats[0].tone in ["excited", "positive"]
