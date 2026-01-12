# Literal Clip Selection Improvements

## Summary

This update addresses the issue of the system picking random/loosely-related meme clips instead of literal, funny visual matches. The changes ensure clips **directly match what's being said** rather than being metaphorical or aesthetic connections.

## Key Changes

### 1. AI Prompt Improvements (`smart_segmenter.py`)

#### Enhanced System Prompt
- **Added "Literal Matching Hierarchy"** - Explicit priority order: EXACT MATCH > DIRECT REFERENCE > SAME CATEGORY > NEVER use metaphors
- **Added concrete examples** of good vs bad literal matching:
  - ✅ "cat" → actual cat video
  - ❌ "social media" → Oprah giving cars (metaphor!)
  - ❌ "internet" → Matrix code (aesthetic, not content!)

#### New "Ask Yourself" Test
Every clip must pass: *"If someone watched this clip with no audio, would they know what word the narrator just said?"*

#### Explicit Forbidden Patterns
- **NEVER USE** metaphorical clips: Oprah for "sharing", Matrix for "internet", Thanos for "big"
- **SFX-only memes rejected**: bruh sound, vine boom, sad violin (audio with no meaningful visual)
- **Background/aesthetic videos rejected**: Matrix code, galaxy footage, abstract animations

### 2. Blacklist Expansion (`SmartClipMatcher`)

Added comprehensive blacklist patterns:

```python
BLACKLISTED_PATTERNS = [
    "matrix code", "matrix rain", "raining code", "digital rain",
    "sound effect", "sfx", "audio only",
    "no copyright", "royalty free", "free to use",
    "10 hours", "1 hour loop", "12 hours", "24 hours",
    "backdrop", "background", "wallpaper", "ambient", ...
]

SFX_ONLY_PATTERNS = [
    "bruh sound", "vine boom", "mlg sound", "sad violin",
    "oof sound", "windows error", "discord ping", ...
]
```

### 3. Enhanced Literal Match Validation (`_validate_literal_match`)

New validation checks:
1. **Metaphorical language detection** - Penalizes clips with reasoning containing "symbolizes", "represents", "mirrors", "embodies"
2. **Common metaphor misuse detection** - Auto-flags clips like Oprah/Matrix/Thanos used without literal mention in beat
3. **Action mismatch detection** - Checks if "handshake" beat actually shows handshake, "phones" shows phones, etc.
4. **Confidence penalties** - Heavy score reduction for metaphorical/SFX/background clips:
   - Metaphorical language: -35%
   - Common metaphor misuse: -40%
   - Compilation patterns: -25%

### 4. Improved Scoring (`scoring.py`)

#### Updated `_calculate_relevance_score`
- **Heavy penalty (+0.50)** for aesthetic/background content (Matrix code, ambient, lofi)
- **Heavy penalty (+0.50)** for SFX-only content (sound effects, audio-only)
- **Heavy penalty (+0.40)** for royalty-free/stock content

#### Updated `_calculate_duration_fit_score`
- **Best (1.0)**: 10-60 seconds (actual meme clips)
- **Very good (0.90)**: 60-120 seconds (clean uploads)
- **OK (0.50)**: 2-5 minutes (full video with context)
- **Bad (0.25)**: 5-10 minutes (likely compilation)
- **Terrible (0.05)**: 30+ minutes (eliminate these)

### 5. Low Confidence Fallback (`pipeline.py`)

Added automatic fallback to alternative clips when primary selection confidence < 35%:
- Tries each alternative clip suggestion
- Searches YouTube and evaluates with AI
- Uses better match if found
- Logs warnings about literal match issues

### 6. Updated Blacklist YAML (`video_blacklist.yaml`)

Expanded with categories:
- Overused/problematic clips
- Background/aesthetic videos
- SFX-only memes
- Stock/royalty-free content
- Loop/extended videos
- Ambient/background music

## Expected Behavior Changes

### Before
- Narrator says "social media" → Oprah giving cars
- Narrator says "internet" → Matrix raining code
- Narrator says "big" → Thanos snapping

### After
- Narrator says "social media" → Someone scrolling phone, app interface, notifications
- Narrator says "internet" → Browser, website, typing on computer
- Narrator says "big" → Something literally big, or famous "big" meme moment

## How to Clear Cache and Test

After these changes, clear the cache and re-run:

```bash
# Clear all cached data
python clear_cache.py --all

# Or manually
rm -rf data/cache/*
rm -rf output/cache/*

# Re-run pipeline
vo2viz process audio.mp3 --output output_test/
```

## Adding More Blacklisted Videos

If you see a bad clip being selected repeatedly:

1. Find the video ID in `clip_selections.json`
2. Add to `video_blacklist.yaml` or
3. Run: `python blacklist_manager.py add-id VIDEO_ID "reason"`

## Future Improvements

Consider:
1. **Pre-filtering search results** based on video duration before AI analysis
2. **Video content analysis** using YouTube's auto-generated captions or thumbnails
3. **User feedback loop** to automatically learn which clips work/don't work
4. **Clip preview mode** to review selections before final render
