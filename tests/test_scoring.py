"""Tests for candidate scoring and ranking."""

from datetime import datetime, timedelta, timezone

import pytest

from vo2viz.core.scoring import (
    apply_diversity_constraints,
    penalize_adjacent_channel_repetition,
    score_and_rank_candidates,
    score_candidate,
)
from vo2viz.models.beat import Beat
from vo2viz.models.candidate import ScoreBreakdown, VideoCandidate
from vo2viz.models.config import ScoringConfig


def _make_candidate(
    video_id: str,
    title: str = "Test Video",
    channel_id: str = "ch1",
    view_count: int = 100000,
    duration: int = 120,
    days_old: int = 365,
) -> VideoCandidate:
    """Helper to create test candidates."""
    return VideoCandidate(
        video_id=video_id,
        title=title,
        channel_id=channel_id,
        channel_name=f"Channel {channel_id}",
        view_count=view_count,
        duration_seconds=duration,
        published_at=datetime.now(timezone.utc) - timedelta(days=days_old),
    )


def _make_beat(keywords: list[str] | None = None) -> Beat:
    """Helper to create test beat."""
    return Beat(
        beat_id="b0001",
        start=0.0,
        end=3.0,
        text="Test beat text",
        keywords=keywords or ["test", "video"],
    )


class TestScoreCandidate:
    """Tests for individual candidate scoring."""

    def test_relevance_scoring(self):
        """Candidates with matching keywords should score higher."""
        beat = _make_beat(keywords=["finance", "market"])

        relevant = _make_candidate("v1", title="Finance Market Analysis")
        irrelevant = _make_candidate("v2", title="Cooking Tutorial")

        config = ScoringConfig()

        score_candidate(relevant, beat, config)
        score_candidate(irrelevant, beat, config)

        assert relevant.score_breakdown is not None
        assert irrelevant.score_breakdown is not None
        assert relevant.score_breakdown.relevance > irrelevant.score_breakdown.relevance

    def test_quality_scoring_view_count(self):
        """Higher view counts should score better (log scale)."""
        beat = _make_beat()
        config = ScoringConfig()

        high_views = _make_candidate("v1", view_count=1_000_000)
        low_views = _make_candidate("v2", view_count=1_000)

        score_candidate(high_views, beat, config)
        score_candidate(low_views, beat, config)

        assert high_views.score_breakdown.quality > low_views.score_breakdown.quality

    def test_recency_scoring(self):
        """Videos in sweet spot (1-3 years) should score highest."""
        beat = _make_beat()
        config = ScoringConfig()

        optimal_age = _make_candidate("v1", days_old=365)  # 1 year old
        too_new = _make_candidate("v2", days_old=30)  # 1 month old
        too_old = _make_candidate("v3", days_old=3650)  # 10 years old

        score_candidate(optimal_age, beat, config)
        score_candidate(too_new, beat, config)
        score_candidate(too_old, beat, config)

        assert optimal_age.score_breakdown.recency > too_new.score_breakdown.recency
        assert optimal_age.score_breakdown.recency > too_old.score_breakdown.recency

    def test_duration_fit_scoring(self):
        """Videos in preferred duration range score higher."""
        beat = _make_beat()
        config = ScoringConfig(preferred_min_duration=30, preferred_max_duration=300)

        good_duration = _make_candidate("v1", duration=120)  # 2 min
        too_short = _make_candidate("v2", duration=10)  # 10 sec
        too_long = _make_candidate("v3", duration=3600)  # 1 hour

        score_candidate(good_duration, beat, config)
        score_candidate(too_short, beat, config)
        score_candidate(too_long, beat, config)

        assert good_duration.score_breakdown.duration_fit > too_short.score_breakdown.duration_fit
        assert good_duration.score_breakdown.duration_fit > too_long.score_breakdown.duration_fit


class TestApplyDiversityConstraints:
    """Tests for diversity constraints."""

    def test_limits_per_channel(self):
        """Should limit videos per channel in top results."""
        # Create 5 candidates from same channel
        candidates = [
            _make_candidate(f"v{i}", channel_id="ch1")
            for i in range(5)
        ]
        # Set scores
        for i, c in enumerate(candidates):
            c.total_score = 1.0 - i * 0.1
            c.score_breakdown = ScoreBreakdown()

        result = apply_diversity_constraints(candidates, max_per_channel=2, top_n=10)

        # Only 2 from same channel should be in top positions
        channel_counts = {}
        for c in result[:5]:
            ch = c.channel_id
            channel_counts[ch] = channel_counts.get(ch, 0) + 1

        assert channel_counts.get("ch1", 0) <= 2

    def test_preserves_total_candidates(self):
        """All candidates should still be included, just reordered."""
        candidates = [
            _make_candidate(f"v{i}", channel_id=f"ch{i % 2}")
            for i in range(6)
        ]
        for i, c in enumerate(candidates):
            c.total_score = 1.0 - i * 0.1
            c.score_breakdown = ScoreBreakdown()

        result = apply_diversity_constraints(candidates, max_per_channel=2, top_n=10)

        assert len(result) == 6

    def test_applies_diversity_penalty(self):
        """Excess channel candidates should have penalty applied."""
        candidates = [
            _make_candidate(f"v{i}", channel_id="ch1")
            for i in range(4)
        ]
        for i, c in enumerate(candidates):
            c.total_score = 1.0 - i * 0.1
            c.score_breakdown = ScoreBreakdown()

        result = apply_diversity_constraints(candidates, max_per_channel=2, top_n=10)

        # Third and fourth candidates should have penalty
        penalized = [c for c in result if c.score_breakdown.diversity_penalty > 0]
        assert len(penalized) >= 2


class TestPenalizeAdjacentChannelRepetition:
    """Tests for adjacent beat channel penalty."""

    def test_penalizes_same_channel(self):
        """Candidates from previous beat's channel should be penalized."""
        prev_top = _make_candidate("prev", channel_id="ch1")

        candidates = [
            _make_candidate("v1", channel_id="ch1"),  # Same channel
            _make_candidate("v2", channel_id="ch2"),  # Different channel
        ]
        for c in candidates:
            c.total_score = 0.8
            c.score_breakdown = ScoreBreakdown()

        result = penalize_adjacent_channel_repetition(candidates, prev_top, penalty=0.1)

        # ch1 candidate should now have lower score
        ch1_candidate = next(c for c in result if c.channel_id == "ch1")
        ch2_candidate = next(c for c in result if c.channel_id == "ch2")

        assert ch1_candidate.total_score < ch2_candidate.total_score

    def test_no_penalty_without_previous(self):
        """No penalty should be applied if no previous candidate."""
        candidates = [_make_candidate("v1", channel_id="ch1")]
        candidates[0].total_score = 0.8
        candidates[0].score_breakdown = ScoreBreakdown()

        result = penalize_adjacent_channel_repetition(candidates, None, penalty=0.1)

        assert result[0].score_breakdown.diversity_penalty == 0


class TestScoreAndRankCandidates:
    """Tests for full scoring and ranking pipeline."""

    def test_returns_sorted_by_score(self):
        """Results should be sorted by total score descending."""
        beat = _make_beat()
        candidates = [
            _make_candidate("low", view_count=100),
            _make_candidate("high", view_count=10_000_000),
            _make_candidate("mid", view_count=100_000),
        ]

        result = score_and_rank_candidates(candidates, beat)

        scores = [c.total_score for c in result]
        assert scores == sorted(scores, reverse=True)

    def test_handles_empty_candidates(self):
        """Should handle empty candidate list."""
        beat = _make_beat()
        result = score_and_rank_candidates([], beat)
        assert result == []
