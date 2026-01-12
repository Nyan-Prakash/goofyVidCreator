# Word-Level Timing Synchronization Fix

## Problem Summary

The video editor was placing clips using **beat-level timing** (segment timestamps like "beat #7 lasts 5-10 seconds") instead of **word-level timing** (actual spoken word timestamps). This caused synchronization drift when there were pauses or irregular speaking cadence because:

1. Pauses were included in beat duration even though no words were spoken
2. Clips were stretched/compressed to fill the entire beat duration
3. When pauses accumulated, the visuals fell out of sync with the actual speech

## Solution

Implemented a **word-level timing system** that:

1. Detects silence gaps between words (configurable threshold, default 0.5s)
2. Splits beats into sub-segments based on actual speech boundaries
3. Places video clips at precise word-level timestamps
4. Handles pauses by extending the previous clip without forcing new clips to stretch

## Files Changed

### 1. New File: `src/vo2viz/video_editor/word_timing.py`

Core module for word-level timing detection.

**Key Components:**

- `TimingSegment`: Represents a continuous speech segment (words without pauses)
- `detect_silence_gaps()`: Identifies pauses between words
- `split_beat_by_silence()`: Splits a single beat into timing segments
- `split_beats_by_silence()`: Processes all beats into timing segments
- `get_active_speech_duration()`: Calculates actual speech time excluding pauses

**Example:**
```python
from vo2viz.video_editor.word_timing import split_beats_by_silence

# Split beats into word-level segments
timing_segments = split_beats_by_silence(
    beats,
    silence_threshold=0.5,  # Minimum pause duration to split on
    min_segment_duration=0.3,  # Minimum segment length
)

# Each segment has:
# - segment.start: Precise start time (first word's start)
# - segment.end: Precise end time (last word's end)
# - segment.duration: Actual speech duration
# - segment.words: Words in this segment
# - segment.text: Text content
```

### 2. Modified: `src/vo2viz/video_editor/editor.py`

Updated both video creation functions to use word-level timing.

**Changes to `create_final_video()`:**

```python
def create_final_video(
    audio_path: Path,
    storyboard_data: dict[str, Any],
    downloaded_videos: dict[str, Path],
    output_path: Path,
    target_resolution: tuple[int, int] = (1920, 1080),
    fps: int = 30,
    use_word_timing: bool = True,  # NEW: Enable word-level timing
    silence_threshold: float = 0.5,  # NEW: Configurable silence detection
) -> Path:
```

**Key Changes:**
- Converts beat dictionaries to Beat objects with Word data
- Calls `split_beats_by_silence()` to get timing segments
- Places clips at word-level boundaries instead of beat boundaries
- Logs show "word-level segment" vs "beat-level" for clarity

**Changes to `create_video_from_smart_clips()`:**

```python
def create_video_from_smart_clips(
    audio_path: Union[str, Path],
    clips: list[dict],
    output_path: Union[str, Path],
    target_resolution: tuple[int, int] = (1920, 1080),
    fps: int = 30,
    use_word_timing: bool = True,  # NEW: Enable word-level timing
    silence_threshold: float = 0.5,  # NEW: Configurable silence detection
) -> Path:
```

**Key Changes:**
- Converts SmartBeat objects to Beat objects with Word data
- Splits into timing segments when word data is available
- Falls back to beat-level timing if no word data exists
- Processes each timing segment independently

### 3. Modified: `src/vo2viz/ai/smart_segmenter.py`

Updated SmartBeat to preserve word-level timing data.

**Changes to SmartBeat dataclass:**

```python
@dataclass
class SmartBeat:
    # ... existing fields ...

    # NEW: Word-level timing data (for precise synchronization)
    words: list[dict] = None  # List of {"text": str, "start": float, "end": float}
```

**Changes to `segment_transcript()`:**

- Added `_extract_all_words()` helper to extract word timestamps from transcript
- Modified SmartBeat creation to include words that fall within each beat's time range
- Words are matched by checking if `word.start >= beat.start_time and word.end <= beat.end_time`

**New Method:**

```python
def _extract_all_words(self, transcript: dict) -> list[dict]:
    """Extract all words with timestamps from transcript."""
    # Iterates through segments and extracts word-level timing
    # Returns list of {"text": str, "start": float, "end": float}
```

## How It Works

### Before (Beat-Level Timing):

```
Audio timeline:
|---- Beat 1: 0-5s ----|[PAUSE 2s]|---- Beat 2: 7-12s ----|

Video clips:
|==== Clip 1 ====|                |==== Clip 2 ====|
0s              5s                7s              12s

Problem: Clip 1 is stretched to 5s even though speech only lasts 3s
         The 2s pause causes Clip 2 to start too late
```

### After (Word-Level Timing):

```
Audio timeline:
|-- Segment 1: 0-3s --|[PAUSE 2s]|-- Segment 2: 5-10s --|

Video clips:
|=== Clip 1 ===|                  |=== Clip 2 ===|
0s            3s                  5s           10s

Solution: Clips only cover actual speech duration
          Pauses are handled by gap-filling logic
          No forced stretching or compression
```

### Silence Detection Process:

