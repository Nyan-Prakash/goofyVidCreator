#!/usr/bin/env python3
"""
Quick demo script showing how to use the video rendering feature.

This script demonstrates the complete workflow:
1. Load existing storyboard
2. Download videos
3. Create final video
"""

import json
from pathlib import Path

from vo2viz.video_editor.downloader import download_videos_for_storyboard
from vo2viz.video_editor.editor import create_final_video


def main():
    """Run the demo."""
    # Paths
    storyboard_path = Path("output/storyboard.json")
    audio_path = Path("audio.mp3")
    cache_dir = Path("data/cache")
    output_path = Path("final_video.mp4")
    
    # Check if files exist
    if not storyboard_path.exists():
        print(f"Error: {storyboard_path} not found!")
        print("Please run: vo2viz plan audio.mp3 --out ./output --niche finance")
        return 1
    
    if not audio_path.exists():
        print(f"Error: {audio_path} not found!")
        return 1
    
    print("Loading storyboard...")
    with open(storyboard_path) as f:
        storyboard_data = json.load(f)
    
    print(f"Found {len(storyboard_data['beats'])} beats")
    
    # Download videos (limit to 3 for demo)
    print("\nDownloading videos...")
    downloaded_videos = download_videos_for_storyboard(
        storyboard_data,
        cache_dir,
        max_downloads=3,  # Limit for demo
    )
    
    print(f"Downloaded {len(downloaded_videos)} videos")
    
    if not downloaded_videos:
        print("Error: No videos were downloaded!")
        return 1
    
    # Create final video
    print("\nCreating final video...")
    final_path = create_final_video(
        audio_path,
        storyboard_data,
        downloaded_videos,
        output_path,
        target_resolution=(1280, 720),  # 720p for faster processing
        fps=30,
    )
    
    print(f"\n✅ Success! Final video created: {final_path}")
    return 0


if __name__ == "__main__":
    exit(main())
