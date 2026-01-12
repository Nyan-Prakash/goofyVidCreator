# 🗑️ Cache Management

## Quick Commands

### Clear Everything (Recommended)
```bash
# Option 1: Python CLI (shows detailed stats)
python3 -m vo2viz clear-cache --all

# Option 2: Shell script (fast)
./clear_cache.sh

# Option 3: Python script (most verbose)
python3 clear_cache.py
```

### Clear Specific Caches

```bash
# Clear only downloaded videos (frees most space)
python3 -m vo2viz clear-cache --videos

# Clear YouTube search results
python3 -m vo2viz clear-cache --searches

# Clear transcripts (will re-transcribe on next run)
python3 -m vo2viz clear-cache --transcripts

# Clear meme database
python3 -m vo2viz clear-cache --meme-db

# Combine multiple
python3 -m vo2viz clear-cache --videos --searches
```

## What Gets Cached?

### 1. **YouTube Search Results** (~KB per search)
- Location: `output*/cache/yt_search_*.json`
- Why: Avoid re-searching YouTube for same queries
- **Clear when:** Getting same old clips, want fresh results

### 2. **Downloaded Videos** (~MB-GB per video)
- Location: `output*/cache/videos/`, `data/cache/*.mp4`
- Why: Avoid re-downloading same videos
- **Clear when:** Freeing disk space, want different clips

### 3. **Transcripts** (~KB per audio file)
- Location: `output*/cache/transcript_*.json`
- Why: Avoid re-transcribing with Whisper
- **Clear when:** Audio file changed, want different segmentation

### 4. **Meme Database** (~MB)
- Location: `~/.cache/vo2viz/extended_meme_database.json`
- Why: Stores scraped meme metadata
- **Clear when:** Database corrupted or outdated

## When to Clear Cache?

### 🔴 **Always clear** when:
- Getting same old clips repeatedly (Oprah, Charlie, etc.)
- Testing new scoring/ranking changes
- Clips don't match the audio content

### 🟡 **Sometimes clear** when:
- Free up disk space (clear `--videos`)
- YouTube has new content for your queries
- Weekly refresh for fresh recommendations

### 🟢 **Rarely clear** when:
- Transcripts are working fine (keeps `--transcripts`)
- Just tweaking output formats

## Disk Space Usage

Typical cache sizes:
- **Searches:** 1-10 MB (hundreds of searches)
- **Videos:** 50-500 MB (10-50 videos)
- **Transcripts:** 0.1-5 MB (JSON text)
- **Meme DB:** 1-5 MB (extended database)

**Total:** 50-500 MB typically

## Auto-Clear on Each Run

If you want fresh data every time, add this to your script:

```bash
#!/bin/bash
# Always clear cache before running
python3 -m vo2viz clear-cache --all

# Then run pipeline
python3 -m vo2viz.ai.pipeline audio.mp3 --output output_fresh
```

## Troubleshooting

### "Permission denied" errors
```bash
# Fix permissions
chmod +x clear_cache.sh clear_cache.py
```

### Cache not clearing
```bash
# Manual nuclear option
rm -rf output*/cache/ data/cache/ ~/.cache/vo2viz/
```

### Want to keep transcripts but clear videos
```bash
# Selective clearing
python3 -m vo2viz clear-cache --videos --searches --meme-db
# (skips --transcripts)
```
