# 🚫 Video Blacklist System

## Problem
Some videos keep getting selected but have timing issues or are overused:
- **Oprah "you get a car"** - AI keeps choosing it but can't find the right moment
- **Charlie Bit My Finger** - Overused in every video
- Other viral classics that don't fit the context

## Solution
A permanent blacklist system that blocks specific videos from ever being selected.

## How It Works

### 1. **Video ID Blacklist**
Blocks specific videos by their YouTube ID:
```python
BLACKLISTED_VIDEO_IDS = {
    "pviYWzu0dzk",  # Oprah "you get a car"
    # Add more here
}
```

### 2. **Title Pattern Blacklist**
Blocks any video whose title contains these phrases:
```python
BLACKLISTED_PATTERNS = [
    "oprah you get a car",
    "oprah car giveaway",
    # Add more here
]
```

## Quick Start

### View Current Blacklist
```bash
python blacklist_manager.py show
```

### Block a Specific Video
```bash
# Find the video_id from clip_selections.json
python blacklist_manager.py add-id pviYWzu0dzk "wrong timing"

# Then clear cache and re-run
vo2viz clear-cache --all
```

### Block by Title Pattern
```bash
python blacklist_manager.py add-pattern "charlie bit my finger" "overused"
```

## Step-by-Step: How to Block a Bad Video

### Step 1: Find the Bad Video
Look in your output directory's `clip_selections.json`:
```json
{
  "video_id": "pviYWzu0dzk",
  "video_title": "Oprah you get a car",
  "video_url": "https://www.youtube.com/watch?v=pviYWzu0dzk",
  ...
}
```

### Step 2: Add to Blacklist
**Option A: Use the Manager Script**
```bash
python blacklist_manager.py add-id pviYWzu0dzk "timing issues"
```

**Option B: Manual Edit**
Edit `src/vo2viz/ai/smart_segmenter.py`:
```python
BLACKLISTED_VIDEO_IDS = {
    "pviYWzu0dzk",  # Oprah "you get a car" - timing issues
    "dQw4w9WgXcQ",  # Rick Roll - overused
    # Add your video ID here
}
```

### Step 3: Clear Cache
```bash
vo2viz clear-cache --all
```

### Step 4: Re-run Pipeline
```bash
vo2viz smart audioReal.mp3 --out output_fresh
```

## What Happens Now?

### During Search Results Filtering
```
🔍 Found 10 search results
🚫 Blacklisted video ID: pviYWzu0dzk - Oprah you get a car
✅ 9 videos remaining after filtering
```

### If Somehow Selected (Double-Check)
```
❌ BLACKLISTED VIDEO SELECTED: pviYWzu0dzk
⚠️ Confidence reduced to 0.1
```

## Pre-Blacklisted Videos

Already blocked:
- ✅ **Oprah "you get a car"** (`pviYWzu0dzk`) - Timing issues, overused

## Common Videos to Consider Blacklisting

### Overused Classics
```bash
# Charlie Bit My Finger
python blacklist_manager.py add-pattern "charlie bit my finger"

# Numa Numa
python blacklist_manager.py add-pattern "numa numa"

# Keyboard Cat
python blacklist_manager.py add-pattern "keyboard cat"

# Nyan Cat (if overused)
python blacklist_manager.py add-pattern "nyan cat"
```

### Problematic Memes
```bash
# Rick Roll (if you don't want it)
python blacklist_manager.py add-id dQw4w9WgXcQ "overused"

# Harlem Shake (if overused)
python blacklist_manager.py add-pattern "harlem shake"
```

## Temporary vs Permanent Blacklist

### Temporary (This Run Only)
- Clear cache before running: `vo2viz clear-cache --all`
- Different search queries will find different videos

### Permanent (Forever)
- Add to blacklist in code
- Video will NEVER be selected again
- Even if search results include it

## Blacklist Priority

The system filters in this order:
1. **Search Results** → Remove blacklisted videos
2. **AI Selection** → Choose from remaining videos
3. **Validation** → Double-check no blacklisted video was picked
4. **Final Output** → Only non-blacklisted videos used

## Debugging

### Check if Video Was Filtered
Look for logs:
```
INFO: 🚫 Blacklisted video ID: pviYWzu0dzk - Oprah you get a car
INFO: Filtered 1 blacklisted videos, 9 remaining
```

### Check if Video Somehow Got Through
Look for errors:
```
ERROR: ❌ BLACKLISTED VIDEO SELECTED: pviYWzu0dzk
```

### If Blacklist Isn't Working
1. Check the video ID is correct (case-sensitive)
2. Make sure you cleared cache: `vo2viz clear-cache --all`
3. Check logs for filtering messages
4. Verify `smart_segmenter.py` was edited correctly

## Alternative: Improving Instead of Blocking

Before blacklisting, consider:

### 1. Better Search Queries
Instead of blocking Oprah, improve the query:
```python
# BAD: Generic
"oprah car meme"

# GOOD: Specific
"crowd reaction everyone gets gift surprise"
```

### 2. Better Timestamp Hints
Add specific moment in clip description:
```python
"ideal_moment": "at 0:03 when Oprah shouts YOU GET A CAR"
```

### 3. Use Alternatives
AI suggests alternative clips - maybe one works better?

## Best Practices

✅ **DO:**
- Block videos with consistent timing issues
- Block overused memes that hurt video quality
- Use patterns for title variations (e.g., "oprah car")

❌ **DON'T:**
- Block videos just because AI picked once (might work elsewhere)
- Block entire categories (too broad)
- Forget to clear cache after adding to blacklist

## Summary

The Oprah "you get a car" video is now **permanently blacklisted**:
- ✅ Filtered from search results automatically
- ✅ Double-checked during validation
- ✅ Will never appear in your videos again

Run this to apply:
```bash
vo2viz clear-cache --all
vo2viz smart audioReal.mp3 --out output_no_oprah
```

No more Oprah! 🎉
