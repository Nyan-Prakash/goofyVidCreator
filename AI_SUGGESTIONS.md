# 🤖 AI-Powered Video Suggestions

## Overview

The new AI feature uses OpenAI (GPT-4) to analyze your voiceover transcript and generate **contextually relevant, funny video suggestions** instead of random keyword-based searches.

## How It Works

### Before (Keyword-based):
```
Voiceover: "This is a boring sounding voiceover"
Search: "sounding voiceover guy doing b roll footage"
Result: ❌ Random, often irrelevant videos
```

### After (AI-powered):
```
Voiceover: "This is a boring sounding voiceover"
AI Analysis: "Show someone dramatically falling asleep at a desk or yawning"
Search: "person falling asleep at desk funny"
Result: ✅ Contextually relevant and funny!
```

## Setup

### 1. Get an OpenAI API Key

1. Go to https://platform.openai.com/api-keys
2. Create a new API key
3. Copy it

### 2. Add to .env file

Edit `.env` and add your key:

```bash
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx
```

Or set it in your shell:

```bash
export OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx
```

## Usage

### Enable AI suggestions when creating storyboard:

```bash
source .venv/bin/activate

vo2viz plan audio.mp3 \
  --out ./output \
  --niche finance \
  --use-ai \
  --openai-api-key YOUR_KEY
```

Or with environment variable:

```bash
export OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx

vo2viz plan audio.mp3 --out ./output --niche finance --use-ai
```

### Then render as usual:

```bash
vo2viz render output/storyboard.json audio.mp3 --output final_video.mp4
```

## What the AI Does

For each segment of your voiceover, the AI:

1. **Analyzes the context** - Understands what's being said and the tone
2. **Suggests relevant visuals** - Proposes specific video clips that would work
3. **Generates search queries** - Creates YouTube search terms to find those clips
4. **Identifies punchlines** - Suggests funny cutaways for comedic moments
5. **Provides reasoning** - Explains why each suggestion makes sense

### Example AI Response

**Input:**
```
Voiceover: "The guy is doing a backflip and getting free bread for doing so"
Tone: emphasis
Is Punchline: No
```

**AI Output:**
```json
{
  "primary_suggestion": {
    "description": "Person doing a backflip in slow motion",
    "search_query": "backflip slow motion parkour",
    "reasoning": "Directly matches the action described, shows athletic feat",
    "visual_style": "action sports"
  },
  "alternative_suggestions": [
    {
      "description": "Someone catching bread or food flying through air",
      "search_query": "catching food slow motion funny",
      "reasoning": "Emphasizes the 'free bread' reward aspect humorously"
    }
  ],
  "cutaway_suggestion": {
    "description": "Bread raining from sky or bread explosion",
    "search_query": "bread flying through air meme",
    "cutaway_style": "absurd"
  }
}
```

## Benefits

✅ **Contextually Relevant** - Videos actually match what's being said
✅ **Funnier Results** - AI understands humor and suggests comedic clips
✅ **Better Storytelling** - Visuals enhance the narrative
✅ **Time-Saving** - No manual editing of search queries
✅ **Smarter Punchlines** - Identifies and enhances comedic moments

## Cost

OpenAI API pricing (as of 2026):
- **GPT-4o**: ~$0.005 per 1000 tokens
- **Typical 20-second video**: ~4-5 beats × ~500 tokens each = **~$0.01-0.02 per video**

Very affordable for the quality improvement!

## Comparison

### Without AI (Default):
```bash
vo2viz plan audio.mp3 --out ./output --niche finance
```
- Uses keyword extraction
- Generic b-roll searches
- Hit-or-miss relevance
- Fast, no extra cost

### With AI:
```bash
vo2viz plan audio.mp3 --out ./output --niche finance --use-ai
```
- Uses GPT-4o analysis
- Contextual, funny suggestions
- High relevance
- Slightly slower, ~$0.01-0.02 cost

## Advanced Options

### Use different AI model:

Currently uses `gpt-4o` by default. You can modify this in `src/vo2viz/ai/suggestions.py`:

```python
suggester = AIVideoSuggester(openai_api_key, model="gpt-4-turbo")
```

### Customize the prompt:

Edit the prompt in `_build_prompt()` method to adjust the AI's behavior.

## Example Workflow

```bash
# 1. Set API keys
export YOUTUBE_API_KEY=your_youtube_key
export OPENAI_API_KEY=your_openai_key

# 2. Create AI-enhanced storyboard
vo2viz plan my_narration.mp3 \
  --out ./output \
  --niche tech \
  --use-ai \
  --cutaway-level high

# 3. Review AI suggestions
cat output/storyboard.md

# 4. Render video
vo2viz render output/storyboard.json my_narration.mp3 \
  --output ai_enhanced_video.mp4

# Done! Much better video clips! 🎉
```

## Troubleshooting

### "OpenAI API key required"
Set your key: `export OPENAI_API_KEY=sk-...`

### "AI suggestions failed"
- Check your API key is valid
- Ensure you have API credits
- Falls back to keyword-based search automatically

### Still getting random videos?
- Make sure you used `--use-ai` flag
- Check that OpenAI API key was loaded
- Look for "Using AI" message in output

## Tips

1. **Combine with niche**: Use both AI and niche packs for best results
   ```bash
   vo2viz plan audio.mp3 --niche finance --use-ai
   ```

2. **Review before rendering**: Check `storyboard.json` to see AI suggestions

3. **Iterate**: If results aren't perfect, the AI learns from context - try adjusting your voiceover script

4. **Cost control**: Use `--use-ai` only for final renders if cost is a concern

---

**Result**: Videos with clips that actually make sense and enhance your content! 🎬✨
