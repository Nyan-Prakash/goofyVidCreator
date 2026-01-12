"""Visual quality analysis for video clip selection.

This module analyzes video clips to detect quality issues and reject bad clips:
- Text density (reject lyric videos)
- Motion/action (reject static images)
- Face detection (prioritize reaction clips)
- Color variance (detect visual variety)
- Scene cuts (measure production quality)

All analysis is deterministic (no ML models except simple Haar Cascade).
"""

import logging
from pathlib import Path

import cv2
import numpy as np
from typing import Union

logger = logging.getLogger(__name__)


class VisualQualityAnalyzer:
    """Analyze video visual quality without heavy ML models."""

    def __init__(self):
        """Initialize analyzer with face detection cascade."""
        # Load Haar Cascade for face detection (lightweight, no ML needed)
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

        if self.face_cascade.empty():
            logger.warning("Face cascade not loaded - face detection will be disabled")

    def sample_frames(
        self, video_path: Union[str, Path], num_samples: int = 10
    ) -> list[np.ndarray]:
        """Extract evenly-spaced frames from video for analysis.

        Args:
            video_path: Path to video file
            num_samples: Number of frames to extract (default 10)

        Returns:
            List of frame arrays (BGR format)
        """
        video_path = Path(video_path)
        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {video_path}")

        # Get video properties
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        duration = total_frames / fps if fps > 0 else 0

        logger.debug(
            f"Sampling {num_samples} frames from {video_path.name} "
            f"({total_frames} frames, {duration:.1f}s)"
        )

        # Calculate frame indices to sample (evenly spaced)
        if total_frames <= num_samples:
            frame_indices = list(range(total_frames))
        else:
            step = total_frames // num_samples
            frame_indices = [i * step for i in range(num_samples)]

        # Extract frames
        frames = []
        for idx in frame_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret, frame = cap.read()
            if ret:
                frames.append(frame)

        cap.release()

        logger.debug(f"Extracted {len(frames)} frames")
        return frames

    def detect_text_density(self, frames: list[np.ndarray]) -> float:
        """Detect text density to reject lyric videos.

        Uses edge detection and contour analysis (no OCR needed for density).
        Text-heavy frames have many small, rectangular contours.

        Args:
            frames: List of video frames

        Returns:
            Score from 0-1 where 1 = no text, 0 = all text
        """
        if not frames:
            return 0.5

        text_scores = []

        for frame in frames:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # Apply edge detection
            edges = cv2.Canny(gray, 50, 150)

            # Find contours
            contours, _ = cv2.findContours(
                edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )

            # Count small rectangular contours (likely text)
            h, w = frame.shape[:2]
            min_area = (h * w) * 0.0001  # At least 0.01% of frame
            max_area = (h * w) * 0.01  # At most 1% of frame

            text_contours = 0
            for contour in contours:
                area = cv2.contourArea(contour)
                if min_area < area < max_area:
                    # Check if roughly rectangular
                    perimeter = cv2.arcLength(contour, True)
                    approx = cv2.approxPolyDP(contour, 0.04 * perimeter, True)
                    if len(approx) >= 4:  # Rectangular-ish
                        text_contours += 1

            # High text contour count = text-heavy
            # Normalize by frame size
            density = min(1.0, text_contours / 100)  # Cap at 100 contours
            text_scores.append(1.0 - density)  # Invert: 1 = no text

        avg_score = float(np.mean(text_scores))
        logger.debug(f"Text density score: {avg_score:.2f} (1=no text, 0=all text)")
        return avg_score

    def detect_motion(self, frames: list[np.ndarray]) -> float:
        """Detect motion/action to reject static images.

        Uses frame differencing to measure movement.

        Args:
            frames: List of video frames

        Returns:
            Score from 0-1 where 1 = high motion, 0 = static
        """
        if len(frames) < 2:
            return 0.0

        motion_scores = []

        for i in range(len(frames) - 1):
            frame1 = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
            frame2 = cv2.cvtColor(frames[i + 1], cv2.COLOR_BGR2GRAY)

            # Calculate absolute difference
            diff = cv2.absdiff(frame1, frame2)

            # Threshold to get significant changes
            _, thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)

            # Calculate percentage of changed pixels
            changed_pixels = np.count_nonzero(thresh)
            total_pixels = thresh.size
            motion_pct = changed_pixels / total_pixels

            motion_scores.append(motion_pct)

        avg_motion = float(np.mean(motion_scores))

        # Normalize to 0-1 scale (5% change = moderate motion)
        normalized = min(1.0, avg_motion / 0.05)

        logger.debug(f"Motion score: {normalized:.2f} (avg change: {avg_motion*100:.1f}%)")
        return normalized

    def detect_faces(self, frames: list[np.ndarray]) -> int:
        """Detect faces to prioritize reaction clips.

        Args:
            frames: List of video frames

        Returns:
            Average number of faces detected per frame
        """
        if not frames or self.face_cascade.empty():
            return 0

        face_counts = []

        for frame in frames:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # Detect faces
            faces = self.face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
            )

            face_counts.append(len(faces))

        avg_faces = int(np.mean(face_counts))
        logger.debug(f"Average faces per frame: {avg_faces:.1f}")
        return avg_faces

    def detect_color_variance(self, frames: list[np.ndarray]) -> float:
        """Detect color variance to measure visual variety.

        Args:
            frames: List of video frames

        Returns:
            Score from 0-1 where 1 = high variance, 0 = boring/monotone
        """
        if not frames:
            return 0.0

        variances = []

        for frame in frames:
            # Calculate color histogram
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            # Calculate std dev across channels
            h_std = float(np.std(hsv[:, :, 0]))  # Hue
            s_std = float(np.std(hsv[:, :, 1]))  # Saturation
            v_std = float(np.std(hsv[:, :, 2]))  # Value

            # Combined variance
            variance = (h_std + s_std + v_std) / 3
            variances.append(variance)

        avg_variance = float(np.mean(variances))

        # Normalize (typical range 0-50, good videos > 20)
        normalized = min(1.0, avg_variance / 30)

        logger.debug(f"Color variance: {normalized:.2f} (avg std: {avg_variance:.1f})")
        return normalized

    def detect_scene_cuts(self, frames: list[np.ndarray], threshold: float = 0.3) -> int:
        """Detect scene cuts to measure production quality.

        More cuts = better editing quality.

        Args:
            frames: List of video frames
            threshold: Difference threshold for scene cut (default 0.3)

        Returns:
            Number of scene cuts detected
        """
        if len(frames) < 2:
            return 0

        cuts = 0

        for i in range(len(frames) - 1):
            # Compare histograms
            hist1 = cv2.calcHist([frames[i]], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)
            hist2 = cv2.calcHist([frames[i + 1]], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)

            # Normalize
            cv2.normalize(hist1, hist1, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)
            cv2.normalize(hist2, hist2, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)

            # Compare using correlation
            correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)

            # Low correlation = scene change
            if correlation < (1.0 - threshold):
                cuts += 1

        logger.debug(f"Scene cuts detected: {cuts}")
        return cuts

    def score_video_quality(
        self, video_path: Union[str, Path], num_samples: int = 10
    ) -> dict[str, float | int]:
        """Comprehensive video quality scoring.

        Args:
            video_path: Path to video file
            num_samples: Number of frames to sample (default 10)

        Returns:
            Dictionary with quality metrics:
            - text_density_score: 0-1 (1 = no text, 0 = all text)
            - motion_score: 0-1 (1 = high motion, 0 = static)
            - face_count: int (average faces per frame)
            - visual_variety: 0-1 (1 = high variety, 0 = boring)
            - scene_cuts: int (number of scene changes)
            - overall_score: 0-1 (weighted combination)
        """
        logger.info(f"Analyzing video quality: {video_path}")

        try:
            # Sample frames
            frames = self.sample_frames(video_path, num_samples)

            if not frames:
                logger.warning("No frames extracted - returning default scores")
                return {
                    "text_density_score": 0.5,
                    "motion_score": 0.0,
                    "face_count": 0,
                    "visual_variety": 0.0,
                    "scene_cuts": 0,
                    "overall_score": 0.2,
                }

            # Analyze
            text_score = self.detect_text_density(frames)
            motion = self.detect_motion(frames)
            faces = self.detect_faces(frames)
            variety = self.detect_color_variance(frames)
            cuts = self.detect_scene_cuts(frames)

            # Calculate overall score (weighted)
            overall = (
                text_score * 0.30  # Avoid lyric videos (highest weight)
                + motion * 0.25  # Prefer action
                + variety * 0.20  # Visual interest
                + min(1.0, cuts / 3) * 0.15  # Some editing
                + min(1.0, faces / 2) * 0.10  # Reactions are good
            )

            metrics = {
                "text_density_score": text_score,
                "motion_score": motion,
                "face_count": faces,
                "visual_variety": variety,
                "scene_cuts": cuts,
                "overall_score": overall,
            }

            logger.info(f"Visual quality score: {overall:.2f}")
            return metrics

        except Exception as e:
            logger.error(f"Error analyzing video: {e}")
            return {
                "text_density_score": 0.5,
                "motion_score": 0.0,
                "face_count": 0,
                "visual_variety": 0.0,
                "scene_cuts": 0,
                "overall_score": 0.2,
            }

    def quick_score(self, video_path: Union[str, Path]) -> dict[str, float | int]:
        """Quick scoring with fewer samples (for fast pipeline).

        Args:
            video_path: Path to video file

        Returns:
            Same as score_video_quality but with only 5 samples
        """
        return self.score_video_quality(video_path, num_samples=5)
