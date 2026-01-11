# 🎯 Quick Start: AI-Enhanced Videos

## What Changed?

Instead of random keyword searches, the AI now:
- **Understands your narration** context
- **Suggests funny, relevant clips** that match what you're saying
- **Creates smart search queries** to find those specific clips

## How to Use

### 1. Add your OpenAI API key to `.env`:

```bash
# Edit .env file
OPENAI_API_KEY=sk-proj-your-key-here
YOUTUBE_API_KEY=your-youtube-key-here
```

### 2. Create storyboard with AI:

```bash
source .venv/bin/activate

# With AI suggestions (recommended!)
vo2viz plan audio.mp3 --out ./output --niche finance --use-ai

# Without AI (old way - random clips)
vo2viz plan audio.mp3 --out ./output --niche finance
```

### 3. Render as usual:

```bash
vo2viz render output/storyboard.json audio.mp3 --output final_video.mp4
```

## Example

**Your voiceover:** "The guy is doing a backflip and getting free bread for doing so"

### Without AI ❌
- Searches: "guy doing backflip bread"
- Finds: Random videos, maybe unrelated clips

### With AI ✅
- AI suggests: "Person doing parkour backflip" + "Bread catching in slow motion"
- Searches: "backflip parkour slow motion" + "catching bread funny"
- Finds: Perfect, relevant, funny clips!

## Cost

Very cheap! ~$0.01-0.02 per 20-second video using GPT-4o.

## Try It Now!

```bash
# 1. Activate environment
source .venv/bin/activate

# 2. Set your OpenAI key in .env (edit the file)
nano .env

# 3. Run with AI
vo2viz plan audio.mp3 --out ./output --niche finance --use-ai

# 4. Render
vo2viz render output/storyboard.json audio.mp3 --output ai_video.mp4

# 🎉 Watch your improved video!
open ai_video.mp4
```

See [AI_SUGGESTIONS.md](AI_SUGGESTIONS.md) for full documentation.
