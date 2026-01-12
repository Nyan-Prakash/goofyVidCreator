"""Configuration models for the vo2viz pipeline."""

from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field
from typing import Optional


class PipelineMode(str, Enum):
    """Pipeline mode affecting beat duration and cutaway frequency."""

    LONGFORM = "longform"  # 8-20 minute videos, slower cuts
    SHORTS = "shorts"  # 30-90 second videos, faster cuts


class CutawayLevel(str, Enum):
    """Frequency/intensity of cutaway suggestions."""

    LOW = "low"  # Minimal cutaways, only strong punchlines
    MEDIUM = "medium"  # Moderate cutaways, balanced approach
    HIGH = "high"  # Frequent cutaways, comedy-heavy style


class BeatConfig(BaseModel):
    """Configuration for beat segmentation."""

    min_duration: float = Field(default=2.0, ge=0.5, description="Minimum beat duration in seconds")
    max_duration: float = Field(default=6.0, ge=1.0, description="Maximum beat duration in seconds")
    target_duration: float = Field(
        default=4.0, ge=0.5, description="Target beat duration in seconds"
    )

    # Cutaway spacing
    min_cutaway_spacing: float = Field(
        default=8.0, ge=0, description="Minimum seconds between cutaways"
    )

    @classmethod
    def for_mode(cls, mode: PipelineMode) -> "BeatConfig":
        """Get default beat config for a pipeline mode."""
        if mode == PipelineMode.SHORTS:
            return cls(
                min_duration=1.5,
                max_duration=4.0,
                target_duration=2.5,
                min_cutaway_spacing=3.0,
            )
        return cls()  # Default longform settings


class ScoringConfig(BaseModel):
    """Configuration for candidate scoring weights."""

    relevance_weight: float = Field(default=0.35, ge=0, le=1)
    quality_weight: float = Field(default=0.25, ge=0, le=1)
    recency_weight: float = Field(default=0.15, ge=0, le=1)
    duration_fit_weight: float = Field(default=0.15, ge=0, le=1)
    timestamp_bonus_weight: float = Field(default=0.10, ge=0, le=1)

    # Diversity constraints
    max_per_channel: int = Field(
        default=2, ge=1, description="Max videos per channel in top results"
    )
    adjacent_channel_penalty: float = Field(
        default=0.1, ge=0, le=1, description="Penalty for same channel in adjacent beats"
    )

    # Duration preferences
    preferred_min_duration: int = Field(default=30, description="Preferred min video duration (s)")
    preferred_max_duration: int = Field(
        default=300, description="Preferred max video duration (s)"
    )


class YouTubeConfig(BaseModel):
    """Configuration for YouTube API client."""

    api_key: str = Field(..., description="YouTube Data API v3 key")
    max_results_per_query: int = Field(default=10, ge=1, le=50)
    cache_ttl_hours: int = Field(default=24, ge=1, description="Cache TTL in hours")
    use_fallback: bool = Field(
        default=True, description="Use unofficial API as fallback when quota exceeded"
    )
    recency_days: int = Field(
        default=3650, ge=1, description="Only include videos published within this many days"
    )


class PipelineConfig(BaseModel):
    """Main configuration for the vo2viz pipeline."""

    # Input/output
    audio_path: Path = Field(..., description="Path to input audio file")
    output_dir: Path = Field(default=Path("./out"), description="Output directory")

    # Mode settings
    mode: PipelineMode = Field(default=PipelineMode.LONGFORM)
    niche: str = Field(default="general", description="Niche pack to use")
    cutaway_level: CutawayLevel = Field(default=CutawayLevel.MEDIUM)

    # Component configs
    beat_config: BeatConfig = Field(default_factory=BeatConfig)
    scoring_config: ScoringConfig = Field(default_factory=ScoringConfig)
    youtube_config: Optional[YouTubeConfig] = Field(default=None)

    # Whisper settings
    whisper_model: str = Field(
        default="medium", description="Whisper model size (tiny, base, small, medium, large)"
    )
    language: Optional[str] = Field(default=None, description="Language code (auto-detect if None)")

    # Processing options
    max_candidates: int = Field(default=10, ge=1, le=50, description="Max candidates per beat")
    cache_dir: Path = Field(default=Path("./data/cache"), description="Cache directory")
    dry_run: bool = Field(
        default=False, description="Run transcription + beats only, skip YouTube"
    )

    def model_post_init(self, __context: object) -> None:
        """Adjust beat config based on mode after initialization."""
        if self.beat_config == BeatConfig():
            self.beat_config = BeatConfig.for_mode(self.mode)

        # Adjust cutaway spacing based on cutaway level
        if self.cutaway_level == CutawayLevel.LOW:
            self.beat_config.min_cutaway_spacing = 15.0
        elif self.cutaway_level == CutawayLevel.HIGH:
            self.beat_config.min_cutaway_spacing = 5.0
