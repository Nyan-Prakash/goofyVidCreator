"""Beat data models for segmented audio content."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from vo2viz.models.transcript import Word


class BeatType(str, Enum):
    """Types of beats based on content analysis."""

    EXPLAIN = "EXPLAIN"  # Informational/explanatory content
    EXAMPLE = "EXAMPLE"  # Illustrative example or case study
    EMPHASIS = "EMPHASIS"  # Important point being stressed
    PUNCHLINE = "PUNCHLINE"  # Comedic/surprising moment
    TRANSITION = "TRANSITION"  # Topic change or segue


class CutawayStyle(str, Enum):
    """Styles for comedic cutaway visuals."""

    REACTION = "REACTION"  # Reaction meme/face (facepalm, confused, stare)
    ABSURD_STOCK = "ABSURD_STOCK"  # Absurd stock footage (chaos, dramatic zoom)
    IRONIC_CONTRAST = "IRONIC_CONTRAST"  # Contrasting imagery (luxury vs broke)
    LITERAL_GAG = "LITERAL_GAG"  # Literal interpretation of metaphor


class CutawayQuery(BaseModel):
    """A cutaway query with its intended style."""

    query: str = Field(..., description="The search query string")
    style: CutawayStyle = Field(..., description="The cutaway style this query targets")


class Beat(BaseModel):
    """A timed segment of the narration with analysis."""

    beat_id: str = Field(..., description="Unique identifier for this beat")
    start: float = Field(..., ge=0, description="Start time in seconds")
    end: float = Field(..., ge=0, description="End time in seconds")
    text: str = Field(..., description="The transcript text for this beat")
    words: list[Word] = Field(default_factory=list, description="Words in this beat")

    # Analysis results (populated by intent.py)
    beat_type: Optional[BeatType] = Field(default=None, description="Classified beat type")
    tone: Optional[str] = Field(default=None, description="Detected tone (serious, ironic, etc.)")
    keywords: list[str] = Field(default_factory=list, description="Extracted keywords")
    entities: list[str] = Field(default_factory=list, description="Named entities")
    sentiment: float = Field(default=0.0, ge=-1, le=1, description="Sentiment score")
    punchline_score: float = Field(
        default=0.0, ge=0, le=1, description="Likelihood this is a punchline"
    )

    # Query results (populated by queries.py)
    topic_queries: list[str] = Field(
        default_factory=list, description="Topic/b-roll search queries"
    )
    cutaway_queries: list[CutawayQuery] = Field(
        default_factory=list, description="Cutaway search queries with styles"
    )

    @property
    def duration(self) -> float:
        """Duration of the beat in seconds."""
        return self.end - self.start

    @property
    def is_punchline(self) -> bool:
        """Whether this beat is classified as a punchline."""
        return self.beat_type == BeatType.PUNCHLINE or self.punchline_score >= 0.7

    @property
    def needs_cutaway(self) -> bool:
        """Whether this beat should have cutaway suggestions."""
        return self.punchline_score >= 0.5 or self.beat_type == BeatType.PUNCHLINE
