# Video Rendering Feature

This module adds video downloading and editing capabilities to vo2viz, allowing you to automatically create a final video with synchronized B-roll footage.

## Architecture

### Components

1. **downloader.py** - Downloads YouTube videos using yt-dlp
   - Caches downloaded videos to avoid re-downloading
   - Handles download errors gracefully

2. **editor.py** - Composes the final video using MoviePy
   - Extracts precise clips from downloaded videos
   - Synchronizes clips with voiceover beats
   - Uses timestamp hints for optimal clip selection
   - Handles video resizing and compositing

3. **render.py** - CLI command for rendering
   - Loads storyboard.json
   - Orchestrates download and editing pipeline
   - Provides progress feedback

## Usage

### Complete Workflow

```bash
# Step 1: Create the storyboard
vo2viz plan audio.mp3 --out ./output --niche finance

# Step 2: Render the final video
vo2viz render ./output/storyboard.json audio.mp3 --output final_video.mp4
```

### Render Command Options

```bash
vo2viz render <storyboard.json> <audio.mp3> [OPTIONS]

Options:
  --output, -o PATH          Output video path [default: final_video.mp4]
  --cache-dir PATH          Video cache directory [default: ./data/cache]
  --resolution, -r TEXT     Resolution (WxH) [default: 1920x1080]
  --fps INT                 Frames per second [default: 30]
  --max-downloads INT       Max videos to download (None = all)
```

### Examples

```bash
# Basic rendering
vo2viz render output/storyboard.json audio.mp3

# Custom output location
vo2viz render output/storyboard.json audio.mp3 -o my_video.mp4

# Lower resolution for faster processing
vo2viz render output/storyboard.json audio.mp3 -r 1280x720

# Limit downloads for testing
vo2viz render output/storyboard.json audio.mp3 --max-downloads 5
```

## How It Works

### 1. Video Selection
- For each beat in the storyboard, uses the top-ranked candidate video
- Downloads videos from YouTube using yt-dlp
- Caches downloads to avoid redundant fetching

### 2. Clip Extraction
- Extracts clips matching the duration of each beat
- Uses timestamp hints when available (from video chapters/descriptions)
- Falls back to middle of video if no hint available
- Resizes clips to target resolution while maintaining aspect ratio

### 3. Video Composition
- Creates a composite video using MoviePy
- Synchronizes each clip with its corresponding beat timing
- Overlays the original voiceover audio
- Exports as MP4 with H.264 video codec and AAC audio codec

## Installation

The video rendering feature requires additional dependencies:

```bash
# Install with pip
pip install yt-dlp moviepy

# Or reinstall vo2viz with updated dependencies
pip install -e .
```

### System Requirements

- ffmpeg (required by MoviePy)
- Internet connection (for downloading videos)
- Sufficient disk space for video cache

## Performance Tips

1. **Cache Directory**: Videos are cached in `./data/cache` by default. Keep this directory to avoid re-downloading.

2. **Resolution**: Lower resolutions (720p) render much faster than 1080p:
   ```bash
   vo2viz render ... -r 1280x720
   ```

3. **Max Downloads**: For testing, limit downloads:
   ```bash
   vo2viz render ... --max-downloads 3
   ```

4. **Parallel Processing**: MoviePy uses 4 threads by default for encoding

## Troubleshooting

### Download Failures
If video downloads fail:
- Check internet connection
- Some videos may have download restrictions
- The tool will skip failed downloads and continue with available videos

### Memory Issues
For long videos or many clips:
- Use lower resolution
- Close other applications
- The tool automatically cleans up clips after processing

### Encoding Errors
If encoding fails:
- Ensure ffmpeg is installed: `ffmpeg -version`
- Check that output directory is writable
- Try a different output path

## Technical Details

### Video Format
- **Container**: MP4
- **Video Codec**: H.264 (libx264)
- **Audio Codec**: AAC
- **Default Resolution**: 1920x1080
- **Default FPS**: 30

### Clip Selection Logic
```python
# Timestamp hint available
if timestamp_hint and valid:
    start = timestamp_hint
else:
    # Start from middle of video
    start = (video_duration - clip_duration) / 2
```

### Caching
Videos are cached using MD5 hash of video ID:
```
data/cache/
  ├── abc123def456.mp4
  ├── 789ghi012jkl.mp4
  └── ...
```

## Future Enhancements

- [ ] GPU acceleration for encoding
- [ ] Transition effects between clips
- [ ] Text overlays for captions
- [ ] Multiple video quality options
- [ ] Resume interrupted renders
- [ ] Batch processing multiple audio files
