"""Pytest configuration and fixtures."""

import json
from pathlib import Path

import pytest

from vo2viz.models.beat import Beat, BeatType, CutawayQuery, CutawayStyle
from vo2viz.models.candidate import ScoreBreakdown, TimestampHint, VideoCandidate
from vo2viz.models.config import BeatConfig, PipelineConfig, PipelineMode
from vo2viz.models.transcript import Segment, Transcript, Word


@pytest.fixture
def sample_words() -> list[Word]:
    """Sample words with timestamps."""
    return [
        Word(text="Everything", start=0.0, end=0.5, confidence=0.95),
        Word(text="is", start=0.5, end=0.7, confidence=0.98),
        Word(text="expensive", start=0.7, end=1.2, confidence=0.92),
        Word(text="now.", start=1.2, end=1.6, confidence=0.97),
        Word(text="But", start=2.0, end=2.3, confidence=0.99),
        Word(text="here's", start=2.3, end=2.6, confidence=0.94),
        Word(text="the", start=2.6, end=2.8, confidence=0.99),
        Word(text="thing.", start=2.8, end=3.2, confidence=0.96),
    ]


@pytest.fixture
def sample_segment(sample_words: list[Word]) -> Segment:
    """Sample transcript segment."""
    return Segment(
        text="Everything is expensive now. But here's the thing.",
        start=0.0,
        end=3.2,
        words=sample_words,
    )


@pytest.fixture
def sample_transcript(sample_segment: Segment) -> Transcript:
    """Sample transcript."""
    return Transcript(
        segments=[sample_segment],
        duration=3.2,
        language="en",
    )


@pytest.fixture
def sample_beat() -> Beat:
    """Sample analyzed beat."""
    return Beat(
        beat_id="b0001",
        start=0.0,
        end=3.2,
        text="Everything is expensive now. But here's the thing.",
        words=[],
        beat_type=BeatType.PUNCHLINE,
        tone="ironic",
        keywords=["expensive", "thing"],
        sentiment=-0.2,
        punchline_score=0.75,
        topic_queries=["expensive prices b roll"],
        cutaway_queries=[
            CutawayQuery(query="reaction meme confused", style=CutawayStyle.REACTION)
        ],
    )


@pytest.fixture
def sample_video_candidate() -> VideoCandidate:
    """Sample video candidate."""
    from datetime import datetime, timezone

    return VideoCandidate(
        video_id="abc123xyz",
        title="Why Everything Is So Expensive Now",
        channel_id="UC123456",
        channel_name="Finance Explained",
        description="0:00 Introduction\n1:30 Inflation\n5:00 Conclusion",
        view_count=1_500_000,
        duration_seconds=420,
        published_at=datetime(2024, 1, 15, tzinfo=timezone.utc),
        thumbnail_url="https://i.ytimg.com/vi/abc123xyz/mqdefault.jpg",
        query_source="expensive prices b roll",
        score_breakdown=ScoreBreakdown(
            relevance=0.85,
            quality=0.70,
            recency=0.90,
            duration_fit=0.95,
            timestamp_bonus=0.80,
        ),
        total_score=0.82,
        timestamp_hints=[
            TimestampHint(start_sec=0, end_sec=90, label="Introduction"),
            TimestampHint(start_sec=90, end_sec=300, label="Inflation"),
            TimestampHint(start_sec=300, end_sec=420, label="Conclusion"),
        ],
        notes=["has_chapters", "high_relevance"],
    )


@pytest.fixture
def beat_config() -> BeatConfig:
    """Default beat configuration."""
    return BeatConfig(
        min_duration=2.0,
        max_duration=6.0,
        target_duration=4.0,
        min_cutaway_spacing=8.0,
    )


@pytest.fixture
def pipeline_config(tmp_path: Path) -> PipelineConfig:
    """Sample pipeline configuration."""
    audio_path = tmp_path / "test.mp3"
    audio_path.touch()

    return PipelineConfig(
        audio_path=audio_path,
        output_dir=tmp_path / "out",
        mode=PipelineMode.LONGFORM,
        niche="general",
        cache_dir=tmp_path / "cache",
    )


@pytest.fixture
def fixtures_dir() -> Path:
    """Path to test fixtures directory."""
    return Path(__file__).parent / "fixtures"
