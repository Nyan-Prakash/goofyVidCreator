"""Audio analysis for comedic timing detection.

This module analyzes audio files to detect timing cues for comedy:
- Silence/pauses (setup -> punchline transitions)
- Energy peaks (emphasis, punchlines)
- Tempo changes (pacing variations)
"""

import logging
from pathlib import Path

import librosa
import numpy as np
from pydub import AudioSegment
from pydub.silence import detect_silence

from vo2viz.models.beats import Beat
from typing import Optional, Union

logger = logging.getLogger(__name__)


class AudioTimingAnalyzer:
    """Analyze audio for comedic timing cues using librosa and pydub."""

    def __init__(self, audio_path: Union[str, Path]):
        """Initialize with audio file.

        Args:
            audio_path: Path to audio file (mp3, wav, etc.)
        """
        self.audio_path = Path(audio_path)
        if not self.audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        # Load audio with librosa (for advanced analysis)
        logger.info(f"Loading audio: {self.audio_path}")
        self.y, self.sr = librosa.load(str(audio_path), sr=22050)

        # Load audio with pydub (for silence detection)
        self.audio = AudioSegment.from_file(str(audio_path))

        logger.info(
            f"Audio loaded: {len(self.y)/self.sr:.2f}s @ {self.sr}Hz, "
            f"{len(self.audio)}ms via pydub"
        )

    def detect_silence_beats(
        self, min_silence_len: int = 300, silence_thresh_offset: int = 16
    ) -> list[tuple[float, float]]:
        """Detect silence/pauses for comedic timing.

        Pauses indicate:
        - Setup -> punchline transitions
        - Dramatic moments
        - Natural beat boundaries

        Args:
            min_silence_len: Minimum silence duration in ms (default 300ms)
            silence_thresh_offset: dB below average to consider silence (default 16)

        Returns:
            List of (start_sec, end_sec) tuples for each silence period
        """
        logger.debug(
            f"Detecting silences (min_len={min_silence_len}ms, "
            f"thresh_offset={silence_thresh_offset}dB)"
        )

        silence_ranges = detect_silence(
            self.audio,
            min_silence_len=min_silence_len,
            silence_thresh=self.audio.dBFS - silence_thresh_offset,
        )

        # Convert ms to seconds
        silences = [(s / 1000, e / 1000) for s, e in silence_ranges]

        logger.debug(f"Found {len(silences)} silence periods")
        return silences

    def detect_energy_peaks(
        self, hop_length: int = 512
    ) -> list[tuple[float, str]]:
        """Detect volume/energy spikes that indicate emphasis or punchlines.

        Args:
            hop_length: Number of samples between frames (default 512)

        Returns:
            List of (timestamp, intensity) tuples
            where intensity = 'low', 'medium', 'high', 'explosive'
        """
        logger.debug("Detecting energy peaks")

        # Calculate RMS energy
        rms = librosa.feature.rms(y=self.y, hop_length=hop_length)[0]

        # Convert to dB
        rms_db = librosa.amplitude_to_db(rms, ref=np.max(rms))

        # Convert frame indices to time
        times = librosa.frames_to_time(
            np.arange(len(rms)), sr=self.sr, hop_length=hop_length
        )

        # Calculate statistical thresholds
        mean_energy = float(np.mean(rms_db))
        std_energy = float(np.std(rms_db))

        # Find peaks based on energy levels
        peaks: list[tuple[float, str]] = []

        for i, (t, energy) in enumerate(zip(times, rms_db)):
            # Only consider peaks (local maxima)
            if i > 0 and i < len(rms_db) - 1:
                if rms_db[i] <= rms_db[i - 1] or rms_db[i] <= rms_db[i + 1]:
                    continue

            # Classify by intensity
            if energy > mean_energy + 2 * std_energy:
                peaks.append((float(t), "explosive"))
            elif energy > mean_energy + std_energy:
                peaks.append((float(t), "high"))
            elif energy > mean_energy + 0.5 * std_energy:
                peaks.append((float(t), "medium"))

        logger.debug(
            f"Found {len(peaks)} energy peaks "
            f"(mean={mean_energy:.1f}dB, std={std_energy:.1f}dB)"
        )
        return peaks

    def detect_tempo_changes(
        self, window_size: int = 5
    ) -> list[tuple[float, float]]:
        """Detect rhythm/tempo changes for pacing analysis.

        Tempo changes indicate:
        - Topic transitions
        - Build-up moments
        - Rapid-fire sections

        Args:
            window_size: Number of beats to analyze per window (default 5)

        Returns:
            List of (timestamp, tempo_variance) tuples
        """
        logger.debug("Detecting tempo changes")

        # Beat tracking
        try:
            tempo, beat_frames = librosa.beat.beat_track(y=self.y, sr=self.sr)
            beat_times = librosa.frames_to_time(beat_frames, sr=self.sr)

            logger.debug(f"Detected tempo: {tempo:.1f} BPM, {len(beat_times)} beats")
        except Exception as e:
            logger.warning(f"Beat tracking failed: {e}")
            return []

        if len(beat_times) < window_size:
            logger.warning(f"Not enough beats for tempo analysis ({len(beat_times)})")
            return []

        # Calculate tempo variation in windows
        tempo_changes: list[tuple[float, float]] = []

        for i in range(len(beat_times) - window_size):
            window_beats = beat_times[i: i + window_size]
            intervals = np.diff(window_beats)
            tempo_var = float(np.std(intervals))

            # Only report significant variations (>0.15s std dev)
            if tempo_var > 0.15:
                tempo_changes.append((float(beat_times[i]), tempo_var))

        logger.debug(f"Found {len(tempo_changes)} tempo changes")
        return tempo_changes

    def analyze_punchline_timing(
        self, beat: Beat, prev_beat: Optional[Beat] = None
    ) -> dict[str, float | bool]:
        """Analyze if a beat should be a punchline based on audio cues.

        Args:
            beat: The beat to analyze
            prev_beat: Previous beat (for context)

        Returns:
            Dictionary with timing analysis:
            - has_pause_before: Silence before beat indicates setup
            - has_energy_spike: Volume spike during beat indicates emphasis
            - silence_after: Duration of pause after beat (for laugh wait)
            - timing_confidence: 0-1 score of punchline likelihood
        """
        beat_start = beat.start
        beat_end = beat.end

        logger.debug(f"Analyzing punchline timing for beat {beat_start:.2f}-{beat_end:.2f}s")

        # Check for silence before (within 0.5s window)
        silences = self.detect_silence_beats()
        has_pause_before = any(
            s_end >= beat_start - 0.5 and s_end <= beat_start + 0.2
            for s_start, s_end in silences
        )

        # Check for energy spike during beat
        peaks = self.detect_energy_peaks()
        has_energy_spike = any(
            beat_start <= peak_time <= beat_end and intensity in ["high", "explosive"]
            for peak_time, intensity in peaks
        )

        # Check for silence after (within 0.5s window)
        silence_after = 0.0
        for s_start, s_end in silences:
            if s_start >= beat_end - 0.2 and s_start <= beat_end + 0.5:
                silence_after = s_end - s_start
                break

        # Calculate confidence score
        confidence = 0.0
        if has_pause_before:
            confidence += 0.35
        if has_energy_spike:
            confidence += 0.40
        if silence_after > 0.3:
            confidence += 0.25

        confidence = min(1.0, confidence)

        logger.debug(
            f"Timing analysis: pause_before={has_pause_before}, "
            f"energy_spike={has_energy_spike}, "
            f"silence_after={silence_after:.2f}s, "
            f"confidence={confidence:.2f}"
        )

        return {
            "has_pause_before": has_pause_before,
            "has_energy_spike": has_energy_spike,
            "silence_after": silence_after,
            "timing_confidence": confidence,
        }

    def find_natural_beat_boundary(
        self, target_time: float, window: float = 0.5
    ) -> Optional[float]:
        """Find the nearest silence end near a target time for beat boundaries.

        Args:
            target_time: Desired beat boundary time in seconds
            window: Search window in seconds (default 0.5s)

        Returns:
            Closest silence end time, or None if no silence found
        """
        silences = self.detect_silence_beats()

        if not silences:
            return None

        # Find closest silence end within window
        candidates = [
            s_end
            for s_start, s_end in silences
            if abs(s_end - target_time) <= window
        ]

        if not candidates:
            return None

        # Return closest
        closest = min(candidates, key=lambda s: abs(s - target_time))
        return closest

    def get_energy_level(self, start_time: float, end_time: float) -> str:
        """Get average energy level for a time range.

        Args:
            start_time: Start of range in seconds
            end_time: End of range in seconds

        Returns:
            Energy level: 'low', 'medium', 'high', or 'explosive'
        """
        # Calculate RMS energy
        rms = librosa.feature.rms(y=self.y, hop_length=512)[0]
        rms_db = librosa.amplitude_to_db(rms, ref=np.max(rms))

        # Convert time range to frame indices
        start_frame = int(librosa.time_to_frames(start_time, sr=self.sr, hop_length=512))
        end_frame = int(librosa.time_to_frames(end_time, sr=self.sr, hop_length=512))

        # Clamp to valid range
        start_frame = max(0, min(start_frame, len(rms_db) - 1))
        end_frame = max(start_frame, min(end_frame, len(rms_db)))

        if start_frame >= end_frame:
            return "low"

        # Get average energy in range
        avg_energy = float(np.mean(rms_db[start_frame:end_frame]))

        # Calculate thresholds
        mean_energy = float(np.mean(rms_db))
        std_energy = float(np.std(rms_db))

        # Classify
        if avg_energy > mean_energy + 2 * std_energy:
            return "explosive"
        elif avg_energy > mean_energy + std_energy:
            return "high"
        elif avg_energy > mean_energy:
            return "medium"
        else:
            return "low"
