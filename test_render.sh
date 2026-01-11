#!/bin/bash

# 🎬 Quick Test Script for Video Rendering
# This script will test the new render functionality with your existing files

echo "🎬 GoofyVidCreator - Video Rendering Test"
echo "=========================================="
echo ""

# Check if required files exist
if [ ! -f "audio.mp3" ]; then
    echo "❌ Error: audio.mp3 not found!"
    echo "Please ensure you have an audio file to process."
    exit 1
fi

if [ ! -f "output/storyboard.json" ]; then
    echo "❌ Error: output/storyboard.json not found!"
    echo "Please run the planning step first:"
    echo "  vo2viz plan audio.mp3 --out ./output --niche finance"
    exit 1
fi

echo "✅ Found audio.mp3"
echo "✅ Found output/storyboard.json"
echo ""

# Ask user for confirmation
echo "This will:"
echo "  1. Download the top 3 videos from YouTube (cached)"
echo "  2. Extract clips matching your voiceover timing"
echo "  3. Create final_video.mp4 at 720p resolution"
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Cancelled."
    exit 0
fi

echo ""
echo "🚀 Starting render process..."
echo ""

# Run the render command
# Using 720p and limiting to 3 downloads for faster testing
python3 -m vo2viz render \
    output/storyboard.json \
    audio.mp3 \
    --output final_video.mp4 \
    --resolution 1280x720 \
    --fps 30 \
    --max-downloads 3 \
    --cache-dir data/cache

# Check if successful
if [ $? -eq 0 ]; then
    echo ""
    echo "🎉 Success!"
    echo ""
    echo "Your video is ready: final_video.mp4"
    echo ""
    echo "To create a full-quality version:"
    echo "  vo2viz render output/storyboard.json audio.mp3 -r 1920x1080"
else
    echo ""
    echo "❌ Render failed. Check the error messages above."
    echo ""
    echo "Common issues:"
    echo "  - Internet connection required for downloads"
    echo "  - ffmpeg must be installed (brew install ffmpeg)"
    echo "  - Some videos may have download restrictions"
fi
