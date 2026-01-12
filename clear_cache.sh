#!/bin/bash
# Quick cache clearing script

echo "🗑️  Clearing all caches..."
echo ""

# Clear YouTube search cache
echo "Clearing YouTube searches..."
rm -rf output*/cache/yt_search_*.json data/cache/yt_search_*.json 2>/dev/null
echo "  ✓ YouTube search cache cleared"

# Clear downloaded videos
echo "Clearing cached videos..."
rm -rf output*/cache/videos/ data/cache/*.mp4 2>/dev/null
echo "  ✓ Video cache cleared"

# Clear transcript cache
echo "Clearing transcripts..."
rm -rf output*/cache/transcript_*.json data/cache/transcript_*.json 2>/dev/null
echo "  ✓ Transcript cache cleared"

# Clear meme database
echo "Clearing meme database..."
rm -rf ~/.cache/vo2viz/ 2>/dev/null
echo "  ✓ Meme database cleared"

echo ""
echo "✅ All caches cleared! Next run will fetch fresh data."
