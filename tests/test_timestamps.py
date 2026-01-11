"""Tests for timestamp/chapter extraction."""

import pytest

from vo2viz.core.timestamps import (
    extract_timestamps,
    match_hints_to_keywords,
    suggest_timestamp_range,
)
from vo2viz.models.candidate import TimestampHint, VideoCandidate


class TestExtractTimestamps:
    """Tests for timestamp extraction from descriptions."""

    def test_standard_format(self):
        """Standard 'MM:SS Label' format should be parsed."""
        description = """
        0:00 Introduction
        1:30 Main Topic
        5:00 Conclusion
        """
        hints = extract_timestamps(description)

        assert len(hints) == 3
        assert hints[0].start_sec == 0
        assert hints[0].label == "Introduction"
        assert hints[1].start_sec == 90
        assert hints[1].label == "Main Topic"
        assert hints[2].start_sec == 300

    def test_with_dash_separator(self):
        """'MM:SS - Label' format should be parsed."""
        description = """
        0:00 - Introduction
        2:30 - The Problem
        """
        hints = extract_timestamps(description)

        assert len(hints) == 2
        assert hints[0].label == "Introduction"
        assert hints[1].start_sec == 150

    def test_long_format_hours(self):
        """'HH:MM:SS' format should be parsed."""
        description = """
        0:00:00 Start
        1:30:00 Hour and a half mark
        """
        hints = extract_timestamps(description)

        assert len(hints) == 2
        assert hints[0].start_sec == 0
        assert hints[1].start_sec == 5400  # 1.5 hours

    def test_bracketed_format(self):
        """'[MM:SS] Label' format should be parsed."""
        description = """
        [0:00] Welcome
        [3:15] First topic
        """
        hints = extract_timestamps(description)

        assert len(hints) == 2
        assert hints[0].label == "Welcome"
        assert hints[1].start_sec == 195

    def test_reversed_format(self):
        """'Label - MM:SS' format should be parsed."""
        description = """
        Introduction - 0:00
        Main Content - 2:00
        """
        hints = extract_timestamps(description)

        assert len(hints) == 2
        assert hints[0].label == "Introduction"
        assert hints[1].label == "Main Content"

    def test_empty_description(self):
        """Empty description should return empty list."""
        hints = extract_timestamps("")
        assert hints == []

    def test_no_timestamps(self):
        """Description without timestamps should return empty list."""
        description = "This is just a normal description without any timestamps."
        hints = extract_timestamps(description)
        assert hints == []

    def test_calculates_end_times(self):
        """End times should be calculated from next timestamp."""
        description = """
        0:00 Part 1
        2:00 Part 2
        4:00 Part 3
        """
        hints = extract_timestamps(description)

        assert hints[0].end_sec == 120  # Ends at start of Part 2
        assert hints[1].end_sec == 240  # Ends at start of Part 3
        assert hints[2].end_sec is None  # Last one has no end

    def test_mixed_formats(self):
        """Should handle mixed timestamp formats."""
        description = """
        0:00 Introduction
        [1:30] Topic One
        Topic Two - 3:00
        """
        hints = extract_timestamps(description)

        assert len(hints) == 3
        assert hints[0].start_sec == 0
        assert hints[1].start_sec == 90
        assert hints[2].start_sec == 180


class TestMatchHintsToKeywords:
    """Tests for keyword matching of timestamps."""

    def test_matches_single_keyword(self):
        """Should match hints containing a keyword."""
        hints = [
            TimestampHint(start_sec=0, label="Introduction to Python"),
            TimestampHint(start_sec=60, label="JavaScript Basics"),
            TimestampHint(start_sec=120, label="Python Advanced"),
        ]

        matched = match_hints_to_keywords(hints, ["python"])

        assert len(matched) == 2
        assert all("Python" in h.label for h in matched)

    def test_requires_minimum_overlap(self):
        """Should respect minimum overlap parameter."""
        hints = [
            TimestampHint(start_sec=0, label="Stock Market Analysis"),
            TimestampHint(start_sec=60, label="Bond Trading"),
        ]

        # With min_overlap=2, only first should match
        matched = match_hints_to_keywords(hints, ["stock", "market", "analysis"], min_overlap=2)

        assert len(matched) == 1
        assert matched[0].label == "Stock Market Analysis"

    def test_empty_keywords_returns_empty(self):
        """Empty keywords should return empty list."""
        hints = [TimestampHint(start_sec=0, label="Test")]
        matched = match_hints_to_keywords(hints, [])
        assert matched == []

    def test_case_insensitive_matching(self):
        """Matching should be case-insensitive."""
        hints = [TimestampHint(start_sec=0, label="INFLATION Explained")]
        matched = match_hints_to_keywords(hints, ["inflation"])
        assert len(matched) == 1


class TestSuggestTimestampRange:
    """Tests for suggesting timestamp ranges."""

    def test_returns_best_matching_range(self):
        """Should return range for best keyword match."""
        from datetime import datetime, timezone

        candidate = VideoCandidate(
            video_id="test",
            title="Test Video",
            channel_id="ch1",
            channel_name="Test Channel",
            duration_seconds=600,
            timestamp_hints=[
                TimestampHint(start_sec=0, end_sec=60, label="Introduction"),
                TimestampHint(start_sec=60, end_sec=180, label="Market Analysis"),
                TimestampHint(start_sec=180, end_sec=300, label="Conclusion"),
            ],
        )

        result = suggest_timestamp_range(candidate, ["market", "analysis"])

        assert result is not None
        assert result[0] == 60  # Start of "Market Analysis"
        assert result[1] == 180

    def test_returns_none_without_hints(self):
        """Should return None if no hints available."""
        candidate = VideoCandidate(
            video_id="test",
            title="Test Video",
            channel_id="ch1",
            channel_name="Test Channel",
        )

        result = suggest_timestamp_range(candidate, ["test"])
        assert result is None

    def test_uses_default_duration(self):
        """Should use default duration if end time unknown."""
        candidate = VideoCandidate(
            video_id="test",
            title="Test Video",
            channel_id="ch1",
            channel_name="Test Channel",
            duration_seconds=600,
            timestamp_hints=[
                TimestampHint(start_sec=100, label="Relevant Topic"),  # No end_sec
            ],
        )

        result = suggest_timestamp_range(candidate, ["relevant"], default_duration=30)

        assert result is not None
        assert result[0] == 100
        assert result[1] == 130  # start + default_duration
