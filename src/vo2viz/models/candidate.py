"""Video candidate data models for YouTube search results."""

from datetime import datetime

from pydantic import BaseModel, Field

from vo2viz.models.beat import CutawayStyle
from typing import Optional


class TimestampHint(BaseModel):
    """A suggested timestamp range within a video."""

    start_sec: int = Field(..., ge=0, description="Start time in seconds")
    end_sec: Optional[int] = Field(default=None, description="End time in seconds (if known)")
    label: str = Field(..., description="Chapter/section label")

    @property
    def duration(self) -> Optional[int]:
        """Duration of the hint in seconds, if end is known."""
        if self.end_sec is not None:
            return self.end_sec - self.start_sec
        return None


class ScoreBreakdown(BaseModel):
    """Detailed breakdown of candidate scoring."""

    relevance: float = Field(default=0.0, ge=0, le=1, description="Title/desc keyword match")
    quality: float = Field(default=0.0, ge=0, le=1, description="View count score")
    recency: float = Field(default=0.0, ge=0, le=1, description="Publication date score")
    duration_fit: float = Field(default=0.0, ge=0, le=1, description="Duration appropriateness")
    timestamp_bonus: float = Field(default=0.0, ge=0, le=1, description="Has chapters bonus")
    diversity_penalty: float = Field(
        default=0.0, ge=0, le=1, description="Penalty for channel repetition"
    )

    # NEW HUMOR OPTIMIZATION FIELDS
    humor_potential: float = Field(
        default=0.0, ge=0, le=1, description="How funny/memeable the clip is"
    )
    recognizability: float = Field(
        default=0.0, ge=0, le=1, description="How viral/iconic the meme is"
    )
    visual_quality: float = Field(
        default=0.0, ge=0, le=1, description="Visual analysis score (motion, faces, etc.)"
    )

    @property
    def total(self) -> float:
        """Calculate total score with weights.

        Updated weights to prioritize relevance and literal clips over viral classics:
        - relevance: 35% (HIGHEST - exact match is priority)
        - recency: 20% (UP - prefer modern clips, not 2010 classics)
        - humor_potential: 15% (balanced - funny but relevant)
        - duration_fit: 10% (literal clips are usually short)
        - recognizability: 8% (down - avoid over-using viral classics)
        - quality: 7% (DOWN significantly - views don't matter as much)
        - timestamp_bonus: 3% (helpful but not critical)
        - visual_quality: 2% (avoid bad clips)
        """
        return (
            self.relevance * 0.35  # UP - prioritize exact matches
            + self.recency * 0.20  # UP - modern clips over classics
            + self.humor_potential * 0.15  # Balanced
            + self.duration_fit * 0.10  # Short literal clips
            + self.recognizability * 0.08  # DOWN - less viral classics
            + self.quality * 0.07  # DOWN significantly - views matter less
            + self.timestamp_bonus * 0.03  # Minimal weight
            + self.visual_quality * 0.02  # Minimal weight
            - self.diversity_penalty
        )


class VideoCandidate(BaseModel):
    """A YouTube video candidate for a beat."""

    video_id: str = Field(..., description="YouTube video ID")
    title: str = Field(..., description="Video title")
    channel_id: str = Field(..., description="Channel ID")
    channel_name: str = Field(..., description="Channel name")
    description: str = Field(default="", description="Video description")
    view_count: int = Field(default=0, ge=0, description="View count")
    duration_seconds: int = Field(default=0, ge=0, description="Video duration in seconds")
    published_at: Optional[datetime] = Field(default=None, description="Publication date")
    thumbnail_url: str = Field(default="", description="Thumbnail URL")

    # Scoring
    score_breakdown: Optional[ScoreBreakdown] = Field(
        default=None, description="Detailed score breakdown"
    )
    total_score: float = Field(default=0.0, ge=0, description="Total computed score")

    # Metadata
    timestamp_hints: list[TimestampHint] = Field(
        default_factory=list, description="Suggested timestamp ranges"
    )
    query_source: str = Field(default="", description="Which query found this video")
    cutaway_style: Optional[CutawayStyle] = Field(
        default=None, description="Cutaway style if from cutaway query"
    )
    notes: list[str] = Field(
        default_factory=list, description="Additional notes (has_chapters, high_relevance, etc.)"
    )

    @property
    def youtube_url(self) -> str:
        """Full YouTube video URL."""
        return f"https://www.youtube.com/watch?v={self.video_id}"

    @property
    def duration_formatted(self) -> str:
        """Duration as MM:SS or HH:MM:SS."""
        hours, remainder = divmod(self.duration_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        return f"{minutes}:{seconds:02d}"


class BeatCandidates(BaseModel):
    """Collection of video candidates for a beat."""

    beat_id: str = Field(..., description="The beat these candidates are for")
    topic_candidates: list[VideoCandidate] = Field(
        default_factory=list, description="Topic/b-roll candidates"
    )
    cutaway_candidates: list[VideoCandidate] = Field(
        default_factory=list, description="Cutaway candidates"
    )

    @property
    def all_candidates(self) -> list[VideoCandidate]:
        """All candidates combined."""
        return self.topic_candidates + self.cutaway_candidates

    @property
    def top_candidates(self) -> list[VideoCandidate]:
        """Top candidates by score across both types."""
        all_sorted = sorted(self.all_candidates, key=lambda c: c.total_score, reverse=True)
        return all_sorted[:10]
