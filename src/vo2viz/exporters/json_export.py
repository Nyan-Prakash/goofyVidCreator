"""JSON export for storyboard output."""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from vo2viz.models.beat import Beat
from vo2viz.models.candidate import BeatCandidates
from vo2viz.models.config import PipelineConfig
from vo2viz.models.transcript import Transcript

logger = logging.getLogger(__name__)


def _generate_run_id() -> str:
    """Generate a unique run ID."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    import random
    suffix = "".join(random.choices("abcdef0123456789", k=4))
    return f"{timestamp}_{suffix}"


def export_storyboard_json(
    beats: list[Beat],
    candidates_by_beat: dict[str, BeatCandidates],
    config: PipelineConfig,
    transcript: Optional[Transcript] = None,
    output_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Export storyboard as JSON.

    Args:
        beats: Analyzed beats with queries
        candidates_by_beat: Mapping of beat_id to candidates
        config: Pipeline configuration
        transcript: Original transcript (optional)
        output_path: Path to write JSON file (optional)

    Returns:
        The storyboard dict
    """
    run_id = _generate_run_id()

    # Build config summary
    config_summary = {
        "mode": config.mode.value,
        "niche": config.niche,
        "cutaway_level": config.cutaway_level.value,
        "whisper_model": config.whisper_model,
        "max_candidates": config.max_candidates,
        "beat_config": {
            "min_duration": config.beat_config.min_duration,
            "max_duration": config.beat_config.max_duration,
            "target_duration": config.beat_config.target_duration,
        },
    }

    # Build audio summary
    audio_summary = {
        "path": str(config.audio_path),
        "duration": transcript.duration if transcript else 0,
    }

    # Build transcript summary
    transcript_summary = None
    if transcript:
        transcript_summary = {
            "language": transcript.language,
            "segments_count": len(transcript.segments),
            "word_count": transcript.word_count,
        }

    # Build beats with candidates
    beats_data = []
    for beat in beats:
        beat_candidates = candidates_by_beat.get(beat.beat_id)

        # Build candidate list
        candidates_list = []
        if beat_candidates:
            for candidate in beat_candidates.top_candidates:
                candidate_data = {
                    "video_id": candidate.video_id,
                    "title": candidate.title,
                    "channel": candidate.channel_name,
                    "duration_sec": candidate.duration_seconds,
                    "published_at": candidate.published_at.isoformat() if candidate.published_at else None,
                    "view_count": candidate.view_count,
                    "score_total": round(candidate.total_score, 3),
                    "score": None,
                    "timestamp_hints": [
                        {
                            "start_sec": hint.start_sec,
                            "end_sec": hint.end_sec,
                            "label": hint.label,
                        }
                        for hint in candidate.timestamp_hints
                    ],
                    "notes": candidate.notes,
                    "url": candidate.youtube_url,
                }

                # Add score breakdown if available
                if candidate.score_breakdown:
                    candidate_data["score"] = {
                        "relevance": round(candidate.score_breakdown.relevance, 3),
                        "quality": round(candidate.score_breakdown.quality, 3),
                        "recency": round(candidate.score_breakdown.recency, 3),
                        "duration_fit": round(candidate.score_breakdown.duration_fit, 3),
                        "timestamp_bonus": round(candidate.score_breakdown.timestamp_bonus, 3),
                        "diversity_penalty": round(candidate.score_breakdown.diversity_penalty, 3),
                    }

                candidates_list.append(candidate_data)

        # Build queries dict
        queries_dict = {
            "topic": beat.topic_queries,
            "cutaway": [
                {"query": cq.query, "style": cq.style.value}
                for cq in beat.cutaway_queries
            ],
        }

        beat_data = {
            "beat_id": beat.beat_id,
            "start": round(beat.start, 2),
            "end": round(beat.end, 2),
            "text": beat.text,
            "beat_type": beat.beat_type.value if beat.beat_type else None,
            "tone": beat.tone,
            "punchline_score": round(beat.punchline_score, 3),
            "keywords": beat.keywords,
            "queries": queries_dict,
            "candidates": candidates_list,
        }

        beats_data.append(beat_data)

    # Assemble full storyboard
    storyboard = {
        "run_id": run_id,
        "config": config_summary,
        "audio": audio_summary,
        "transcript": transcript_summary,
        "beats": beats_data,
    }

    # Write to file if path provided
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(storyboard, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"Exported JSON storyboard to {output_path}")

    return storyboard
