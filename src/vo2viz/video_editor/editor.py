"""Video editing and composition using MoviePy."""

import logging
from pathlib import Path
from typing import Any, Optional, Union

from moviepy import (
    AudioFileClip,
    CompositeVideoClip,
    VideoFileClip,
    concatenate_videoclips,
)

logger = logging.getLogger(__name__)


def _fill_timeline_gaps(
    processed_beats: list[dict],
    video_clips: list[VideoFileClip],
    total_duration: float,
    target_resolution: tuple[int, int],
) -> list[VideoFileClip]:
    """Fill gaps in the timeline to ensure continuous video coverage.
    
    This function identifies gaps between beats and extends adjacent clips to fill them,
    ensuring there's always something on screen.
    
    Args:
        processed_beats: List of dicts with 'start', 'end', and 'clip' keys
        video_clips: List of positioned video clips
        total_duration: Total duration of the audio/video
        target_resolution: Target resolution for any generated filler clips
        
    Returns:
        List of video clips with gaps filled
    """
    if not processed_beats:
        return video_clips
    
    # Sort by start time
    processed_beats = sorted(processed_beats, key=lambda b: b["start"])
    filled_clips = []
    
    # Check if we need a clip at the very beginning (before first beat)
    first_beat = processed_beats[0]
    if first_beat["start"] > 0.01:  # Small threshold for floating point
        logger.info(f"Gap detected at start: 0.0s - {first_beat['start']:.2f}s")
        # Extend the first clip to start at 0
        gap_duration = first_beat["start"]
        first_clip = first_beat["clip"]
        
        # Create an extended version that starts at 0
        extended_clip = first_clip.with_start(0).with_duration(
            first_beat["end"] + gap_duration
        )
        filled_clips.append(extended_clip)
    else:
        # No gap at start, use original clip
        filled_clips.append(first_beat["clip"])
    
    # Check for gaps between consecutive beats
    for i in range(len(processed_beats) - 1):
        current_beat = processed_beats[i]
        next_beat = processed_beats[i + 1]
        
        gap_start = current_beat["end"]
        gap_end = next_beat["start"]
        gap_duration = gap_end - gap_start
        
        if gap_duration > 0.01:  # Small threshold for floating point
            logger.info(f"Gap detected: {gap_start:.2f}s - {gap_end:.2f}s (duration: {gap_duration:.2f}s)")
            
            # Extend the current clip to fill the gap
            current_clip = current_beat["clip"]
            
            # Get the original source clip and loop it if needed
            try:
                # Create a filler by extending the current clip
                extended_duration = gap_duration
                filler_clip = current_clip.with_start(gap_start).with_duration(extended_duration)
                filled_clips.append(filler_clip)
                logger.info(f"  Filled gap by extending previous clip")
            except Exception as e:
                logger.warning(f"  Could not fill gap: {e}")
        
        # Add the next beat's clip
        if i + 1 < len(processed_beats):
            filled_clips.append(next_beat["clip"])
    
    # Check if we need a clip at the very end (after last beat)
    last_beat = processed_beats[-1]
    if last_beat["end"] < total_duration - 0.01:  # Small threshold
        gap_duration = total_duration - last_beat["end"]
        logger.info(f"Gap detected at end: {last_beat['end']:.2f}s - {total_duration:.2f}s")
        
        # Extend the last clip to the end
        try:
            last_clip = last_beat["clip"]
            extended_clip = last_clip.with_start(last_beat["end"]).with_duration(gap_duration)
            filled_clips.append(extended_clip)
            logger.info(f"  Filled end gap by extending last clip")
        except Exception as e:
            logger.warning(f"  Could not fill end gap: {e}")
    
    logger.info(f"Timeline coverage: {len(filled_clips)} clips covering {total_duration:.2f}s")
    return filled_clips


