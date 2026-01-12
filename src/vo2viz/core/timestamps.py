"""Timestamp/chapter extraction from video descriptions."""

import logging
import re

from vo2viz.models.candidate import TimestampHint, VideoCandidate
from typing import Optional

logger = logging.getLogger(__name__)

# Timestamp patterns (ordered by specificity)
TIMESTAMP_PATTERNS = [
    # Standard format: "1:30 Label" or "1:30 - Label" or "01:30:00 Label"
    re.compile(r"^(\d{1,2}:\d{2}(?::\d{2})?)\s*[-–—:]?\s*(.+)$"),
    # Bracketed: "[1:30] Label"
    re.compile(r"^\[(\d{1,2}:\d{2}(?::\d{2})?)\]\s*(.+)$"),
    # Reversed: "Label - 1:30" or "Label 1:30"
    re.compile(r"^(.+?)\s*[-–—]\s*(\d{1,2}:\d{2}(?::\d{2})?)$"),
    # Parenthetical: "(1:30) Label"
    re.compile(r"^\((\d{1,2}:\d{2}(?::\d{2})?)\)\s*(.+)$"),
]


def _parse_timestamp_to_seconds(timestamp: str) -> int:
    """Convert timestamp string to seconds.

    Handles formats: "1:30", "01:30", "1:30:45", "01:30:45"
    """
    parts = timestamp.split(":")
    try:
        if len(parts) == 3:
            hours, minutes, seconds = map(int, parts)
            return hours * 3600 + minutes * 60 + seconds
        elif len(parts) == 2:
            minutes, seconds = map(int, parts)
            return minutes * 60 + seconds
    except ValueError:
        pass
    return 0


def _extract_timestamps_from_line(line: str) -> Optional[tuple[int, str]]:
    """Try to extract a timestamp and label from a single line.

    Returns:
        Tuple of (seconds, label) if found, None otherwise
    """
    line = line.strip()
    if not line:
        return None

    for pattern in TIMESTAMP_PATTERNS:
        match = pattern.match(line)
        if match:
            groups = match.groups()

            # Determine which group is timestamp vs label
            if groups[0] and ":" in groups[0]:
                timestamp_str = groups[0]
                label = groups[1] if len(groups) > 1 else ""
            elif len(groups) > 1 and ":" in groups[1]:
                timestamp_str = groups[1]
                label = groups[0]
            else:
                continue

            seconds = _parse_timestamp_to_seconds(timestamp_str)
            label = label.strip()

            if seconds >= 0 and label:
                return (seconds, label)

    return None


def extract_timestamps(description: str) -> list[TimestampHint]:
    """Extract chapter timestamps from a video description.

    Args:
        description: YouTube video description text

    Returns:
        List of TimestampHint objects, sorted by time
    """
    if not description:
        return []

    hints = []
    lines = description.split("\n")

    for line in lines:
        result = _extract_timestamps_from_line(line)
        if result:
            seconds, label = result
            hints.append(TimestampHint(start_sec=seconds, label=label))

    # Sort by timestamp
    hints.sort(key=lambda h: h.start_sec)

    # Calculate end times based on next timestamp
    for i in range(len(hints) - 1):
        hints[i].end_sec = hints[i + 1].start_sec

    logger.debug(f"Extracted {len(hints)} timestamps from description")
    return hints


def match_hints_to_keywords(
    hints: list[TimestampHint],
    keywords: list[str],
    min_overlap: int = 1,
) -> list[TimestampHint]:
    """Filter hints to those matching given keywords.

    Args:
        hints: List of timestamp hints
        keywords: Keywords to match against
        min_overlap: Minimum number of keyword matches required

    Returns:
        Filtered list of hints with keyword matches
    """
    if not hints or not keywords:
        return []

    # Normalize keywords for matching
    keywords_lower = {kw.lower() for kw in keywords}

    matching_hints = []
    for hint in hints:
        # Tokenize label
        label_words = set(re.findall(r"\b\w+\b", hint.label.lower()))

        # Count overlapping keywords
        overlap = len(label_words & keywords_lower)

        if overlap >= min_overlap:
            matching_hints.append(hint)

    return matching_hints


def add_timestamp_hints_to_candidates(
    candidates: list[VideoCandidate],
    keywords: Optional[list[str]] = None,
) -> list[VideoCandidate]:
    """Extract and add timestamp hints to video candidates.

    Args:
        candidates: List of video candidates with descriptions
        keywords: Optional keywords to filter relevant timestamps

    Returns:
        The same candidates with timestamp_hints populated
    """
    for candidate in candidates:
        # Extract all timestamps
        hints = extract_timestamps(candidate.description)

        if hints:
            # Add note that video has chapters
            if "has_chapters" not in candidate.notes:
                candidate.notes.append("has_chapters")

            # Filter by keywords if provided
            if keywords:
                matched = match_hints_to_keywords(hints, keywords)
                if matched:
                    candidate.timestamp_hints = matched
                else:
                    # Keep all hints if no keyword matches
                    candidate.timestamp_hints = hints
            else:
                candidate.timestamp_hints = hints

    return candidates


def suggest_timestamp_range(
    candidate: VideoCandidate,
    keywords: list[str],
    default_duration: int = 20,
) -> Optional[tuple[int, int]]:
    """Suggest a specific timestamp range for a candidate based on keywords.

    Args:
        candidate: Video candidate with timestamp hints
        keywords: Keywords to match
        default_duration: Default clip duration if end time unknown

    Returns:
        Tuple of (start_sec, end_sec) or None if no good match
    """
    if not candidate.timestamp_hints:
        return None

    # Find best matching hint
    best_hint = None
    best_overlap = 0

    keywords_lower = {kw.lower() for kw in keywords}

    for hint in candidate.timestamp_hints:
        label_words = set(re.findall(r"\b\w+\b", hint.label.lower()))
        overlap = len(label_words & keywords_lower)

        if overlap > best_overlap:
            best_overlap = overlap
            best_hint = hint

    if best_hint and best_overlap > 0:
        start = best_hint.start_sec
        end = best_hint.end_sec if best_hint.end_sec else start + default_duration

        # Clamp to video duration
        if candidate.duration_seconds > 0:
            end = min(end, candidate.duration_seconds)

        return (start, end)

    return None
