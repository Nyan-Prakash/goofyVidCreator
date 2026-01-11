"""Video editing and composition using MoviePy."""

import logging
from pathlib import Path
from typing import Any

from moviepy import (
    AudioFileClip,
    CompositeVideoClip,
    VideoFileClip,
    concatenate_videoclips,
)

logger = logging.getLogger(__name__)


class VideoClip:
    """Represents a video clip segment."""

    def __init__(
        self,
        video_path: Path,
        start_time: float,
        end_time: float,
        duration: float,
        timestamp_hint: float | None = None,
    ):
        """Initialize a video clip.
        
        Args:
            video_path: Path to the video file
            start_time: Start time in the final video (seconds)
            end_time: End time in the final video (seconds)
            duration: Duration of the clip (seconds)
            timestamp_hint: Suggested timestamp in the source video to extract from
        """
        self.video_path = video_path
        self.start_time = start_time
        self.end_time = end_time
        self.duration = duration
        self.timestamp_hint = timestamp_hint


def extract_clip_segment(
    video_path: Path,
    duration: float,
    timestamp_hint: float | None = None,
    target_resolution: tuple[int, int] = (1920, 1080),
) -> VideoFileClip:
    """Extract a segment from a video file.
    
    Args:
        video_path: Path to the video file
        duration: Duration of the clip to extract
        timestamp_hint: Preferred starting timestamp (None = start from beginning)
        target_resolution: Target resolution (width, height)
        
    Returns:
        VideoFileClip object
    """
    try:
        video = VideoFileClip(str(video_path))
        
        # Determine start time
        if timestamp_hint is not None and timestamp_hint < video.duration - duration:
            start = timestamp_hint
        else:
            # Start from the middle if no hint or hint is invalid
            start = max(0, (video.duration - duration) / 2)
        
        # Extract the segment using MoviePy 2.x API
        end = min(start + duration, video.duration)
        clip = video.subclipped(start, end)
        
        # Resize to target resolution (MoviePy 2.x takes tuple directly)
        target_width, target_height = target_resolution
        clip = clip.resized((target_width, target_height))
        
        # If the clip is shorter than requested, loop it
        if clip.duration < duration:
            logger.warning(f"Clip from {video_path} is shorter than requested. Duration: {clip.duration}s")
        
        return clip
        
    except Exception as e:
        logger.error(f"Failed to extract clip from {video_path}: {e}")
        raise


def create_final_video(
    audio_path: Path,
    storyboard_data: dict[str, Any],
    downloaded_videos: dict[str, Path],
    output_path: Path,
    target_resolution: tuple[int, int] = (1920, 1080),
    fps: int = 30,
) -> Path:
    """Create the final video by compositing clips according to the storyboard.
    
    Args:
        audio_path: Path to the voiceover audio file
        storyboard_data: Parsed storyboard.json data
        downloaded_videos: Dictionary mapping video_id to local file path
        output_path: Path for the output video file
        target_resolution: Target resolution (width, height)
        fps: Frames per second for output video
        
    Returns:
        Path to the created video file
    """
    logger.info("Creating final video composition")
    
    beats = storyboard_data.get("beats", [])
    if not beats:
        raise ValueError("No beats found in storyboard")
    
    # Collect all video clips in timeline order
    video_clips: list[VideoFileClip] = []
    
    for beat in beats:
        start_time = beat.get("start")
        end_time = beat.get("end")
        duration = end_time - start_time
        
        candidates = beat.get("candidates", [])
        if not candidates:
            logger.warning(f"No candidates for beat {beat.get('beat_id')}, skipping")
            continue
        
        # Use the top-ranked candidate
        top_candidate = candidates[0]
        video_id = top_candidate.get("video_id")
        
        if video_id not in downloaded_videos:
            logger.warning(f"Video {video_id} not downloaded, skipping beat {beat.get('beat_id')}")
            continue
        
        video_path = downloaded_videos[video_id]
        
        # Get timestamp hint if available
        timestamp_hint = None
        timestamp_hints = top_candidate.get("timestamp_hints", [])
        if timestamp_hints:
            # Use the first timestamp hint
            timestamp_hint = timestamp_hints[0].get("timestamp")
        
        # Extract the clip
        try:
            clip = extract_clip_segment(
                video_path,
                duration,
                timestamp_hint,
                target_resolution,
            )
            
            # Set the start time for this clip in the final video
            clip = clip.with_start(start_time)
            video_clips.append(clip)
            
            logger.info(
                f"Added clip for beat {beat.get('beat_id')}: "
                f"{start_time:.2f}s-{end_time:.2f}s from {video_id}"
            )
            
        except Exception as e:
            logger.error(f"Failed to process beat {beat.get('beat_id')}: {e}")
            continue
    
    if not video_clips:
        raise ValueError("No video clips could be created from the storyboard")
    
    # Create composite video
    logger.info(f"Compositing {len(video_clips)} clips")
    final_video = CompositeVideoClip(video_clips)
    
    # Load and attach the audio
    audio = AudioFileClip(str(audio_path))
    final_video = final_video.with_audio(audio)
    final_video = final_video.with_duration(audio.duration)
    
    # Write the final video
    logger.info(f"Writing final video to {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    final_video.write_videofile(
        str(output_path),
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        temp_audiofile="temp-audio.m4a",
        remove_temp=True,
        threads=4,
    )
    
    # Clean up
    for clip in video_clips:
        clip.close()
    audio.close()
    final_video.close()
    
    logger.info(f"Final video created successfully: {output_path}")
    return output_path


