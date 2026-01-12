# Video-Audio Synchronization Fix

## Visual Comparison

### Before (BROKEN):
```
Audio:  [----Beat 1----][gap][--------Beat 2--------][gap][---Beat 3---]
        0.0s        1.5s 1.7s                    4.3s 4.5s         8.0s

Video:  [----Clip 1----][----Clip 2----][----Clip 3----]
        0.0s        1.5s 3.1s        4.6s 7.1s      8.0s
                         ❌ MISALIGNED!
```

### After (FIXED):
```
Audio:  [----Beat 1----][gap][--------Beat 2--------][gap][---Beat 3---]
        0.0s        1.5s 1.7s                    4.3s 4.5s         8.0s

Video:  [----Clip 1----][ex][--------Clip 2--------][ex][---Clip 3---]
        0.0s        1.5s 1.7s                    4.3s 4.5s         8.0s
                         ✅ PERFECT SYNC!
        
Note: [ex] = extended portion of adjacent clip to fill gap
```

## Problem

The video rendering system had a critical synchronization issue where visual clips were not perfectly aligned with the audio beats. This caused:

1. **Sequential concatenation instead of timeline positioning**: Clips were chained one after another (concatenate), rather than positioned at their exact audio timestamps
2. **Gaps in coverage**: When beats didn't cover every second of audio (e.g., beat 1: 0-1.5s, beat 2: 1.7-4.3s), there would be a 0.2s gap with no visual
3. **Timing drift**: As the video progressed, the visual and audio would become increasingly out of sync

### Example of the Problem

```
Audio Timeline:    [Beat 1: 0-1.5s] [Gap: 1.5-1.7s] [Beat 2: 1.7-4.3s] [Gap: 4.3-4.5s] ...
Old Video:         [Clip 1 -------][Clip 2 ---------][Clip 3 -------] ...
                   ❌ Clips just play sequentially, ignoring the gaps!
```

## Solution

The fix ensures **perfect synchronization** by:

1. **Positioning clips at exact timestamps**: Using `clip.with_start(beat_start)` to place each clip at its precise audio beat time
2. **Filling gaps**: Automatically extending adjacent clips to fill any gaps in the timeline
3. **Using CompositeVideoClip**: This allows clips to be positioned at specific times rather than just concatenated

### After the Fix

```
Audio Timeline:    [Beat 1: 0-1.5s] [Gap: 1.5-1.7s] [Beat 2: 1.7-4.3s] [Gap: 4.3-4.5s] ...
New Video:         [Clip 1 ----------extended-----][Clip 2 ------------extended----] ...
                   ✅ Each clip positioned at exact beat timestamp, gaps filled!
```

## Changes Made

### 1. Enhanced `create_final_video()` (Line ~184-280)

**Key improvements:**
- Sort beats by start time to ensure proper timeline order
- Use `clip.with_start(start_time).with_duration(duration)` to position clips exactly
- Track processed beats for gap detection
- Call `_fill_timeline_gaps()` to ensure complete coverage
- Use `CompositeVideoClip` with explicit size parameter

**Before:**
```python
clip = clip.with_start(start_time)  # Position clip
video_clips.append(clip)
# ... later ...
final_video = CompositeVideoClip(video_clips)  # No size specified
```

**After:**
```python
clip = clip.with_start(start_time).with_duration(duration)  # Position + duration
video_clips.append(clip)
processed_beats.append({"start": start_time, "end": end_time, "clip": clip})
# ... fill gaps ...
filled_clips = _fill_timeline_gaps(processed_beats, video_clips, total_duration, target_resolution)
final_video = CompositeVideoClip(filled_clips, size=target_resolution)
```

### 2. Rewrote `create_video_from_smart_clips()` (Line ~410-500)

This function is used by the AI pipeline. Previously it used `concatenate_videoclips()` which just chains clips sequentially.

**Before:**
```python
# Don't set start time - we'll concatenate sequentially
video_clips.append(clip)
# ... later ...
final_video = concatenate_videoclips(video_clips, method="compose")
```

