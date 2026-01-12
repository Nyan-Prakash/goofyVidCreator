# vo2viz - VoiceOver to Visuals

Transform audio narration into time-aligned visual storyboards with ranked YouTube video suggestions, including "funny cutaway" moments.

## Features

- **Audio Transcription**: Uses Whisper for accurate word-level timestamps
- **Beat Segmentation**: Breaks narration into 2-6 second visual beats
- **Punchline Detection**: Identifies comedic moments for cutaway suggestions
- **YouTube Integration**: Searches for relevant b-roll and reaction clips
- **Smart Scoring**: Ranks videos by relevance, quality, recency, and diversity
- **Timestamp Hints**: Extracts chapter information from video descriptions
- **Multiple Export Formats**: JSON, Markdown, and CSV outputs
- **Video Rendering**: Download videos and create final composite video (NEW!)

## Installation

```bash
# Clone the repository
cd GoofyVidCreator

# Install dependencies
pip install -e .

# For development
pip install -e ".[dev]"
```

### System Requirements

- Python 3.10+
- ffmpeg (required for audio processing)
- YouTube Data API key

```bash
# Install ffmpeg
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg
```

## Quick Start

```bash
# Set your YouTube API key
export YOUTUBE_API_KEY=your_api_key_here

# Step 1: Create the storyboard
vo2viz plan voice.mp3 --out ./output --niche finance

# Step 2: Render the final video (NEW!)
vo2viz render ./output/storyboard.json voice.mp3 --output final_video.mp4
```

## Usage

### Basic Command

```bash
vo2viz plan <audio_file> [OPTIONS]
```

### Options

| Option | Default | Description |
|--------|---------|-------------|
| `--out, -o` | `./out` | Output directory |
| `--mode, -m` | `longform` | Mode: `longform` or `shorts` |
| `--niche, -n` | `general` | Niche pack: `finance`, `tech`, `history`, `commentary`, `general` |
| `--cutaway-level` | `medium` | Cutaway frequency: `low`, `medium`, `high` |
| `--youtube-api-key` | env var | YouTube Data API v3 key |
| `--max-candidates` | `10` | Max video candidates per beat |
| `--whisper-model` | `medium` | Whisper model: `tiny`, `base`, `small`, `medium`, `large` |
| `--language, -l` | auto | Audio language code |
| `--dry-run` | false | Skip YouTube search |
| `--verbose, -v` | false | Enable debug logging |

### Examples

```bash
# Finance video essay with high cutaway frequency
vo2viz plan narration.mp3 --niche finance --cutaway-level high

# Short-form content (faster cuts)
vo2viz plan short.mp3 --mode shorts --niche commentary

# Dry run (transcription only, no YouTube)
vo2viz plan voice.mp3 --dry-run

# Use a smaller Whisper model for speed
vo2viz plan voice.mp3 --whisper-model small
```

### Render Command (NEW!)

Create the final video with downloaded clips:

```bash
vo2viz render <storyboard.json> <audio.mp3> [OPTIONS]
```

**Options:**
- `--output, -o`: Output video path (default: `final_video.mp4`)
- `--cache-dir`: Video cache directory (default: `./data/cache`)
- `--resolution, -r`: Resolution WxH (default: `1920x1080`)
- `--fps`: Frames per second (default: `30`)
- `--max-downloads`: Limit number of videos to download

**Examples:**

```bash
# Basic rendering
vo2viz render output/storyboard.json audio.mp3

# Custom output and resolution
vo2viz render output/storyboard.json audio.mp3 -o my_video.mp4 -r 1280x720

# Test with limited downloads
vo2viz render output/storyboard.json audio.mp3 --max-downloads 3
```

See [VIDEO_RENDERING.md](VIDEO_RENDERING.md) for detailed documentation.

## Output Files

| File | Description |
|------|-------------|
| `storyboard.json` | Full structured data with all beats and candidates |
| `storyboard.md` | Human-readable summary with video links |
| `storyboard.csv` | Spreadsheet format for editing workflows |
| `candidates.csv` | Detailed scoring breakdown for all candidates |

## Pipeline Overview

```
Audio File (mp3/wav)
       │
       ▼
┌─────────────────┐
│  Transcription  │  Whisper with word timestamps
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Beat Segmentation│  2-6 second visual beats
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  NLP Analysis   │  Keywords, sentiment, punchline detection
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Query Generation │  Topic + cutaway search queries
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ YouTube Search  │  API search + fallback
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Scoring/Ranking │  Multi-factor with diversity constraints
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│     Export      │  JSON, Markdown, CSV
└─────────────────┘
```

## Niche Packs

Niche packs customize query generation and cutaway styles:

- **finance**: Stock market, trading, stonks memes
- **tech**: Programming, server rooms, hackerman
- **history**: Archival footage, dramatic reenactments
- **commentary**: Reaction memes, vine booms, internet culture
- **general**: Generic b-roll and reactions

## Cutaway Styles

The system identifies four cutaway styles:

1. **REACTION**: Facepalm, shocked face, confused memes
2. **ABSURD_STOCK**: Dramatic zoom, chaos footage, explosions
3. **IRONIC_CONTRAST**: Luxury vs broke, success vs failure
4. **LITERAL_GAG**: Empty wallet, credit card declined

## Configuration

### Environment Variables

```bash
# Required
YOUTUBE_API_KEY=your_api_key_here

# Optional
VO2VIZ_LOG_LEVEL=INFO
VO2VIZ_CACHE_DIR=./data/cache
WHISPER_MODEL=medium
```

### Getting a YouTube API Key

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable "YouTube Data API v3"
4. Create credentials (API key)
5. Set the key in your environment

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=src/vo2viz

# Type checking
mypy src/vo2viz

# Linting
ruff check src/vo2viz
```

## Cache Management

The tool caches YouTube searches, downloaded videos, transcripts, and meme databases to speed up re-runs. To clear caches:

### Using the CLI command:

```bash
# Clear all caches (recommended for fresh results)
python3 -m vo2viz clear-cache --all

# Clear specific caches
python3 -m vo2viz clear-cache --videos      # Clear downloaded videos only
python3 -m vo2viz clear-cache --searches    # Clear YouTube search results
python3 -m vo2viz clear-cache --transcripts # Clear transcripts
python3 -m vo2viz clear-cache --meme-db     # Clear meme database

# Combine flags
python3 -m vo2viz clear-cache --videos --searches
```

### Using the convenience scripts:

```bash
# Shell script (fast)
./clear_cache.sh

# Python script (with detailed stats)
python3 clear_cache.py
```

**When to clear cache:**
- Getting same old clips (Oprah, Charlie Bit My Finger, etc.)
- Want fresh YouTube search results
- Testing new scoring/ranking changes
- Freeing up disk space

## API Quota Management

The YouTube Data API has a daily quota of 10,000 units:
- Search: 100 units per query
- Video details: 1 unit per video

For a 10-minute narration (~200 beats × 3 queries), expect ~600 search calls = 60,000 units.

**Optimization strategies:**
- Results are cached for 24 hours
- Use `--dry-run` for transcription-only runs
- Reduce `--max-candidates` to limit detail fetches
- The tool falls back to unofficial API when quota is exceeded

## License

MIT
