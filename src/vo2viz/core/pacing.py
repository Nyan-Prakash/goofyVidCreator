"""Pacing analysis for determining cut timing and duration.

This module analyzes beats to determine optimal pacing:
- Rapid cuts for lists/examples
- Hold for punchlines (let it breathe)
- Standard for explanations
- Energy-based transitions
"""

import logging
from typing import Literal

from vo2viz.models.beats import Beat, BeatType

logger = logging.getLogger(__name__)

CutStyle = Literal["rapid", "standard", "hold"]


class PacingAnalyzer:
    """Determine when to use fast cuts vs longer beats for comedic effect."""

    def analyze_pacing(self, beats: list[Beat]) -> list[Beat]:
        """Analyze and tag beats with pacing recommendations.

        Adds pacing metadata to each beat:
        - ideal_cut_style: 'rapid', 'standard', or 'hold'
        - visual_duration_multiplier: How much to adjust clip duration

        Args:
            beats: List of beats to analyze

        Returns:
            Same list of beats with pacing metadata added
        """
        logger.info(f"Analyzing pacing for {len(beats)} beats")

        for i, beat in enumerate(beats):
            # Determine cut style based on beat characteristics
            cut_style = self._determine_cut_style(beat, beats, i)
            duration_multiplier = self._get_duration_multiplier(cut_style)

            # Store as beat attributes (extend the beat object)
            beat.ideal_cut_style = cut_style  # type: ignore
            beat.visual_duration_multiplier = duration_multiplier  # type: ignore

            logger.debug(
                f"Beat {i} ({beat.beat_type}): {cut_style} cut "
                f"(duration × {duration_multiplier:.2f})"
            )

        return beats

    def _determine_cut_style(
        self, beat: Beat, all_beats: list[Beat], beat_index: int
    ) -> CutStyle:
        """Determine optimal cut style for a beat.

        Args:
            beat: The beat to analyze
            all_beats: All beats for context
            beat_index: Index of current beat

        Returns:
            Cut style: 'rapid', 'standard', or 'hold'
        """
        # RULE 1: Rapid-fire for short examples/lists
        if beat.beat_type == BeatType.EXAMPLE and beat.duration < 3.0:
            return "rapid"

        # RULE 2: Hold for punchlines (let the joke land)
        if beat.beat_type == BeatType.PUNCHLINE:
            return "hold"

        # RULE 3: Energy transitions
        if beat_index > 0:
            prev_beat = all_beats[beat_index - 1]

            # High energy → low energy = slow down (dramatic pause)
            if (
                prev_beat.energy_level == "high"
                and beat.energy_level in ["low", "medium"]
            ):
                return "hold"

            # Low energy → high energy = speed up (build momentum)
            if (
                prev_beat.energy_level in ["low", "medium"]
                and beat.energy_level == "high"
            ):
                return "rapid"

        # RULE 4: Very short beats should be rapid
        if beat.duration < 2.0:
            return "rapid"

        # RULE 5: Very long beats should be held (important points)
        if beat.duration > 8.0:
            return "hold"

        # Default: standard pacing
        return "standard"

    def _get_duration_multiplier(self, cut_style: CutStyle) -> float:
        """Get duration multiplier for a cut style.

        Args:
            cut_style: The cut style

        Returns:
            Multiplier to apply to clip duration
        """
        if cut_style == "rapid":
            return 0.8  # 20% shorter (quick cuts)
        elif cut_style == "hold":
            return 1.2  # 20% longer (let it breathe)
        else:  # standard
            return 1.0  # No change

    def get_recommended_duration(self, beat: Beat) -> float:
        """Get recommended visual duration for a beat.

        Uses the beat's pacing analysis to calculate optimal duration.

        Args:
            beat: Beat with pacing metadata

        Returns:
            Recommended duration in seconds
        """
        # Get multiplier (default to 1.0 if not set)
        multiplier = getattr(beat, "visual_duration_multiplier", 1.0)

        # Apply to beat duration
        recommended = beat.duration * multiplier

        # Ensure minimum duration (at least 1 second)
        return max(1.0, recommended)

    def should_loop_clip(self, beat: Beat, clip_duration: float) -> bool:
        """Determine if a clip should be looped to match beat duration.

        Args:
            beat: The beat
            clip_duration: Duration of the video clip

        Returns:
            True if clip should be looped
        """
        recommended_duration = self.get_recommended_duration(beat)

        # Loop if clip is shorter than recommended duration
        # But not if it's a very short beat (< 2s)
        if beat.duration < 2.0:
            return False

        # Loop if clip is at least 30% shorter than needed
        if clip_duration < recommended_duration * 0.7:
            return True

        return False

    def analyze_overall_pacing(self, beats: list[Beat]) -> dict[str, float | int]:
        """Analyze overall pacing statistics for all beats.

        Args:
            beats: All beats to analyze

        Returns:
            Dictionary with pacing statistics:
            - rapid_count: Number of rapid cuts
            - standard_count: Number of standard cuts
            - hold_count: Number of holds
            - avg_rapid_duration: Average duration of rapid beats
            - avg_hold_duration: Average duration of hold beats
            - pacing_variety: 0-1 score of pacing variety
        """
        rapid_beats = [b for b in beats if getattr(b, "ideal_cut_style", None) == "rapid"]
        standard_beats = [b for b in beats if getattr(b, "ideal_cut_style", None) == "standard"]
        hold_beats = [b for b in beats if getattr(b, "ideal_cut_style", None) == "hold"]

        stats = {
            "rapid_count": len(rapid_beats),
            "standard_count": len(standard_beats),
            "hold_count": len(hold_beats),
            "avg_rapid_duration": (
                sum(b.duration for b in rapid_beats) / len(rapid_beats)
                if rapid_beats
                else 0.0
            ),
            "avg_hold_duration": (
                sum(b.duration for b in hold_beats) / len(hold_beats)
                if hold_beats
                else 0.0
            ),
            "pacing_variety": self._calculate_pacing_variety(beats),
        }

        logger.info(
            f"Pacing stats: {stats['rapid_count']} rapid, "
            f"{stats['standard_count']} standard, "
            f"{stats['hold_count']} hold "
            f"(variety: {stats['pacing_variety']:.2f})"
        )

        return stats

    def _calculate_pacing_variety(self, beats: list[Beat]) -> float:
        """Calculate pacing variety score (0-1).

        Good videos have varied pacing (mix of rapid, standard, hold).

        Args:
            beats: All beats

        Returns:
            Variety score from 0-1 where 1 = maximum variety
        """
        if len(beats) < 2:
            return 0.0

        # Count transitions between different cut styles
        transitions = 0

        for i in range(len(beats) - 1):
            current_style = getattr(beats[i], "ideal_cut_style", "standard")
            next_style = getattr(beats[i + 1], "ideal_cut_style", "standard")

            if current_style != next_style:
                transitions += 1

        # Normalize by number of possible transitions
        max_transitions = len(beats) - 1
        variety = transitions / max_transitions if max_transitions > 0 else 0.0

        return variety