**After:**
```python
# CRITICAL FIX: Position clip at exact beat timestamp
clip = clip.with_start(beat_start).with_duration(beat_duration)
video_clips.append(clip)
processed_beats.append({"start": beat_start, "end": beat_end, "clip": clip})
# ... fill gaps ...
filled_clips = _fill_timeline_gaps(processed_beats, video_clips, total_duration, target_resolution)
final_video = CompositeVideoClip(filled_clips, size=target_resolution)
```

### 3. Added `_fill_timeline_gaps()` helper function (Line ~17-98)

This function ensures there are no gaps in the video timeline:

```python
def _fill_timeline_gaps(
    processed_beats: list[dict],
    video_clips: list[VideoFileClip],
    total_duration: float,
    target_resolution: tuple[int, int],
) -> list[VideoFileClip]:
    """Fill gaps in the timeline to ensure continuous video coverage."""
```

**What it does:**
1. **Gap at start** (before first beat): Extends first clip to start at 0.0s
2. **Gaps between beats**: Extends the previous clip to fill the gap
3. **Gap at end** (after last beat): Extends last clip to end of audio
4. **Logs all gaps** for debugging

**Example:**
```
Beats:     [0.0-1.5s] [gap] [1.7-4.3s] [gap] [4.5-8.0s]
Gaps:                 0.2s             0.2s
After:     [0.0-1.7s (extended)] [1.7-4.5s (extended)] [4.5-8.0s]
```

## Benefits

✅ **Perfect synchronization**: Visuals now match audio beats exactly  
✅ **No gaps**: Every second of audio has a corresponding visual  
✅ **No drift**: Sync is maintained throughout the entire video  
✅ **Better user experience**: Viewers see the right visual at the right moment  
✅ **Automatic gap filling**: No manual intervention needed  

## Testing

To verify the fix works:

```bash
# 1. Generate a storyboard with AI
vo2viz plan audio.mp3 --out ./output --use-ai

# 2. Render the video
vo2viz render ./output/storyboard.json audio.mp3 --output test_sync.mp4

# 3. Check the logs for gap detection:
# You should see messages like:
#   "Gap detected: 1.5s - 1.7s (duration: 0.2s)"
#   "Filled gap by extending previous clip"
#   "Timeline coverage: X clips covering Y.Ys"

# 4. Play the video and verify:
#   - Each visual matches its audio beat
#   - No black frames or gaps
#   - Sync is maintained throughout
```

## Technical Details

### MoviePy Composite vs Concatenate

**CompositeVideoClip** (what we now use):
- Positions clips at specific timestamps
- Allows overlapping (though we don't use that)
- Requires explicit size parameter
- Perfect for timeline-based editing

**concatenate_videoclips** (what we used before):
- Chains clips sequentially: [A][B][C]
- No control over positioning
- Good for simple montages
- Wrong for beat-synced videos

### Why with_start() and with_duration()

```python
clip = clip.with_start(beat_start).with_duration(beat_duration)
```

- `with_start(beat_start)`: Positions clip at exact audio timestamp
- `with_duration(beat_duration)`: Ensures clip lasts exactly as long as the beat
- Both are necessary for perfect sync

### Gap Filling Strategy

We extend clips rather than creating black frames or static images because:
1. Maintains visual flow (no jarring transitions)
2. Simpler implementation (no color clip generation)
3. Often looks natural (many clips work well when extended slightly)

## Future Enhancements

Possible improvements:
- [ ] Add transition effects at beat boundaries
- [ ] Detect large gaps (>1s) and use different filler strategies
- [ ] Allow configurable gap filling (extend vs fade vs crossfade)
- [ ] Add visual indicators when clips are being extended
- [ ] Support for background video layer (always visible, clips overlay on top)

## Related Files

- `src/vo2viz/video_editor/editor.py` - Main video editing logic (MODIFIED)
- `src/vo2viz/ai/pipeline.py` - AI pipeline that calls create_video_from_smart_clips
- `src/vo2viz/commands/render.py` - CLI command that calls create_final_video

---

**Fixed by**: GitHub Copilot  
**Date**: January 11, 2026  
**Impact**: Critical - Fixes core video synchronization issue