class VideoClip:
    """Represents a video clip segment."""

    def __init__(
        self,
        video_path: Path,
        start_time: float,
        end_time: float,
        duration: float,
        timestamp_hint: Optional[float] = None,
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
    timestamp_hint: Optional[float] = None,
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
    
    This ensures perfect synchronization between audio beats and visual clips by:
    1. Positioning each clip at its exact beat timestamp
    2. Filling any gaps between beats with extended clips
    3. Ensuring the video duration matches the audio duration exactly
    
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
    logger.info("Creating final video composition with perfect audio sync")
    
    beats = storyboard_data.get("beats", [])
    if not beats:
        raise ValueError("No beats found in storyboard")
    
    # Load audio first to get total duration
    audio = AudioFileClip(str(audio_path))
    total_audio_duration = audio.duration
    
    # Sort beats by start time to ensure proper timeline
    beats = sorted(beats, key=lambda b: b.get("start", 0))
    
    # Collect all video clips with their exact timeline positions
    video_clips: list[VideoFileClip] = []
    processed_beats = []
    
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
            
            # CRITICAL: Set the exact start time for this clip in the final video timeline
            # This ensures the clip appears at the exact moment the audio beat starts
            clip = clip.with_start(start_time).with_duration(duration)
            video_clips.append(clip)
            
            processed_beats.append({
                "start": start_time,
                "end": end_time,
                "clip": clip,
            })
            
            logger.info(
                f"Added clip for beat {beat.get('beat_id')}: "
                f"{start_time:.2f}s-{end_time:.2f}s (duration: {duration:.2f}s) from {video_id}"
            )
            
        except Exception as e:
            logger.error(f"Failed to process beat {beat.get('beat_id')}: {e}")
            continue
    
    if not video_clips:
        raise ValueError("No video clips could be created from the storyboard")
    
    # Fill gaps in the timeline to ensure complete coverage
    logger.info("Checking for gaps in timeline and filling them...")
    filled_clips = _fill_timeline_gaps(
        processed_beats, 
        video_clips, 
        total_audio_duration, 
        target_resolution
    )
    
    # Create composite video with all clips positioned at their exact timestamps
    logger.info(f"Compositing {len(filled_clips)} clips with precise timing")
    final_video = CompositeVideoClip(filled_clips, size=target_resolution)
    
    # Attach the audio and set exact duration
    final_video = final_video.with_audio(audio)
    final_video = final_video.with_duration(total_audio_duration)
    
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
    audio_path: Union[str, Path],
    clips: list[dict],
    output_path: Union[str, Path],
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
    
    logger.info(f"Creating video from {len(clips)} smart clips with perfect sync")
    
    # Load audio to get total duration
    audio = AudioFileClip(str(audio_path))
    total_duration = audio.duration
    
    # Sort clips by beat start time to ensure timeline order
    clips = sorted(clips, key=lambda c: c["beat"].start_time)
    
    video_clips: list[VideoFileClip] = []
    processed_beats = []
    
    for clip_data in clips:
        video_path = clip_data["video_path"]
        source_start = clip_data.get("start_time", 0)
        source_end = clip_data.get("end_time")
        beat = clip_data["beat"]
        
        # Beat timing in final video (audio timeline)
        beat_start = beat.start_time
        beat_end = beat.end_time
        beat_duration = beat_end - beat_start
        
        try:
            video = VideoFileClip(str(video_path))
            
            # Validate timestamps
            if source_start >= video.duration:
                logger.warning(f"Source start {source_start}s >= video duration {video.duration}s, resetting to 0")
                source_start = 0
            
            # Calculate desired clip length from source video
            if source_end is None or source_end <= source_start or source_end > video.duration:
                # Use beat duration as the desired length
                source_end = min(source_start + beat_duration, video.duration)
            
            # Ensure we have at least 0.5 seconds of content
            if source_end - source_start < 0.5:
                source_end = min(source_start + max(beat_duration, 0.5), video.duration)
            
            # Extract the specific segment from source video
            clip = video.subclipped(source_start, source_end)
            
            # Resize to target resolution (MoviePy 2.x takes tuple directly)
            target_width, target_height = target_resolution
            clip = clip.resized((target_width, target_height))
            
            # Get the actual clip duration after extraction
            actual_clip_duration = clip.duration
            
            # Adjust duration if needed to match beat exactly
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
            
            # CRITICAL FIX: Position clip at exact beat timestamp in audio timeline
            # NOT sequential concatenation - use the beat's actual start time
            clip = clip.with_start(beat_start).with_duration(beat_duration)
            video_clips.append(clip)
            
            processed_beats.append({
                "start": beat_start,
                "end": beat_end,
                "clip": clip,
            })
            
            logger.info(
                f"Added clip at audio timeline {beat_start:.2f}s-{beat_end:.2f}s "
                f"(extracted {source_start:.2f}s-{source_end:.2f}s from {video_path.name})"
            )
            
        except Exception as e:
            logger.error(f"Failed to process clip {video_path}: {e}")
            continue
    
    if not video_clips:
        raise ValueError("No video clips could be created")
    
    # Fill gaps in the timeline to ensure complete coverage
    logger.info("Checking for gaps in timeline and filling them...")
    filled_clips = _fill_timeline_gaps(
        processed_beats,
        video_clips,
        total_duration,
        target_resolution
    )
    
    # Create composite video with all clips positioned at their exact timestamps
    logger.info(f"Compositing {len(filled_clips)} clips at precise timestamps")
    final_video = CompositeVideoClip(filled_clips, size=target_resolution)
    
    # Attach audio and set exact duration
    final_video = final_video.with_audio(audio)
    final_video = final_video.with_duration(total_duration)
    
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
