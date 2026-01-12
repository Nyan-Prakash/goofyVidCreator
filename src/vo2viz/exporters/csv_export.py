"""CSV export for spreadsheet-based editing workflows."""

import csv
import logging
from io import StringIO
from pathlib import Path

from vo2viz.models.beat import Beat
from vo2viz.models.candidate import BeatCandidates
from vo2viz.models.config import PipelineConfig
from typing import Optional

logger = logging.getLogger(__name__)


def _format_time(seconds: float) -> str:
    """Format seconds as MM:SS or HH:MM:SS."""
    total_seconds = int(seconds)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, secs = divmod(remainder, 60)

    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def export_storyboard_csv(
    beats: list[Beat],
    candidates_by_beat: dict[str, BeatCandidates],
    config: PipelineConfig,
    output_path: Optional[Path] = None,
) -> str:
    """Export storyboard as CSV for spreadsheet workflows.

    Creates one row per beat with columns for timing, text, and top suggestions.

    Args:
        beats: Analyzed beats with queries
        candidates_by_beat: Mapping of beat_id to candidates
        config: Pipeline configuration
        output_path: Path to write CSV file (optional)

    Returns:
        The CSV string
    """
    output = StringIO()
    writer = csv.writer(output)

    # Header row
    header = [
        "beat_id",
        "start_time",
        "end_time",
        "duration",
        "text",
        "beat_type",
        "tone",
        "punchline_score",
        "keywords",
        "suggestion_1_title",
        "suggestion_1_url",
        "suggestion_1_channel",
        "suggestion_1_score",
        "suggestion_1_timestamp",
        "suggestion_2_title",
        "suggestion_2_url",
        "suggestion_2_channel",
        "suggestion_2_score",
        "suggestion_2_timestamp",
        "suggestion_3_title",
        "suggestion_3_url",
        "suggestion_3_channel",
        "suggestion_3_score",
        "suggestion_3_timestamp",
        "has_cutaway",
        "cutaway_queries",
        "selected",  # Empty column for editor to mark selections
        "notes",  # Empty column for editor notes
    ]
    writer.writerow(header)

    # Data rows
    for beat in beats:
        row = [
            beat.beat_id,
            _format_time(beat.start),
            _format_time(beat.end),
            f"{beat.duration:.1f}",
            beat.text,
            beat.beat_type.value if beat.beat_type else "",
            beat.tone or "",
            f"{beat.punchline_score:.2f}",
            ", ".join(beat.keywords),
        ]

        # Add top 3 suggestions
        beat_candidates = candidates_by_beat.get(beat.beat_id)
        top_candidates = beat_candidates.top_candidates[:3] if beat_candidates else []

        for i in range(3):
            if i < len(top_candidates):
                candidate = top_candidates[i]

                # Format timestamp hint if available
                timestamp_str = ""
                if candidate.timestamp_hints:
                    hint = candidate.timestamp_hints[0]
                    timestamp_str = _format_time(hint.start_sec)
                    if hint.end_sec:
                        timestamp_str += f"-{_format_time(hint.end_sec)}"

                row.extend([
                    candidate.title,
                    candidate.youtube_url,
                    candidate.channel_name,
                    f"{candidate.total_score:.2f}",
                    timestamp_str,
                ])
            else:
                row.extend(["", "", "", "", ""])

        # Cutaway info
        has_cutaway = "Yes" if beat.cutaway_queries else "No"
        cutaway_queries = "; ".join(cq.query for cq in beat.cutaway_queries)

        row.extend([
            has_cutaway,
            cutaway_queries,
            "",  # selected (empty)
            "",  # notes (empty)
        ])

        writer.writerow(row)

    csv_content = output.getvalue()

    # Write to file if path provided
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8", newline="") as f:
            f.write(csv_content)
        logger.info(f"Exported CSV storyboard to {output_path}")

    return csv_content


def export_candidates_csv(
    beats: list[Beat],
    candidates_by_beat: dict[str, BeatCandidates],
    output_path: Optional[Path] = None,
) -> str:
    """Export all candidates as a detailed CSV.

    Creates one row per candidate with full scoring details.

    Args:
        beats: Analyzed beats
        candidates_by_beat: Mapping of beat_id to candidates
        output_path: Path to write CSV file (optional)

    Returns:
        The CSV string
    """
    output = StringIO()
    writer = csv.writer(output)

    # Header row
    header = [
        "beat_id",
        "beat_time",
        "video_id",
        "title",
        "channel",
        "url",
        "duration",
        "view_count",
        "total_score",
        "relevance_score",
        "quality_score",
        "recency_score",
        "duration_fit_score",
        "timestamp_bonus",
        "diversity_penalty",
        "has_chapters",
        "timestamp_hint",
        "query_source",
        "is_cutaway",
        "cutaway_style",
        "notes",
    ]
    writer.writerow(header)

    # Data rows
    for beat in beats:
        beat_time = _format_time(beat.start)
        beat_candidates = candidates_by_beat.get(beat.beat_id)

        if not beat_candidates:
            continue

        for candidate in beat_candidates.all_candidates:
            # Score breakdown
            breakdown = candidate.score_breakdown
            relevance = f"{breakdown.relevance:.3f}" if breakdown else ""
            quality = f"{breakdown.quality:.3f}" if breakdown else ""
            recency = f"{breakdown.recency:.3f}" if breakdown else ""
            duration_fit = f"{breakdown.duration_fit:.3f}" if breakdown else ""
            timestamp_bonus = f"{breakdown.timestamp_bonus:.3f}" if breakdown else ""
            diversity_penalty = f"{breakdown.diversity_penalty:.3f}" if breakdown else ""

            # Timestamp hint
            timestamp_hint = ""
            if candidate.timestamp_hints:
                hint = candidate.timestamp_hints[0]
                timestamp_hint = f"{hint.label} @ {_format_time(hint.start_sec)}"

            # Cutaway info
            is_cutaway = "Yes" if candidate.cutaway_style else "No"
            cutaway_style = candidate.cutaway_style.value if candidate.cutaway_style else ""

            row = [
                beat.beat_id,
                beat_time,
                candidate.video_id,
                candidate.title,
                candidate.channel_name,
                candidate.youtube_url,
                candidate.duration_formatted,
                candidate.view_count,
                f"{candidate.total_score:.3f}",
                relevance,
                quality,
                recency,
                duration_fit,
                timestamp_bonus,
                diversity_penalty,
                "Yes" if "has_chapters" in candidate.notes else "No",
                timestamp_hint,
                candidate.query_source,
                is_cutaway,
                cutaway_style,
                "; ".join(candidate.notes),
            ]
            writer.writerow(row)

    csv_content = output.getvalue()

    # Write to file if path provided
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8", newline="") as f:
            f.write(csv_content)
        logger.info(f"Exported candidates CSV to {output_path}")

    return csv_content