def create_video_from_smart_clips(
    audio_path: str | Path,
    clips: list[dict],
    output_path: str | Path,
    target_resolution: tuple[int, int] = (1920, 1080),
    fps: int = 30,
) -> Path:
    """Create final video from smart clip selections.
    
    This is designed to work with the IntelligentVideoPipeline output format.
    
    Args:
        audio_path: Path to the voiceover audio file
        clips: List of clip dicts with keys:
            - video_path: Path to downloaded video
            - start_time: Start time in source video
            - end_time: End time in source video  
            - beat: SmartBeat object with timing info
        output_path: Path for the output video file
        target_resolution: Target resolution (width, height)
        fps: Frames per second for output video
        
    Returns:
        Path to the created video file
    """
    audio_path = Path(audio_path)
    output_path = Path(output_path)
    
    logger.info(f"Creating video from {len(clips)} smart clips")
    
    # Load audio
    audio = AudioFileClip(str(audio_path))
    total_duration = audio.duration
    
    video_clips: list[VideoFileClip] = []
    
    for clip_data in clips:
        video_path = clip_data["video_path"]
        source_start = clip_data.get("start_time", 0)
        source_end = clip_data.get("end_time")
        beat = clip_data["beat"]
        
        # Beat timing in final video
        beat_start = beat.start_time
        beat_end = beat.end_time
        beat_duration = beat_end - beat_start
        
        try:
            video = VideoFileClip(str(video_path))
            
            # Validate timestamps
            if source_start >= video.duration:
                source_start = 0
            
            # Calculate desired clip length
            if source_end is None or source_end <= source_start or source_end > video.duration:
                # Use beat duration as the desired length
                source_end = min(source_start + beat_duration, video.duration)
            
            # Ensure we have at least 0.5 seconds of content
            if source_end - source_start < 0.5:
                source_end = min(source_start + max(beat_duration, 0.5), video.duration)
            
            # Extract the specific segment from source video
            clip = video.subclipped(source_start, source_end)
            
            # Resize to horizontal HD (MoviePy 2.x takes tuple directly)
            target_width, target_height = target_resolution
            clip = clip.resized((target_width, target_height))
            
            # Get the actual clip duration after extraction
            actual_clip_duration = clip.duration
            
            # Adjust duration if needed to match beat
            if actual_clip_duration < beat_duration:
                # Loop the clip if it's too short
                loops_needed = int(beat_duration / actual_clip_duration) + 1
                clip = concatenate_videoclips([clip] * loops_needed)
                # Trim to exact beat duration
                clip = clip.subclipped(0, beat_duration)
            elif actual_clip_duration > beat_duration:
                # Trim to exact beat duration
                clip = clip.subclipped(0, beat_duration)
            
            # Ensure clip has valid duration
            if clip.duration < 0.1:
                logger.warning(f"Clip too short ({clip.duration}s), skipping")
                continue
            
            # Don't set start time - we'll concatenate sequentially
            video_clips.append(clip)
            
            logger.info(f"Added clip at {beat_start:.2f}s-{beat_end:.2f}s from {video_path}")
            
        except Exception as e:
            logger.error(f"Failed to process clip {video_path}: {e}")
            continue
    
    if not video_clips:
        raise ValueError("No video clips could be created")
    
    # Concatenate all clips sequentially with no gaps
    logger.info(f"Concatenating {len(video_clips)} clips sequentially")
    final_video = concatenate_videoclips(video_clips, method="compose")
    
    # Ensure video matches audio duration exactly
    if final_video.duration < total_duration:
        # Extend by looping the last clip
        shortfall = total_duration - final_video.duration
        logger.warning(f"Video {shortfall:.2f}s shorter than audio - looping last clip")
        if video_clips:
            last_clip = video_clips[-1]
            loops_needed = int(shortfall / last_clip.duration) + 1
            extension = concatenate_videoclips([last_clip] * loops_needed)
            extension = extension.subclipped(0, shortfall)
            final_video = concatenate_videoclips([final_video, extension])
    elif final_video.duration > total_duration:
        final_video = final_video.subclipped(0, total_duration)
    
    # Attach audio
    final_video = final_video.with_audio(audio)
    
    # Write output
    logger.info(f"Writing final video to {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    final_video.write_videofile(
        str(output_path),
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        temp_audiofile="temp-audio.m4a",
        remove_temp=True,
        threads=4,
    )
    
    # Clean up
    for clip in video_clips:
        clip.close()
    audio.close()
    final_video.close()
    
    logger.info(f"Final video created: {output_path}")
    return output_path

