#!/bin/bash
# Simple one-liner test - just copy and paste this!

echo "🎬 Testing video render with 3 videos at 720p..."
echo ""

source .venv/bin/activate && \
vo2viz render output/storyboard.json audio.mp3 \
  --output test_video.mp4 \
  --resolution 1280x720 \
  --max-downloads 3

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Success! Your video is ready: test_video.mp4"
    echo ""
    echo "To create full quality version:"
    echo "  vo2viz render output/storyboard.json audio.mp3 --output final_video.mp4"
else
    echo ""
    echo "❌ Error occurred. Check the messages above."
fi
