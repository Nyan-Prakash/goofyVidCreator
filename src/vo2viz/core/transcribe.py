"""Audio transcription using Whisper with word-level timestamps."""

import inspect
import hashlib
import json
import logging
from pathlib import Path

from vo2viz.models.transcript import Segment, Transcript, Word
from typing import Optional

logger = logging.getLogger(__name__)


def _hash_audio_file(audio_path: Path) -> str:
    """Generate a hash for the audio file for caching."""
    hasher = hashlib.sha256()
    with open(audio_path, "rb") as f:
        # Read first 1MB + file size for quick fingerprinting
        data = f.read(1024 * 1024)
        hasher.update(data)
        hasher.update(str(audio_path.stat().st_size).encode())
    return hasher.hexdigest()[:16]


def _get_cache_path(audio_path: Path, cache_dir: Path, model: str) -> Path:
    """Get the cache file path for a transcript."""
    file_hash = _hash_audio_file(audio_path)
    return cache_dir / f"transcript_{file_hash}_{model}.json"


def _load_cached_transcript(cache_path: Path) -> Optional[Transcript]:
    """Load transcript from cache if it exists."""
    if cache_path.exists():
        try:
            with open(cache_path) as f:
                data = json.load(f)
            return Transcript.model_validate(data)
        except Exception as e:
            logger.warning(f"Failed to load cached transcript: {e}")
    return None


def _save_transcript_cache(transcript: Transcript, cache_path: Path) -> None:
    """Save transcript to cache."""
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        with open(cache_path, "w") as f:
            json.dump(transcript.model_dump(), f, default=str)
    except Exception as e:
        logger.warning(f"Failed to save transcript cache: {e}")


def transcribe_audio(
    audio_path: Path,
    model_size: str = "medium",
    language: Optional[str] = None,
    cache_dir: Optional[Path] = None,
) -> Transcript:
    """Transcribe audio file using Whisper with word-level timestamps.

    Args:
        audio_path: Path to the audio file (mp3, wav, m4a, etc.)
        model_size: Whisper model size (tiny, base, small, medium, large)
        language: Language code (e.g., 'en'). Auto-detect if None.
        cache_dir: Directory for caching transcripts. No caching if None.

    Returns:
        Transcript with word-level timing information.
    """
    # Check cache first
    if cache_dir:
        cache_path = _get_cache_path(audio_path, cache_dir, model_size)
        cached = _load_cached_transcript(cache_path)
        if cached:
            logger.info(f"Loaded transcript from cache: {cache_path}")
            return cached

    logger.info(f"Transcribing {audio_path} with model={model_size}")

    # Import here to avoid slow startup
    try:
        import whisper_timestamped as whisper
    except ImportError:
        logger.warning("whisper-timestamped not available, falling back to openai-whisper")
        import whisper

    # Load model
    model = whisper.load_model(model_size)

    # Transcribe with word timestamps when supported by the backend.
    transcribe_options = {}
    if language:
        transcribe_options["language"] = language
    if "word_timestamps" in inspect.signature(whisper.transcribe).parameters:
        transcribe_options["word_timestamps"] = True

    result = whisper.transcribe(model, str(audio_path), **transcribe_options)

    # Convert to our data model
    segments = []
    detected_language = result.get("language", "en")

    for seg in result.get("segments", []):
        words = []
        for word_data in seg.get("words", []):
            words.append(
                Word(
                    text=word_data.get("word", word_data.get("text", "")).strip(),
                    start=word_data.get("start", 0.0),
                    end=word_data.get("end", 0.0),
                    confidence=word_data.get("confidence", word_data.get("probability", 1.0)),
                )
            )

        segments.append(
            Segment(
                text=seg.get("text", "").strip(),
                start=seg.get("start", 0.0),
                end=seg.get("end", 0.0),
                words=words,
            )
        )

    # Calculate total duration
    duration = 0.0
    if segments:
        duration = segments[-1].end

    transcript = Transcript(
        segments=segments,
        duration=duration,
        language=detected_language,
    )

    # Save to cache
    if cache_dir:
        _save_transcript_cache(transcript, cache_path)
        logger.info(f"Saved transcript to cache: {cache_path}")

    logger.info(f"Transcription complete: {len(segments)} segments, {transcript.word_count} words")
    return transcript