def create_simple_montage(
    audio_path: Path,
    video_clips: list[Path],
    output_path: Path,
    target_resolution: tuple[int, int] = (1920, 1080),
    fps: int = 30,
) -> Path:
    """Create a simple montage from a list of video files.
    
    This is a simpler alternative that just concatenates clips without precise timing.
    
    Args:
        audio_path: Path to the voiceover audio file
        video_clips: List of paths to video files
        output_path: Path for the output video file
        target_resolution: Target resolution (width, height)
        fps: Frames per second for output video
        
    Returns:
        Path to the created video file
    """
    logger.info(f"Creating simple montage from {len(video_clips)} videos")
    
    # Load audio to determine total duration
    audio = AudioFileClip(str(audio_path))
    total_duration = audio.duration
    
    # Load and resize all video clips to horizontal HD
    clips = []
    target_width, target_height = target_resolution
    
    for video_path in video_clips:
        clip = VideoFileClip(str(video_path))
        
        # Resize to horizontal HD (MoviePy 2.x takes tuple directly)
        clip = clip.resized((target_width, target_height))
        
        clips.append(clip)
    
    # Concatenate clips
    final_video = concatenate_videoclips(clips, method="compose")
    
    # Trim or loop to match audio duration
    if final_video.duration > total_duration:
        final_video = final_video.subclipped(0, total_duration)
    elif final_video.duration < total_duration:
        logger.warning("Video shorter than audio, will loop")
        loops_needed = int(total_duration / final_video.duration) + 1
        final_video = concatenate_videoclips([final_video] * loops_needed)
        final_video = final_video.subclipped(0, total_duration)
    
    # Attach audio
    final_video = final_video.with_audio(audio)
    
    # Write output
    logger.info(f"Writing final video to {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    final_video.write_videofile(
        str(output_path),
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        temp_audiofile="temp-audio.m4a",
        remove_temp=True,
        threads=4,
    )
    
    # Clean up
    for clip in clips:
        clip.close()
    audio.close()
    final_video.close()
    
    logger.info(f"Final video created successfully: {output_path}")
    return output_path
