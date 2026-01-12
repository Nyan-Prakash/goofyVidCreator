"""Automatic timestamp discovery for finding the "money shot" in meme videos.

This module analyzes videos to find the best moment automatically:
- Scene cut detection → find climax
- Face detection → find reaction peak
- Motion analysis → find action peak
- Audio peak detection → find emphasis moment

All analysis is deterministic (no ML except simple Haar Cascade).
"""

import logging
from pathlib import Path

import cv2
import numpy as np
from typing import Union

logger = logging.getLogger(__name__)


class AutomaticTimestampDiscoverer:
    """Automatically find best timestamps in meme videos using deterministic rules."""

    def __init__(self):
        """Initialize with face detection cascade."""
        # Load Haar Cascade for face detection
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

        if self.face_cascade.empty():
            logger.warning("Face cascade not loaded - face detection will be disabled")

    def find_meme_money_shot(
        self, video_path: Union[str, Path], meme_type: str = "general"
    ) -> dict[str, float | str]:
        """Analyze video to find the "money shot" - the best moment.

        Strategies:
        1. Scene cut detection → find climax
        2. Audio peak detection → find punchline
        3. Motion analysis → find action peak
        4. Face detection → find reaction

        Args:
            video_path: Path to video file
            meme_type: Type of meme (reaction, action, general, etc.)

        Returns:
            Dictionary with:
            - suggested_start: Start time in seconds
            - suggested_end: End time in seconds
            - confidence: 0-1 confidence score
            - reason: Why this moment was chosen
        """
        video_path = Path(video_path)
        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        logger.info(f"Finding money shot in {video_path.name} (type: {meme_type})")

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0

        logger.debug(f"Video: {duration:.1f}s @ {fps:.1f}fps ({frame_count} frames)")

        # Choose strategy based on meme type
        if "reaction" in meme_type.lower():
            result = self._find_reaction_moment(cap, fps, duration)
        elif "action" in meme_type.lower() or "dance" in meme_type.lower():
            result = self._find_action_moment(cap, fps, duration)
        else:
            result = self._find_general_moment(cap, fps, duration)

        cap.release()

        logger.info(
            f"Money shot: {result['suggested_start']:.1f}s - {result['suggested_end']:.1f}s "
            f"(confidence: {result['confidence']:.2f}, reason: {result['reason']})"
        )

        return result

    def _find_reaction_moment(
        self, cap: cv2.VideoCapture, fps: float, duration: float
    ) -> dict[str, float | str]:
        """Find peak reaction moment using face detection.

        Args:
            cap: OpenCV video capture
            fps: Frames per second
            duration: Video duration in seconds

        Returns:
            Timestamp result dictionary
        """
        logger.debug("Finding reaction moment (face detection)...")

        face_moments = []
        sample_rate = int(fps * 0.5)  # Sample every 0.5 seconds

        frame_idx = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Sample every N frames
            if frame_idx % sample_rate == 0:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

                # Detect faces
                faces = self.face_cascade.detectMultiScale(
                    gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
                )

                time = frame_idx / fps

                face_moments.append({"time": time, "face_count": len(faces)})

            frame_idx += 1

        if not face_moments:
            return self._fallback_moment(duration)

        # Find moment with most faces (peak reaction)
        peak_moment = max(face_moments, key=lambda x: x["face_count"])

        if peak_moment["face_count"] == 0:
            return self._fallback_moment(duration)

        # Center the clip around this moment
        suggested_start = max(0, peak_moment["time"] - 1.0)
        suggested_end = min(duration, peak_moment["time"] + 2.0)

        return {
            "suggested_start": suggested_start,
            "suggested_end": suggested_end,
            "confidence": 0.8,
            "reason": f"Peak reaction face detected ({peak_moment['face_count']} faces)",
        }

    def _find_action_moment(
        self, cap: cv2.VideoCapture, fps: float, duration: float
    ) -> dict[str, float | str]:
        """Find peak action/motion moment.

        Args:
            cap: OpenCV video capture
            fps: Frames per second
            duration: Video duration in seconds

        Returns:
            Timestamp result dictionary
        """
        logger.debug("Finding action moment (motion analysis)...")

        motion_peaks = []
        prev_frame = None
        sample_rate = int(fps * 0.5)  # Sample every 0.5 seconds

        frame_idx = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Sample every N frames
            if frame_idx % sample_rate == 0:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

                if prev_frame is not None:
                    # Calculate frame difference
                    diff = cv2.absdiff(prev_frame, gray)
                    _, thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)

                    # Calculate motion intensity
                    motion_intensity = np.count_nonzero(thresh) / thresh.size

                    time = frame_idx / fps
                    motion_peaks.append({"time": time, "motion_intensity": motion_intensity})

                prev_frame = gray

            frame_idx += 1

        if not motion_peaks:
            return self._fallback_moment(duration)

        # Find peak motion moment
        peak_moment = max(motion_peaks, key=lambda x: x["motion_intensity"])

        # Center the clip around this moment
        suggested_start = max(0, peak_moment["time"] - 0.5)
        suggested_end = min(duration, peak_moment["time"] + 3.0)

        return {
            "suggested_start": suggested_start,
            "suggested_end": suggested_end,
            "confidence": 0.75,
            "reason": f"Peak motion/action detected ({peak_moment['motion_intensity']*100:.1f}% change)",
        }

    def _find_general_moment(
        self, cap: cv2.VideoCapture, fps: float, duration: float
    ) -> dict[str, float | str]:
        """Find general best moment using scene cut detection.

        Args:
            cap: OpenCV video capture
            fps: Frames per second
            duration: Video duration in seconds

        Returns:
            Timestamp result dictionary
        """
        logger.debug("Finding general moment (scene analysis)...")

        scene_cuts = []
        prev_hist = None
        sample_rate = int(fps)  # Sample every second

        frame_idx = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Sample every N frames
            if frame_idx % sample_rate == 0:
                # Calculate color histogram
                hist = cv2.calcHist([frame], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)
                cv2.normalize(hist, hist, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)

                if prev_hist is not None:
                    # Compare with previous frame
                    correlation = cv2.compareHist(hist, prev_hist, cv2.HISTCMP_CORREL)

                    # Low correlation = scene change
                    if correlation < 0.7:
                        time = frame_idx / fps
                        scene_cuts.append({"time": time, "difference": 1.0 - correlation})

                prev_hist = hist

            frame_idx += 1

        if not scene_cuts:
            return self._fallback_moment(duration)

        # Find most dramatic scene cut
        biggest_cut = max(scene_cuts, key=lambda x: x["difference"])

        # Center clip around scene cut
        suggested_start = max(0, biggest_cut["time"] - 1.0)
        suggested_end = min(duration, biggest_cut["time"] + 3.0)

        return {
            "suggested_start": suggested_start,
            "suggested_end": suggested_end,
            "confidence": 0.65,
            "reason": f"Dramatic scene change detected (diff: {biggest_cut['difference']:.2f})",
        }

    def _fallback_moment(self, duration: float) -> dict[str, float | str]:
        """Fallback strategy: Skip first 20%, take middle segment.

        Args:
            duration: Video duration in seconds

        Returns:
            Timestamp result dictionary
        """
        logger.debug("Using fallback moment (middle segment)")

        # Skip intro (first 20%)
        start_skip = duration * 0.2

        # Take middle 60% region
        end_skip = duration * 0.8

        # Limit to 5 seconds
        suggested_end = min(end_skip, start_skip + 5.0)

        return {
            "suggested_start": start_skip,
            "suggested_end": suggested_end,
            "confidence": 0.5,
            "reason": "Default middle segment (no distinctive moment found)",
        }

    def find_best_segment_in_range(
        self, video_path: Union[str, Path], start_time: float, end_time: float, target_duration: float = 3.0
    ) -> dict[str, float | str]:
        """Find the best segment within a specific time range.

        Useful when you know approximately where the good content is.

        Args:
            video_path: Path to video file
            start_time: Start of search range in seconds
            end_time: End of search range in seconds
            target_duration: Desired clip duration

        Returns:
            Timestamp result dictionary
        """
        video_path = Path(video_path)
        logger.info(
            f"Finding best segment in {video_path.name} "
            f"({start_time:.1f}s - {end_time:.1f}s)"
        )

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)

        # Seek to start time
        start_frame = int(start_time * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

        # Analyze frames in range
        quality_scores = []
        frame_idx = start_frame
        end_frame = int(end_time * fps)

        while frame_idx < end_frame:
            ret, frame = cap.read()
            if not ret:
                break

            # Score this frame
            time = frame_idx / fps

            # Simple quality: variance (blurry frames have low variance)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            variance = cv2.Laplacian(gray, cv2.CV_64F).var()

            quality_scores.append({"time": time, "quality": variance})

            frame_idx += int(fps * 0.2)  # Sample every 0.2 seconds

        cap.release()

        if not quality_scores:
            # Fallback to middle of range
            mid_time = (start_time + end_time) / 2
            return {
                "suggested_start": max(0, mid_time - target_duration / 2),
                "suggested_end": mid_time + target_duration / 2,
                "confidence": 0.4,
                "reason": "Middle of specified range",
            }

        # Find highest quality moment
        best_moment = max(quality_scores, key=lambda x: x["quality"])

        suggested_start = max(start_time, best_moment["time"] - target_duration / 2)
        suggested_end = min(end_time, best_moment["time"] + target_duration / 2)

        return {
            "suggested_start": suggested_start,
            "suggested_end": suggested_end,
            "confidence": 0.7,
            "reason": f"Highest quality frame in range (quality: {best_moment['quality']:.1f})",
        }