1. **Analyze Words:** Check gaps between consecutive words
2. **Identify Pauses:** Gaps >= `silence_threshold` (default 0.5s) are pauses
3. **Split Segments:** Create new segments at pause boundaries
4. **Filter Short Segments:** Merge segments < `min_segment_duration` (default 0.3s)
5. **Place Clips:** Position clips at segment.start with duration = segment.duration

## Configuration Options

### Silence Threshold

Controls how long a gap must be to split segments:

- **0.5s (default):** Good for natural speech with clear pauses
- **0.3s:** More sensitive, splits on shorter pauses
- **1.0s:** Only splits on longer pauses (less aggressive)

### Minimum Segment Duration

Controls the smallest allowed segment:

- **0.3s (default):** Allows quick phrases
- **0.5s:** More conservative, merges very short segments
- **0.1s:** Very aggressive, keeps all segments

## Usage Examples

### Example 1: Using the new API directly

```python
from vo2viz.video_editor.editor import create_video_from_smart_clips

create_video_from_smart_clips(
    audio_path="voiceover.mp3",
    clips=downloaded_clips,
    output_path="final_video.mp4",
    use_word_timing=True,  # Enable word-level timing
    silence_threshold=0.5,  # Split on 0.5s+ pauses
)
```

### Example 2: Disable word-level timing (fallback to beat-level)

```python
create_video_from_smart_clips(
    audio_path="voiceover.mp3",
    clips=downloaded_clips,
    output_path="final_video.mp4",
    use_word_timing=False,  # Use old beat-level timing
)
```

### Example 3: Adjust sensitivity

```python
# More aggressive splitting (shorter pauses)
create_video_from_smart_clips(
    audio_path="voiceover.mp3",
    clips=downloaded_clips,
    output_path="final_video.mp4",
    silence_threshold=0.3,  # Split on 0.3s+ pauses
)

# Less aggressive splitting (longer pauses only)
create_video_from_smart_clips(
    audio_path="voiceover.mp3",
    clips=downloaded_clips,
    output_path="final_video.mp4",
    silence_threshold=1.0,  # Split on 1.0s+ pauses
)
```

## Testing

To test the synchronization with pauses:

1. Create a voiceover with intentional pauses:
   - "Hello world." [2 second pause] "This is a test."

2. Run the pipeline with word-level timing enabled (default)

3. Check the logs for:
   - "Using word-level timing with 0.5s silence threshold"
   - "Split X beats into Y timing segments"
   - "Detected X.XXs silence gap between 'word1' and 'word2'"

4. Verify video clips align with actual speech, not including pauses

## Benefits

1. **Perfect Sync:** Clips align with what you're actually saying
2. **Pause Handling:** Pauses don't cause drift or stretching
3. **Natural Pacing:** Video rhythm matches speech cadence
4. **No Accumulation:** Errors don't compound across the timeline
5. **Backwards Compatible:** Falls back to beat-level if no word data

## Backward Compatibility

The system maintains full backward compatibility:

- **Default behavior:** Word-level timing enabled automatically
- **Fallback:** Uses beat-level timing if no word data available
- **Optional:** Can be disabled with `use_word_timing=False`
- **Existing code:** Works without changes (uses new defaults)

## Technical Details

### Data Flow

```
Whisper Transcription
    ↓ (provides Word objects with start/end times)
Beat Segmentation
    ↓ (groups words into beats, preserves word list)
AI Smart Segmentation
    ↓ (creates SmartBeats, now includes words field)
Word-Level Splitting
    ↓ (splits beats at silence boundaries)
Timing Segments
    ↓ (precise start/end/duration for each continuous speech segment)
Video Clip Placement
    ↓ (clips positioned at word-level boundaries)
Final Synchronized Video
```

### Silence Gap Detection Algorithm

```python
for each pair of consecutive words:
    gap_duration = next_word.start - current_word.end

    if gap_duration >= silence_threshold:
        mark as pause boundary
        split segment here
```

### Segment Creation Algorithm

```python
current_segment_words = []

for each word in beat:
    if word is after pause boundary:
        finalize current segment
        start new segment

    add word to current segment

if segment.duration < min_segment_duration:
    merge with previous segment
```

## Future Enhancements

Potential improvements for future versions:

1. **Audio-based detection:** Use audio amplitude analysis to detect silence (not just word gaps)
2. **Dynamic thresholds:** Adjust silence threshold based on speaking rate
3. **Breath detection:** Identify natural breath pauses for better segmentation
4. **Multi-speaker:** Handle multiple speakers with different timing patterns
5. **Visual effects:** Add transitions or effects at silence boundaries

## Troubleshooting

### Issue: Still seeing sync drift

**Solution:**
- Lower the `silence_threshold` (try 0.3s or 0.4s)
- Check logs for "No words available" (means word data missing)
- Verify Whisper transcription includes word-level timestamps

### Issue: Clips are too short

**Solution:**
- Increase `min_segment_duration` (try 0.5s or 0.7s)
- Increase `silence_threshold` to merge more segments

### Issue: "No words available, falling back to beat-level timing"

**Cause:** Word-level data not present in beats

**Solution:**
- Ensure Whisper transcription includes word timestamps
- Check that beat creation preserves word data
- Verify SmartBeat objects have `words` field populated
