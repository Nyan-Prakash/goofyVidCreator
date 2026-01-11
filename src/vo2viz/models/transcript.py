"""Transcript data models for audio transcription output."""

from pydantic import BaseModel, Field


class Word(BaseModel):
    """A single word with timing information."""

    text: str = Field(..., description="The word text")
    start: float = Field(..., ge=0, description="Start time in seconds")
    end: float = Field(..., ge=0, description="End time in seconds")
    confidence: float = Field(default=1.0, ge=0, le=1, description="Recognition confidence")

    @property
    def duration(self) -> float:
        """Duration of the word in seconds."""
        return self.end - self.start


class Segment(BaseModel):
    """A transcript segment (typically a sentence or phrase)."""

    text: str = Field(..., description="The segment text")
    start: float = Field(..., ge=0, description="Start time in seconds")
    end: float = Field(..., ge=0, description="End time in seconds")
    words: list[Word] = Field(default_factory=list, description="Words in this segment")

    @property
    def duration(self) -> float:
        """Duration of the segment in seconds."""
        return self.end - self.start


class Transcript(BaseModel):
    """Complete transcript of an audio file."""

    segments: list[Segment] = Field(..., description="List of transcript segments")
    duration: float = Field(..., ge=0, description="Total audio duration in seconds")
    language: str = Field(default="en", description="Detected or specified language code")

    @property
    def text(self) -> str:
        """Full transcript text."""
        return " ".join(seg.text for seg in self.segments)

    @property
    def word_count(self) -> int:
        """Total number of words."""
        return sum(len(seg.words) for seg in self.segments)

    @property
    def all_words(self) -> list[Word]:
        """Flat list of all words across segments."""
        words = []
        for seg in self.segments:
            words.extend(seg.words)
        return words
