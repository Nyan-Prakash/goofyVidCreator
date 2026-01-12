"""Markdown export for human-readable storyboard."""

import logging
from pathlib import Path

from vo2viz.models.beat import Beat
from vo2viz.models.candidate import BeatCandidates
from vo2viz.models.config import PipelineConfig
from vo2viz.models.transcript import Transcript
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


def _truncate_text(text: str, max_length: int = 80) -> str:
    """Truncate text with ellipsis if too long."""
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def export_storyboard_markdown(
    beats: list[Beat],
    candidates_by_beat: dict[str, BeatCandidates],
    config: PipelineConfig,
    transcript: Optional[Transcript] = None,
    output_path: Optional[Path] = None,
) -> str:
    """Export storyboard as Markdown.

    Args:
        beats: Analyzed beats with queries
        candidates_by_beat: Mapping of beat_id to candidates
        config: Pipeline configuration
        transcript: Original transcript (optional)
        output_path: Path to write Markdown file (optional)

    Returns:
        The Markdown string
    """
    lines = []

    # Header
    lines.append("# Visual Storyboard")
    lines.append("")
    lines.append(f"**Audio:** `{config.audio_path.name}`")
    if transcript:
        lines.append(f"**Duration:** {_format_time(transcript.duration)}")
        lines.append(f"**Language:** {transcript.language}")
    lines.append(f"**Mode:** {config.mode.value}")
    lines.append(f"**Niche:** {config.niche}")
    lines.append(f"**Cutaway Level:** {config.cutaway_level.value}")
    lines.append("")

    # Summary stats
    total_beats = len(beats)
    punchline_beats = sum(1 for b in beats if b.punchline_score >= 0.5)
    cutaway_beats = sum(1 for b in beats if b.cutaway_queries)

    lines.append("## Summary")
    lines.append("")
    lines.append(f"- **Total Beats:** {total_beats}")
    lines.append(f"- **Punchline Beats:** {punchline_beats}")
    lines.append(f"- **Beats with Cutaways:** {cutaway_beats}")
    lines.append("")

    # Beat table
    lines.append("## Beat List")
    lines.append("")
    lines.append("| Time | Type | Text | Top Suggestions |")
    lines.append("|------|------|------|-----------------|")

    for beat in beats:
        time_range = f"{_format_time(beat.start)}-{_format_time(beat.end)}"
        beat_type = beat.beat_type.value if beat.beat_type else "?"

        # Add punchline indicator
        if beat.punchline_score >= 0.7:
            beat_type = f"**{beat_type}** \U0001F3AF"
        elif beat.cutaway_queries:
            beat_type = f"{beat_type} \U0001F3AC"

        text = _truncate_text(beat.text, 60)

        # Get top 3 suggestions
        beat_candidates = candidates_by_beat.get(beat.beat_id)
        suggestions = []
        if beat_candidates:
            for candidate in beat_candidates.top_candidates[:3]:
                title = _truncate_text(candidate.title, 30)
                suggestions.append(f"[{title}]({candidate.youtube_url})")

        suggestions_str = "<br>".join(suggestions) if suggestions else "-"

        lines.append(f"| {time_range} | {beat_type} | {text} | {suggestions_str} |")

    lines.append("")

    # Detailed beat sections
    lines.append("## Detailed Beats")
    lines.append("")

    for beat in beats:
        lines.append(f"### Beat {beat.beat_id}: {_format_time(beat.start)} - {_format_time(beat.end)}")
        lines.append("")

        # Beat info
        lines.append(f"**Type:** {beat.beat_type.value if beat.beat_type else 'Unknown'}")
        if beat.tone:
            lines.append(f"**Tone:** {beat.tone}")
        if beat.punchline_score >= 0.5:
            lines.append(f"**Punchline Score:** {beat.punchline_score:.2f}")
        lines.append("")

        # Text
        lines.append(f"> {beat.text}")
        lines.append("")

        # Keywords
        if beat.keywords:
            lines.append(f"**Keywords:** {', '.join(beat.keywords)}")
            lines.append("")

        # Candidates
        beat_candidates = candidates_by_beat.get(beat.beat_id)
        if beat_candidates and beat_candidates.all_candidates:
            lines.append("**Suggested Videos:**")
            lines.append("")

            for i, candidate in enumerate(beat_candidates.top_candidates[:5], 1):
                score_str = f"(score: {candidate.total_score:.2f})"

                # Add timestamp hint if available
                hint_str = ""
                if candidate.timestamp_hints:
                    hint = candidate.timestamp_hints[0]
                    hint_str = f" @ {_format_time(hint.start_sec)}"
                    if hint.end_sec:
                        hint_str += f"-{_format_time(hint.end_sec)}"

                lines.append(f"{i}. [{candidate.title}]({candidate.youtube_url}) - *{candidate.channel_name}* {score_str}{hint_str}")

            lines.append("")

        # Cutaway queries
        if beat.cutaway_queries:
            lines.append("**Cutaway Queries:**")
            for cq in beat.cutaway_queries:
                lines.append(f"- `{cq.query}` ({cq.style.value})")
            lines.append("")

        lines.append("---")
        lines.append("")

    # Join all lines
    markdown_content = "\n".join(lines)

    # Write to file if path provided
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(markdown_content)
        logger.info(f"Exported Markdown storyboard to {output_path}")

    return markdown_content
