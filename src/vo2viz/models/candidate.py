"""Video candidate data models for YouTube search results."""

from datetime import datetime

from pydantic import BaseModel, Field

from vo2viz.models.beat import CutawayStyle


class TimestampHint(BaseModel):
    """A suggested timestamp range within a video."""

    start_sec: int = Field(..., ge=0, description="Start time in seconds")
    end_sec: int | None = Field(default=None, description="End time in seconds (if known)")
    label: str = Field(..., description="Chapter/section label")

    @property
    def duration(self) -> int | None:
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

        Updated weights to prioritize humor and recognizability:
        - humor_potential: 20% (highest priority - makes videos funnier)
        - recognizability: 10% (viral memes are better)
        - visual_quality: 5% (avoid bad clips)
        - relevance: 25% (down from 35%)
        - quality: 15% (down from 25%)
        - recency: 10% (down from 15%)
        - duration_fit: 10% (down from 15%)
        - timestamp_bonus: 5% (down from 10%)
        """
        return (
            self.relevance * 0.25  # DOWN from 0.35
            + self.quality * 0.15  # DOWN from 0.25
            + self.recency * 0.10  # DOWN from 0.15
            + self.duration_fit * 0.10  # DOWN from 0.15
            + self.timestamp_bonus * 0.05  # DOWN from 0.10
            + self.humor_potential * 0.20  # NEW - highest priority!
            + self.recognizability * 0.10  # NEW - viral memes
            + self.visual_quality * 0.05  # NEW - avoid bad clips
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
    published_at: datetime | None = Field(default=None, description="Publication date")
    thumbnail_url: str = Field(default="", description="Thumbnail URL")

    # Scoring
    score_breakdown: ScoreBreakdown | None = Field(
        default=None, description="Detailed score breakdown"
    )
    total_score: float = Field(default=0.0, ge=0, description="Total computed score")

    # Metadata
    timestamp_hints: list[TimestampHint] = Field(
        default_factory=list, description="Suggested timestamp ranges"
    )
    query_source: str = Field(default="", description="Which query found this video")
    cutaway_style: CutawayStyle | None = Field(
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
