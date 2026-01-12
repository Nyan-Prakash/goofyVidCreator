# Complete Workflow Guide

This guide walks through the complete process of creating a video with synchronized B-roll.

## Prerequisites

Ensure you have:
- Python 3.10+
- ffmpeg installed
- YouTube Data API key

## Step-by-Step Workflow

### 1. Install Dependencies

```bash
pip install -e .
pip install yt-dlp moviepy
```

### 2. Set YouTube API Key

```bash
export YOUTUBE_API_KEY=your_api_key_here
```

### 3. Create the Storyboard

First, run the planning command to analyze your audio and find relevant videos:

```bash
vo2viz plan audio.mp3 --out ./output --niche finance
```

This will:
- Transcribe your audio using Whisper
- Segment it into beats (2-6 second clips)
- Search YouTube for relevant B-roll
- Generate storyboard files

**Output files:**
- `output/storyboard.json` - Full structured data
- `output/storyboard.md` - Human-readable summary
- `output/storyboard.csv` - Spreadsheet format
- `output/candidates.csv` - Detailed candidate scoring

### 4. Review the Storyboard (Optional)

Open `output/storyboard.md` to see what videos will be used:

```bash
cat output/storyboard.md
```

You can manually edit `storyboard.json` if you want to:
- Choose different video candidates
- Adjust timing
- Modify clip selections

### 5. Render the Final Video

Now create the final video with synchronized clips:

```bash
vo2viz render output/storyboard.json audio.mp3 --output final_video.mp4
```

This will:
- Download all top-ranked videos from YouTube
- Extract clips matching your beat timings
- Composite them with your voiceover
- Export as `final_video.mp4`

**Options:**

```bash
# Lower resolution for faster processing
vo2viz render output/storyboard.json audio.mp3 -r 1280x720

# Custom output path
vo2viz render output/storyboard.json audio.mp3 -o my_awesome_video.mp4

# Limit downloads for testing (only download first 3 videos)
vo2viz render output/storyboard.json audio.mp3 --max-downloads 3

# Custom cache directory
vo2viz render output/storyboard.json audio.mp3 --cache-dir ./my_cache

# Different framerate
vo2viz render output/storyboard.json audio.mp3 --fps 60
```

### 6. Complete Example

Here's a full example combining everything:

```bash
# Set API key
export YOUTUBE_API_KEY=AIzaSyXXXXXXXXXXXXXXXXXX

# Create storyboard
vo2viz plan my_narration.mp3 \
  --out ./output \
  --niche tech \
  --cutaway-level high \
  --whisper-model medium

# Render video (720p for speed)
vo2viz render \
  ./output/storyboard.json \
  my_narration.mp3 \
  --output my_video.mp4 \
  --resolution 1280x720 \
  --fps 30
```

## Using the Python API

You can also use the API directly in your Python code:

```python
from pathlib import Path
import json
from vo2viz.video_editor.downloader import download_videos_for_storyboard
from vo2viz.video_editor.editor import create_final_video

# Load storyboard
with open("output/storyboard.json") as f:
    storyboard = json.load(f)

# Download videos
videos = download_videos_for_storyboard(
    storyboard,
    cache_dir=Path("data/cache"),
    max_downloads=None,  # Download all
)

# Create final video
create_final_video(
    audio_path=Path("audio.mp3"),
    storyboard_data=storyboard,
    downloaded_videos=videos,
    output_path=Path("final_video.mp4"),
    target_resolution=(1920, 1080),
    fps=30,
)
```

## Advanced Usage

### Custom Video Selection

Edit `storyboard.json` to manually select different videos:

```json
{
  "beats": [
    {
      "beat_id": "b0000",
      "start": 0.6,
      "end": 6.06,
      "candidates": [
        {
          "video_id": "abc123",  // Change this to use a different video
          "url": "https://www.youtube.com/watch?v=abc123",
          "timestamp_hints": [{"timestamp": 15.5}]  // Optional: start clip at 15.5s
        }
      ]
    }
  ]
}
```

### Processing Multiple Audio Files

```bash
#!/bin/bash
for audio in narrations/*.mp3; do
  basename=$(basename "$audio" .mp3)
  
  # Create storyboard
  vo2viz plan "$audio" --out "output/$basename"
  
  # Render video
  vo2viz render \
    "output/$basename/storyboard.json" \
    "$audio" \
    --output "videos/${basename}.mp4"
done
```

### Reusing Downloaded Videos

Videos are cached in `data/cache` by default. To reuse the cache:

```bash
# First render
vo2viz render output1/storyboard.json audio1.mp3 --cache-dir shared_cache

# Second render (reuses cached videos)
vo2viz render output2/storyboard.json audio2.mp3 --cache-dir shared_cache
```

## Troubleshooting

### "No videos were downloaded"
- Check your internet connection
- Verify video IDs are valid
- Some videos may have download restrictions

### "Failed to extract clip"
- Ensure ffmpeg is installed: `ffmpeg -version`
- Check that downloaded videos are valid
- Try a different video candidate

### "Out of memory"
- Use lower resolution: `--resolution 1280x720`
- Reduce number of clips with `--max-downloads`
- Close other applications

### Encoding is slow
- Use lower resolution
- Reduce fps: `--fps 24`
- Use hardware acceleration (requires moviepy configuration)

## Performance Benchmarks

Approximate rendering times (on M1 Mac):

| Duration | Resolution | Time    |
|----------|-----------|---------|
| 20s      | 720p      | ~2 min  |
| 20s      | 1080p     | ~4 min  |
| 60s      | 720p      | ~5 min  |
| 60s      | 1080p     | ~10 min |

*Times include video download and encoding*

## Next Steps

- Experiment with different niches: `tech`, `finance`, `history`, `commentary`
- Try different cutaway levels: `low`, `medium`, `high`
- Adjust beat durations in the config
- Add custom transition effects (requires modifying editor.py)
