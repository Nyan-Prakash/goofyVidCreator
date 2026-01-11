# System Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────────┐
│                         vo2viz Pipeline                               │
└──────────────────────────────────────────────────────────────────────┘

                          ┌─────────────┐
                          │  audio.mp3  │
                          └──────┬──────┘
                                 │
                    ┌────────────▼────────────┐
                    │  vo2viz plan (STEP 1)   │
                    │  ───────────────────    │
                    │  • Transcribe (Whisper) │
                    │  • Segment into beats   │
                    │  • Search YouTube API   │
                    │  • Rank candidates      │
                    └────────────┬────────────┘
                                 │
                ┌────────────────┴────────────────┐
                │                                 │
        ┌───────▼───────┐                ┌───────▼────────┐
        │storyboard.json│                │storyboard.md   │
        │               │                │(human readable)│
        └───────┬───────┘                └────────────────┘
                │
                │ Contains:
                │ • Beat timings (start/end)
                │ • Video candidates
                │ • Video IDs & URLs
                │ • Timestamp hints
                │
    ┌───────────▼────────────┐
    │  vo2viz render (STEP 2) │ ← NEW!
    │  ─────────────────────  │
    │                         │
    │  ┌─────────────────┐   │
    │  │ 1. Downloader   │   │
    │  │    (yt-dlp)     │   │
    │  └────────┬────────┘   │
    │           │             │
    │  ┌────────▼─────────┐  │
    │  │  data/cache/     │  │
    │  │  • video1.mp4    │  │
    │  │  • video2.mp4    │  │
    │  │  • video3.mp4    │  │
    │  └────────┬─────────┘  │
    │           │             │
    │  ┌────────▼────────┐   │
    │  │ 2. Editor       │   │
    │  │    (MoviePy)    │   │
    │  │                 │   │
    │  │ • Extract clips │   │
    │  │ • Sync timing   │   │
    │  │ • Resize video  │   │
    │  │ • Add audio     │   │
    │  │ • Composite     │   │
    │  └────────┬────────┘   │
    └───────────┼────────────┘
                │
        ┌───────▼──────────┐
        │ final_video.mp4  │ ← OUTPUT!
        └──────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│                         Data Flow Example                             │
└──────────────────────────────────────────────────────────────────────┘

Beat 0: [0.6s - 6.06s] "This is a boring sounding voiceover..."
        ↓
        Video: r2WUhieXTN0 (Hilarious Reptile Voiceover)
        ↓
        Download: data/cache/abc123def456.mp4
        ↓
        Extract: [10.2s - 15.66s] from source video
        ↓
        Place: [0.6s - 6.06s] in final timeline
        
Beat 1: [6.06s - 11.32s] "The guy is doing a backflip..."
        ↓
        Video: RmKlcYtaOW0 (Text-to-speech guy)
        ↓
        Download: data/cache/789ghi012jkl.mp4
        ↓
        Extract: [5.0s - 10.26s] from source video
        ↓
        Place: [6.06s - 11.32s] in final timeline

... continues for all beats ...

        ↓
        Add audio.mp3 as soundtrack
        ↓
        Encode as H.264/AAC MP4
        ↓
        final_video.mp4 ✨

┌──────────────────────────────────────────────────────────────────────┐
│                         Module Structure                              │
└──────────────────────────────────────────────────────────────────────┘

src/vo2viz/
│
├── cli.py ─────────────────── Main CLI entry point
│   └── Commands:
│       ├── plan ──────────── Create storyboard (existing)
│       └── render ─────────── Render video (NEW!)
│
├── video_editor/ ─────────────── NEW MODULE
│   ├── downloader.py ────────── YouTube video downloader (yt-dlp)
│   │   ├── VideoDownloader class
│   │   ├── download_video()
│   │   └── download_videos_for_storyboard()
│   │
│   └── editor.py ───────────── Video editor & compositor (MoviePy)
│       ├── VideoClip class
│       ├── extract_clip_segment()
│       ├── create_final_video()
│       └── create_simple_montage()
│
├── commands/ ────────────────── NEW MODULE
│   └── render.py ──────────── Render command implementation
│
└── core/ ───────────────────── Existing modules
    ├── transcribe.py ─────── Whisper transcription
    ├── beats.py ──────────── Beat segmentation
    ├── intent.py ─────────── NLP analysis
    ├── queries.py ────────── Query generation
    └── scoring.py ────────── Video ranking

┌──────────────────────────────────────────────────────────────────────┐
│                         File Formats                                  │
└──────────────────────────────────────────────────────────────────────┘

Input Audio:
  • MP3, WAV, M4A, etc.
  • Any format supported by ffmpeg

Storyboard JSON:
  {
    "beats": [
      {
        "beat_id": "b0000",
        "start": 0.6,
        "end": 6.06,
        "text": "...",
        "candidates": [
          {
            "video_id": "abc123",
            "url": "https://youtube.com/watch?v=abc123",
            "timestamp_hints": [{"timestamp": 15.5}]
          }
        ]
      }
    ]
  }

Downloaded Videos (cached):
  • MP4 format
  • MD5 hash filenames
  • Stored in data/cache/

Output Video:
  • Container: MP4
  • Video: H.264 (libx264)
  • Audio: AAC
  • Resolution: Configurable (default 1920x1080)
  • FPS: Configurable (default 30)

┌──────────────────────────────────────────────────────────────────────┐
│                         Performance Profile                           │
└──────────────────────────────────────────────────────────────────────┘

For a 20-second video at 720p:

  Download Phase:    ~1-2 minutes
    └─ 3-5 videos @ ~20 MB each
    
  Extract Phase:     ~30 seconds
    └─ Load videos, extract clips
    
  Compose Phase:     ~1-2 minutes
    └─ Sync clips, add audio
    
  Encode Phase:      ~1-2 minutes
    └─ H.264 encoding
    
  Total:             ~3-5 minutes

Factors affecting speed:
  • Internet speed (downloads)
  • Video resolution (encoding)
  • CPU cores (parallel encoding)
  • Number of clips/beats
  • Cache hits (faster reruns)

┌──────────────────────────────────────────────────────────────────────┐
│                         Dependencies                                  │
└──────────────────────────────────────────────────────────────────────┘

Core (Existing):
  • whisper ──────── Audio transcription
  • youtube-api ──── Video search
  • nltk ─────────── NLP analysis
  • typer ────────── CLI framework
  • rich ─────────── Terminal UI

New:
  • yt-dlp ───────── YouTube downloader ⭐
  • moviepy ──────── Video editing ⭐
  • imageio ──────── Video I/O (moviepy dep)
  • numpy ────────── Array operations (moviepy dep)

System:
  • ffmpeg ───────── Media processing (required)
  • python 3.10+ ─── Runtime
```
