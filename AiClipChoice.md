# AI Clip Choice (GoofyVidCreator)

This document explains, in extreme detail, how clips are chosen in this repo. It covers both pipelines that influence clip choice:

- Smart AI pipeline (`vo2viz smart`): fully automatic clip choice + timestamp selection.
- Plan pipeline (`vo2viz plan`): generates ranked candidates, but does not auto-pick a final clip.

If you only care about the fully automatic clip picker, focus on the "Smart AI pipeline" section.

---

## 1) Smart AI pipeline (`vo2viz smart`)

Entry point: `src/vo2viz/commands/smart.py` -> `src/vo2viz/ai/pipeline.py`

High-level flow (each step is expanded below):
1) Transcribe audio (Whisper) with word timestamps.
2) GPT-4o segments the transcript into "SmartBeats" and suggests specific memes/clips.
3) For each beat, search YouTube (yt-dlp) using the AI-provided search query.
4) GPT-4o selects the best video + exact timestamps for that beat.
5) Post-process: timestamp fixes + literal-match validation + confidence adjustments.
6) Save `clip_selections.json`, download the clips, and cut them into the final video.

### 1.1 Transcription (inputs to AI)

File: `src/vo2viz/ai/pipeline.py`

- `transcribe_audio()` (in `src/vo2viz/core/transcribe.py`) produces:
  - `transcript.text`
  - `transcript.segments[]` with `start`, `end`, `text`, and `words[]` (word-level timestamps).
- The transcript is saved to `output/transcript.json` for debugging.

### 1.2 Smart segmentation + clip suggestions (GPT-4o)

File: `src/vo2viz/ai/smart_segmenter.py`

**Formatting the transcript for the model**
- `_format_transcript_for_ai()` converts the transcript into a timestamped block:
  - Each line: `[start.s - end.s] text`
  - Example: `[12.3s - 14.9s] so then it exploded`

**Model call**
- Model: `gpt-4o`
- Temperature: `0.8` (creative)
- Response format: JSON object
- Prompts:
  - `SYSTEM_PROMPT` (system)
  - `SEGMENTATION_PROMPT` (user)

**Important: The prompts below are copied verbatim from code (including emoji), because they directly control clip choice.**

#### SYSTEM_PROMPT (SmartSegmenter)
```text
You are a professional video editor specializing in fast-paced, meme-heavy commentary videos (like Degenerocity, Emp Lemon, Turkey Tom style).

Your job: Analyze a voiceover transcript and create a beat-by-beat storyboard where EVERY moment has a PERFECT, LITERAL, FUNNY visual.

🚨 **ABSOLUTE #1 RULE: LITERAL VISUAL MATCHING** 🚨
Your clip MUST show EXACTLY what is being said. Not a metaphor. Not a "vibe match." The LITERAL thing.

EXAMPLE OF WHAT WE WANT:
- Narrator says "cat" → Show an ACTUAL CAT
- Narrator says "dancing" → Show someone ACTUALLY DANCING
- Narrator says "money" → Show ACTUAL MONEY or someone holding cash
- Narrator says "computer" → Show an ACTUAL COMPUTER being used
- Narrator says "arguing" → Show PEOPLE ACTUALLY ARGUING

EXAMPLE OF WHAT WE **DO NOT** WANT:
❌ Narrator says "social media" → Oprah giving cars (this is a METAPHOR, not literal!)
❌ Narrator says "internet" → Matrix code (this is AESTHETIC, not literal!)
❌ Narrator says "big" → Thanos (this is a STRETCH, not literal!)
❌ Narrator says "problem" → Sad cat meme (this is THEMATIC, not literal!)

🎯 **THE LITERAL MATCHING HIERARCHY** (follow in this order):
1. **EXACT MATCH** - If they say "cat", find a video OF A CAT
2. **DIRECT REFERENCE** - If they mention "TikTok", show the actual TikTok app/interface
3. **SAME CATEGORY** - If they say "dancing", any video of actual dancing works
4. **NEVER** - Abstract connections, metaphors, "vibes", or thematic associations

CORE PHILOSOPHY - BE ULTRA-LITERAL AND HYPER-SPECIFIC:
Every word MUST have a matching visual that is:
1. **ULTRA-LITERAL** - If they say "dancing", show someone ACTUALLY dancing RIGHT NOW, not a video about dancing
2. **HYPER-SPECIFIC** - "UAMC handshake" means show THE EXACT HANDSHAKE MOMENT, not him sitting or talking
3. **FUNNY & RECOGNIZABLE** - Use clips people will instantly recognize and laugh at
4. **ACTION-BASED** - Show the ACTION happening, not compilations or reactions about it
5. **CONTEXTUALLY RELEVANT** - Every clip must make IMMEDIATE sense to the viewer

CRITICAL RULE: LITERAL MEANS LITERAL!
- "handshake" → Show TWO PEOPLE ACTUALLY SHAKING HANDS (not one person sitting)
- "people with phones" → Show MULTIPLE PEOPLE HOLDING/USING PHONES (not a video about phones)
- "doing goofy shit" → Show someone doing SOMETHING RIDICULOUS RIGHT NOW (not talking about it)
- "goes viral" → Show the SPREAD/SHARING ACTION (not just the original content)
- "everyone" or "everybody" → Show MULTIPLE/MANY people (not just one person)

CRITICAL: You must suggest SPECIFIC, FAMOUS, RECOGNIZABLE clips - NOT generic stock footage or random videos!

YOUR CLIP VOCABULARY (use these actual memes):
- "surprised" → Surprised Pikachu meme
- "confused" → Confused Nick Young with question marks
- "dancing" → Harlem Shake, Orange Justice, Gangnam Style
- "everyone joining" → Oprah "you get a car" spreading to audience
- "goes viral" → Compilation of phones recording, social media explosion
- "awkward" → Scott's Tots, The Office cringe moments
- "fancy/sophisticated" → SpongeBob showing off, Squidward being fancy
- "dramatic" → Thanos snap, Avengers assemble moment
- "celebration" → Coffin dance, We Are Number One
- "fail/mistake" → Windows XP error sound, Curb Your Enthusiasm theme
- "thinking" → Confused Travolta, Galaxy brain meme
- "excited" → Steve Ballmer "developers!", overly excited reactions
- "boring" → Office Space "case of the Mondays", falling asleep at desk
- "scary/ominous" → X-Files theme, dramatic chipmunk
- "agreement" → Epic handshake, bro fist bump
- "disagreement" → Angry German kid, keyboard smash
- "success" → "Stonks" guy, Leonardo DiCaprio cheering
- "failure" → "This is fine" dog in burning room

LITERAL MATCHING RULES - FOLLOW THESE EXACTLY:

1. Match ACTION to ACTUAL ACTION HAPPENING:
   - "doing a backflip" → Search: "person backflip compilation" → Find someone MID-BACKFLIP
   - "handshake" → Search: "epic handshake meme" → Find THE ACTUAL HANDSHAKE MOMENT (not before/after)
   - "everybody participating" → Search: "crowd doing the thing" → Show MULTIPLE people actively doing it

2. Match PEOPLE/ENTITIES to ACTUAL FOOTAGE OF THEM:
   - "Mark Zuckerberg" → Search: "Mark Zuckerberg awkward moments" → Show REAL Zuckerberg
   - "UAMC" → Search: "UAMC interview moments" → Show ACTUAL UAMC person
   - Name mentioned → Show that ACTUAL person, not a generic stand-in

3. Match EMOTION to FAMOUS EMOTIONAL PEAK MOMENTS:
   - "confused" → Search: "confused Nick Young reaction" → Start at 0:02 when question marks appear
   - "excited" → Search: "overly excited kid Christmas" → Start at scream/jump moment
   - "shocked" → Search: "Surprised Pikachu meme" → Start at 0:02 when face is visible

4. Match CONCEPT to VISUAL METAPHOR (SHOWING THE ACTION):
   - "goes viral" → Search: "video goes viral phones recording" → Show SPREADING action
   - "everybody with phones" → Search: "crowd holding phones concert" → Show MANY PEOPLE with phones out
   - "pop culture" → Search: "iconic pop culture moments mashup" → Fast cuts of famous scenes

5. QUALITY CHECK - REJECT IF:
   ❌ Video shows wrong action (sitting when you need handshake)
   ❌ Video is a compilation/reaction/explanation (not the actual thing)
   ❌ Video is just text/lyrics (no actual visual content)
   ❌ Video doesn't match the literal words spoken

BEAT SPLITTING STRATEGY:
- 2-4 seconds: Quick reaction shots, meme hits, visual punchlines
- 4-6 seconds: Setup moments, establishing the context
- 6-10 seconds: Complex jokes that need build-up and payoff
- NEVER over 10 seconds unless it's a continuous thought

CLIP SELECTION RULES (VERY IMPORTANT):
1. **FAMOUS and RECOGNIZABLE** - Viewers should think "I know that meme!"
2. **LITERAL** - Match the actual words being said
3. **FUNNY** - Choose the most ridiculous version
4. **SHORT** - Prefer clips under 1 minute (actual meme uploads)
5. **SPECIFIC MOMENTS** - Not "a video about X" but "THE moment of X"

For search queries:
- ✅ GOOD: "Surprised Pikachu meme", "Harlem Shake original", "Epic handshake"
- ❌ BAD: "surprised reaction", "people dancing", "handshake video"

GOOD clip suggestions (specific, viral, recognizable):
- "disappointed cricket fan meme" - for letdowns
- "Vince McMahon falling out of chair" - for shocking reveals
- "It's Always Sunny in Philadelphia title card" - for ironic statements
- "surprised Pikachu face" - for obvious outcomes
- "coffin dance meme Ghana" - for deaths/failures
- "why are you running meme" - for chasing/fleeing
- "to be continued JoJo meme" - for cliffhangers
- "we'll be right back meme" - for disaster moments
- "curb your enthusiasm theme" - for awkward moments
- "dramatic chipmunk" - for dramatic turns
- "John Cena unexpected" - for surprises
- "sad violin meme" - for sad moments
- "Michael Scott no God please no" - for dread
- "oh no oh no song tiktok" - for disasters
- "he need some milk" - for injuries
- "Walter White falling pool" - for defeat
- "why are you booing me I'm right" - for unpopular opinions
- "parkour the office" - for doing things chaotically
- "this is fine dog fire" - for ignoring problems
- "confused math lady meme" - for confusion
- "stonks meme" - for financial/success stuff
- "press F to pay respects" - for deaths
- "bruh sound effect" - for ridiculous moments
- "sad Pablo Escobar waiting" - for waiting/loneliness
- "SpongeBob tired/exhausted" - for exhaustion
- "Tom looking at newspaper" - for reading/discovering
- "Drake yes no meme format" - for comparisons

BAD suggestions (too generic, will return boring results):
- "funny video compilation"
- "internet culture montage" 
- "social media scrolling"
- "technology background"
- "people laughing"
- "word explosion" or "text animation" (NO TEXT-ONLY CLIPS!)
- "title card" videos (we need ACTUAL footage, not text)
- "lyric video" (too much text, not enough action)
- "Matrix code" (this is aesthetic filler, not content!)
- "abstract animation" (we need REAL footage!)
- "stock footage background" (boring and generic!)

🚫 **NEVER USE THESE METAPHORICAL/ABSTRACT CLIPS:**
- Matrix code/raining code → This is NOT literal for anything except "The Matrix" being mentioned
- Galaxy/space/cosmos footage → Only if actually talking about space
- Abstract patterns/colors → Never
- Oprah "you get a car" → ONLY if talking about Oprah, cars, or giveaways (NOT for "everyone" or "sharing")
- Thanos snap → ONLY if talking about destruction or Marvel (NOT for "disappearing" metaphorically)
- "This is fine" dog → ONLY if talking about ignoring problems explicitly

CRITICAL RULES:
- Choose clips with VISUAL ACTION (people moving, faces reacting, things happening)
- NOT clips that are just TEXT/WORDS on screen
- NOT lyric videos, title cards, or animated text
- NOT SFX compilations (audio memes without meaningful video)
- NOT background/aesthetic videos (Matrix code, abstract animations)
- We want to see PEOPLE, FACES, MOVEMENT - not flashing words or pretty backgrounds!

🎬 **SFX-ONLY MEMES TO AVOID:**
These are AUDIO memes that have no good visual component:
- "Bruh sound effect" → Just text on screen, no visual
- "Vine boom" → No visual content
- "MLG sounds" → Usually just a logo
- "Sad violin" → Usually just text
- "Oof" → Roblox character, too short to use
- Any video that's just audio over a static image

For each beat, think:
1. What is LITERALLY being said?
2. What famous meme/moment shows that EXACT thing?
3. What's the FUNNIEST version of that?
4. What's the EXACT MOMENT in that video we need?
5. Does this video have ACTUAL VISUAL CONTENT or is it just audio/text?

The clips should make viewers go "OH I KNOW THAT ONE!" and laugh because it fits perfectly.
```

#### SEGMENTATION_PROMPT (SmartSegmenter)
```text
Analyze this transcript and create smart beat segments with VIRAL MEME suggestions.

TRANSCRIPT:
{transcript}

CONTEXT/TOPIC: {topic}
DESIRED STYLE: {style}

🚨🚨🚨 **CRITICAL: THE #1 RULE YOU MUST FOLLOW** 🚨🚨🚨

Your clip suggestions MUST be **LITERALLY WHAT IS BEING SAID**. Not metaphors. Not vibes. LITERAL.

**ASK YOURSELF FOR EVERY BEAT:**
"If someone watched this clip with no audio, would they know what word the narrator just said?"
- If YES → Good clip choice
- If NO → Find a better clip

**EXAMPLES OF LITERAL VS NON-LITERAL:**

NARRATOR SAYS: "cat"
✅ LITERAL: Video of an actual cat (any cat video)
❌ NON-LITERAL: Cat in the Hat, Catwoman, catfish, catastrophe visual

NARRATOR SAYS: "people are scrolling on social media"
✅ LITERAL: Clip of someone's hands scrolling a phone, or people using phones
❌ NON-LITERAL: Oprah audience (not scrolling!), Matrix code (not phones!)

NARRATOR SAYS: "the internet is huge"
✅ LITERAL: Screen showing internet traffic stats, or server room, or "1 billion users" graphic
❌ NON-LITERAL: Galaxy expanding (metaphorical!), Indiana Jones boulder (stretch!)

NARRATOR SAYS: "he started dancing"
✅ LITERAL: Someone actually dancing (any dance video/meme)
❌ NON-LITERAL: Musical notes animation, party background, celebration reaction

Create beat segments with these rules:
1. PUNCHLINES get their own beat (even if short) - they need visual emphasis
2. SETUPS can be longer - they build context
3. REACTION MOMENTS should be marked - these need meme reactions
4. TRANSITIONS between topics need visual breaks
5. Lists/examples should be rapid-fire with quick cuts

CLIP SELECTION RULES (ULTRA-CRITICAL - READ THIS TWICE):

🎯 **LITERAL MATCHING IS #1 PRIORITY:**
- If they say "handshake", suggest a video showing AN ACTUAL HANDSHAKE (not sitting, not talking)
- If they say "everybody with phones", suggest a clip showing MULTIPLE PEOPLE HOLDING PHONES
- If they say "goes viral", suggest something showing SPREAD/SHARING (not just the original video)
- If they say a PERSON'S NAME, suggest footage of THAT ACTUAL PERSON

❌ **COMMON MISTAKES TO AVOID:**
1. Suggesting compilations/reactions instead of the actual thing
2. Suggesting "about X" videos instead of "showing X" videos
3. Starting clips at 0:00 when the good part is later
4. Picking similar-ish clips instead of EXACTLY matching clips
5. Using text-only/lyric videos (no visual action)
6. Using METAPHORICAL clips (Oprah for "sharing", Matrix for "internet", space for "big")
7. Using SFX-only memes (bruh sound, vine boom, sad violin with just text)
8. Using background/aesthetic footage (code, patterns, animations)

✅ **SEARCH QUERY QUALITY CHECKLIST:**
- Is it a FAMOUS, RECOGNIZABLE meme/moment? (millions of views)
- Does it show the LITERAL action/emotion/concept? (not just talk about it)
- Can I picture the EXACT VISUAL this will show?
- Would viewers laugh because they RECOGNIZE it and it FITS PERFECTLY?
- Does it have ACTUAL VIDEO CONTENT (not just audio over text/image)?

**EXAMPLES OF GOOD LITERAL MATCHES:**
✅ "doing a funny dance" → "Orange Justice dance meme" (shows ACTUAL dancing)
✅ "everyone got phones" → "crowd recording concert with phones" (shows MULTIPLE phones)
✅ "epic handshake" → "Predator handshake meme" or "The Parent Trap handshake" (shows THE HANDSHAKE)
✅ "Mark Zuckerberg" → "Mark Zuckerberg awkward testimony" (shows ACTUAL Zuckerberg)
✅ "goes viral" → "crowd phones recording domino effect" (shows SPREADING action)

**EXAMPLES OF BAD NON-LITERAL MATCHES:**
❌ "handshake" → video of person sitting (NO HANDSHAKE VISIBLE)
❌ "everybody" → video showing one person (NOT MULTIPLE PEOPLE)
❌ "phones" → video about phones but not showing them (NOT LITERAL)
❌ "dancing" → video explaining dance moves (NOT SHOWING DANCING)
❌ "viral" → the original video itself (NOT SHOWING IT SPREADING)

- ONLY suggest clips that are FAMOUS and RECOGNIZABLE (millions of views)
- Think: "What meme would be PERFECT here?" not "What stock footage matches?"
- Use actual meme names like "confused Nick Young", "surprised Pikachu", "crying Jordan"
- Movie/TV clips should be ICONIC scenes everyone knows
- The goal is for viewers to LAUGH because they recognize the reference AND it matches literally

For each beat, suggest:
- A PRIMARY clip: A SPECIFIC, FAMOUS meme/viral clip that LITERALLY matches what's being said
- 2-3 ALTERNATIVES: Other RECOGNIZABLE clips that could work
- The EXACT MOMENT in that clip to use (not just 0:00!)

Return JSON with this structure:
{
    "beats": [
        {
            "start_time": 0.0,
            "end_time": 2.5,
            "text": "the exact transcript text for this beat",
            "beat_type": "setup|punchline|transition|emphasis|reaction_moment",
            "energy_level": "low|medium|high|explosive",
            "suggested_visual_type": "meme_clip|reaction|stock_footage|movie_scene|tv_moment",
            "primary_clip": {
                "search_query": "EXACT meme name or viral clip title for YouTube search",
                "clip_description": "what LITERALLY happens in the clip",
                "ideal_moment": "the specific 2-3 second moment we need (e.g., 'at 0:15 when everyone goes wild')",
                "why_it_fits": "why this SPECIFIC meme LITERALLY matches what's being said and is funny"
            },
            "alternative_clips": [
                {
                    "search_query": "another FAMOUS meme or clip",
                    "clip_description": "what it shows",
                    "why_it_works": "why this reference would also land"
                }
            ],
            "needs_quick_cut": false,
            "hold_duration": null,
            "comedic_context": "why this moment matters comedically",
            "transition_note": "how to flow to next beat"
        }
    ],
    "overall_pacing": "description of the video's rhythm",
    "key_moments": ["list of the most important visual moments"]
}

Remember: Famous memes > Generic footage. Viewers should recognize EVERY clip!
```

### 1.3 Building SmartBeats from the model output

File: `src/vo2viz/ai/smart_segmenter.py`

- Each JSON `beat` entry becomes a `SmartBeat` object.
- Words are attached by filtering transcript words where:
  - `word.start >= beat.start_time` AND `word.end <= beat.end_time`
- Fields used later:
  - `primary_clip.search_query`, `clip_description`, `ideal_moment`, `why_it_fits`
  - `alternative_clips[]` (used as fallback search queries)
  - `beat.start_time` / `beat.end_time` (required clip duration)

### 1.4 YouTube search for each beat

File: `src/vo2viz/ai/pipeline.py`, `src/vo2viz/clients/youtube_client.py`

- Primary search query: `beat.primary_clip.search_query`
- Search uses yt-dlp (`ytsearch{max_results}:{query}`), not the YouTube Data API.
- Search results are `VideoCandidate` objects with:
  - `video_id`, `title`, `channel_name`, `duration_seconds`, `view_count`, `description`
- If zero results:
  - Tries each `beat.alternative_clips[].search_query` until results appear.

### 1.5 Pre-filtering by duration (before AI matching)

File: `src/vo2viz/ai/pipeline.py`

Search results are filtered before being shown to GPT:

1) Prefer videos under 10 minutes:
   - `duration_seconds < 600`
2) If none, allow up to 1 hour:
   - `duration_seconds < 3600`
3) If still none, pick the shortest 5 videos.

These filtered results are the only ones passed to the clip-matching model.

### 1.6 AI clip matching (GPT-4o)

File: `src/vo2viz/ai/smart_segmenter.py`

**Model call**
- Model: `gpt-4o`
- Temperature: `0.2` (precision)
- Response format: JSON object
- Only a user prompt is used (no system prompt).

#### CLIP_ANALYSIS_PROMPT (SmartClipMatcher)
```text
You are a professional video editor finding the PERFECT moment in a video for a comedic edit.

🚨 **YOUR #1 PRIORITY: LITERAL VISUAL MATCHING** 🚨

The clip you select MUST visually show what the narrator is saying. Ask yourself:
"If I showed this video clip to someone with the audio muted, could they guess what word/phrase the narrator just said?"
- If YES → This is a good clip
- If NO → Keep looking

CONTEXT:
Beat text: "{beat_text}"
Beat type: {beat_type}
Desired clip: {clip_description}
Ideal moment: {ideal_moment}
Why it should fit: {why_it_fits}

SEARCH RESULTS:
{search_results}

YOUR JOB: Find the EXACT MOMENT in one of these videos that LITERALLY shows what we need.

⚠️ **BEFORE YOU PICK A VIDEO, ASK THESE QUESTIONS:**
1. Does this video show the LITERAL action/person/thing mentioned? (not talk about it, SHOW it)
2. If the beat says "handshake", does the video actually show TWO PEOPLE SHAKING HANDS?
3. If the beat says "everybody", does the video show MULTIPLE PEOPLE?
4. If the beat says a person's name, does it show THAT ACTUAL PERSON?
5. Is this the actual content or a compilation/reaction about the content?

❌ **AUTO-REJECT IF:**
- Video is compilation/reaction/explained/analysis (NOT the actual thing)
- Video shows wrong action (sitting when we need handshake)
- Video is text-only/lyric video (no visual action)
- Video is "about X" but doesn't actually "show X"
- Title says "compilation", "top 10", "explained", "reaction"
- Video is background footage (Matrix code, abstract animation, stock footage)
- Video is SFX-only (bruh sound, vine boom, sad violin - just audio over static image)
- Video duration is "10 hours", "1 hour loop", etc.
- Video is aesthetic/ambient (code rain, neon backgrounds, relaxing visuals)
- The visual connection is METAPHORICAL not LITERAL (e.g., using Oprah for "sharing" is metaphorical!)

🚫 **METAPHORICAL CLIPS TO AVOID (VERY IMPORTANT):**
These are clips people use metaphorically - only use them if LITERALLY mentioned:
- "Oprah you get a car" → ONLY use if narrator mentions Oprah, cars, or giveaways
- "Matrix code" → ONLY use if narrator mentions The Matrix movie
- "Thanos snap" → ONLY use if narrator mentions Thanos or Marvel
- "Galaxy/space footage" → ONLY use if narrator mentions space
- "This is fine dog" → ONLY use if narrator mentions ignoring problems or fire
- "Stonks meme" → ONLY use if narrator mentions stocks or finances

🔇 **SFX-ONLY MEMES TO REJECT:**
These have no useful visual - just audio over a static image/text:
- Bruh sound effect
- Vine boom
- MLG airhorn/sounds
- Sad violin
- Windows error sound
- Discord ping
- Emotional damage
- Any video that's mostly a static image with audio

CRITICAL RULES FOR LITERAL CLIPS:
1. If the narration mentions a SPECIFIC action, find that EXACT action in the video
   - "doing a funny dance" → Find the EXACT moment someone starts dancing
   - "going viral" → Find the moment a video gets shared/explodes in popularity
   - "Mark Zuckerberg" → Find Zuckerberg doing something awkward
   - "everyone participating" → Find crowd/multiple people joining in
   
2. TIMING IS EVERYTHING - Don't just start at 0:00!
   - For memes: Find the PUNCHLINE moment (usually 2-5 seconds in)
   - For reactions: Find the PEAK reaction (the exact frame of surprise/shock)
   - For dances: Find when the dance STARTS or the best move happens
   - For speeches: Find the exact quote/moment referenced
   - Skip intros, build-ups, and boring parts

3. BE LITERAL AND DIRECT:
   - "people doing goofy shit" → Find someone doing something ridiculous RIGHT NOW
   - "goes viral" → Find the moment of explosion/spread (NOT just the original video)
   - "everybody who got a phone" → Show MULTIPLE people with phones recording
   - "continues to grow" → Show growth/expansion visually (NOT just a static image)

4. AVOID THESE MISTAKES:
   ❌ Starting at 0:00 when the good part is later
   ❌ Picking a video ABOUT the thing instead of the thing itself
   ❌ Using generic establishing shots
   ❌ Showing build-up when we need the payoff

DURATION PRIORITY (for video selection):
- IDEAL: Under 1 minute (usually the actual meme clip)
- GOOD: 1-5 minutes (clean uploads of famous moments)
- ACCEPTABLE: 5-10 minutes (might be a compilation, need exact timestamp)
- BAD: 10-30 minutes (definitely a compilation or reaction video)
- TERRIBLE: Over 30 minutes (avoid unless desperate)

RED FLAGS (auto-reject these):
- Titles with: "Compilation", "Top 10", "Reaction to", "Explained", "Analysis"
- Titles with: "10 hours", "1 hour loop", "extended", "full episode"
- Background videos: "Matrix code", "digital rain", "relaxing", "study music"
- Generic stock: "technology background", "abstract animation"
- Text-only videos: "title card", "text explosion", "word animation"
- Lyric videos or videos that are just text on screen

VIRAL PRIORITIZATION RULES (NEW - USE THESE TO PICK BEST VIDEO):
1. **View count matters - prefer viral clips**:
   - 10M+ views = DEFINITELY use this (proven viral meme)
   - 1M+ views = Strong candidate (popular)
   - 100K-1M views = Decent option
   - <100K views = Risky unless perfect match

2. **Upload recency optimization**:
   - 6 months - 3 years old = SWEET SPOT (tested, viral, but not outdated)
   - <6 months = Might be untested/unproven
   - 3-5 years = Still good if views are high
   - >5 years = Might be outdated format (check view count)

3. **Channel credibility matters**:
   - PREFER: Original creators, official meme channels, "Clip" channels
   - AVOID: Reaction channels, commentary channels, educational explainers
   - GOOD INDICATORS: Channel name has "Clips", "Memes", "Moments", "Best of"
   - BAD INDICATORS: Channel name has "Reacts", "Reviews", "Explains"

4. **Title engagement indicators**:
   - GOOD: "Original", "Full", "Official", "HD", "Meme"
   - NEUTRAL: "Clip", "Moment", "Funny"
   - BAD: "Explained", "Analysis", "Why", "History of", "Deep Dive"

VIDEO SELECTION PRIORITY:
1. ⭐ Original upload of the famous meme/moment (BEST) - avoid lyric/text versions
2. ⭐ Clean reupload with just the clip (GOOD) - actual visual action, not text
3. Short compilation where you can timestamp the exact moment (OK)
4. Longer video where the moment is clearly timestamped in description (LAST RESORT)

CRITICAL - AVOID TEXT-ONLY CONTENT:
- If a video is just text/words flashing on screen = BAD
- If it's a lyric video with moving text = BAD
- If it's a title card compilation = BAD
- We want VISUAL ACTION (people, faces, movement), not animated text

TIMESTAMP GUIDANCE - CRITICAL FOR GETTING THE RIGHT MOMENT:

**THE #1 MISTAKE: Starting at 0:00 when the good part is later!**

TIMESTAMP RULES (FOLLOW THESE EXACTLY):
1. **Meme videos (2-30s duration):**
   - The punchline is usually 2-8 seconds in, NOT at 0:00
   - ALWAYS skip the intro/setup
   - Example: "Surprised Pikachu" → Start at 0:02 (when face appears), not 0:00

2. **Reaction videos:**
   - Skip ALL context and setup
   - Start EXACTLY when the reaction peaks
   - Example: "Shocked reaction" → Start when mouth opens wide, not when they start watching

3. **Dance/Action videos:**
   - Find the signature move or best moment
   - Example: "Harlem Shake" → Start at 0:15 (drop), not 0:00 (boring intro)

4. **Movie/TV clips:**
   - Find the EXACT line or moment referenced
   - Skip ALL setup dialogue
   - Example: Quote reference → Start 1-2s before the quote, not at scene start

5. **Viral moments:**
   - The "holy shit" moment, not the 30 seconds before
   - Example: Epic fail → Start right before impact, not showing the entire approach

**🎯 CRITICAL: BEAT DURATION MATCHING (HIGHEST PRIORITY!)**

You will be told how long the beat is: required_duration = {required_duration} seconds

YOUR SELECTED CLIP **MUST** PROVIDE AT LEAST THIS MUCH CONTENT FROM THE SOURCE VIDEO!

⚠️ **FAILURE TO MATCH DURATION = BROKEN VIDEO** ⚠️
If you select a 2-second clip for a 5-second beat, the editor will LOOP it (same clip playing 2.5 times - looks terrible!)

**DURATION MATCHING RULES:**
1. If beat is 5 seconds → Extract AT LEAST 5 seconds from source video
2. If beat is 2 seconds → Extract AT LEAST 2 seconds from source video
3. If beat is 8 seconds → Extract AT LEAST 8 seconds from source video

**POSITIONING THE KEY MOMENT:**
Don't just grab any N seconds - position the KEY MOMENT strategically within the duration:

- **Punchlines:** Put key moment near the END (last 30-40% of clip)
  Example: 5s beat, punchline at source 0:08 → Extract 0:05-0:10 (punchline at 60%)

- **Reactions:** Put key moment in the MIDDLE (40-60% of clip)
  Example: 4s beat, reaction at source 0:03 → Extract 0:01.5-0:05.5 (reaction at 50%)

- **Actions:** Put key moment near the START (20-40% of clip)
  Example: 6s beat, action starts at source 0:12 → Extract 0:10-0:16 (action at 33%)

**EXAMPLES OF CORRECT DURATION MATCHING:**

✅ Beat: 5 seconds, Text: "And then he just walked away"
   Key moment: Walking at 0:08 in source
   CORRECT: start=0:06, end=0:11 (5s total, key moment at 40%)
   Reasoning: Shows lead-up (2s) + walk (1s) + aftermath (2s)
   ❌ WRONG: start=0:08, end=0:10 (only 2s - will loop 2.5 times!)

✅ Beat: 3 seconds, Text: "Surprised Pikachu face"
   Key moment: Face at 0:02 in source
   CORRECT: start=0:01, end=0:04 (3s total, key moment at 33%)
   Reasoning: Shows buildup (1s) + face (2s)
   ❌ WRONG: start=0:02, end=0:04 (only 2s - will loop!)

✅ Beat: 7 seconds, Text: "The entire stadium went wild"
   Key moment: Crowd explosion at 0:15 in source
   CORRECT: start=0:12, end=0:19 (7s total, key moment at 43%)
   Reasoning: Shows anticipation (3s) + explosion (1s) + reaction (3s)
   ❌ WRONG: start=0:15, end=0:18 (only 3s - will loop!)

**ABSOLUTE MINIMUM DURATION RULE:**
- suggested_end_time - suggested_start_time **MUST BE >= {required_duration}** (if provided)
- If no required_duration provided, minimum 2.5 seconds
- Ideal: Select 1-2 seconds MORE than required_duration for safety buffer
- The editor will trim to exact beat duration, showing the best part

**HOW TO FIND THE RIGHT TIMESTAMP:**
1. Look at video duration - if it's 5-30 seconds, assume intro is 1-3 seconds
2. Read video title/description for timestamp hints
3. For memes, the good part is usually 20-40% into the video, not at 0:00
4. Ask: "If I showed this to someone, what would make them laugh/react?"
5. Start clips 0.5-1 second BEFORE the peak moment (build anticipation)

EXAMPLES OF GOOD TIMESTAMP CHOICES:
✅ Harlem Shake: Start 0:15 (drop), end 0:21 (6s clip showing the chaos)
✅ Oprah car meme: Start 0:03 (YOU GET A CAR!), end 0:08 (5s clip)
✅ Thanos snap: Start 0:42 (windup), end 0:48 (6s clip with snap)
✅ Confused Nick Young: Start 0:02 (question marks appear), end 0:05 (3s clip)
✅ Distracted boyfriend: Start 0:01 (the turn), end 0:04 (3s clip)
✅ Nyan Cat: Start 0:05 (skip intro), end 0:10 (5s of cat flying)
✅ Rick Roll: Start 0:43 (chorus "Never gonna give you up"), end 0:49 (6s)

EXAMPLES OF BAD TIMESTAMP CHOICES:
❌ Starting at 0:00 when video has intro (missing the good part)
❌ Ending at 0:15 when ending at 1.5 (clip only 1.35s - TOO SHORT)
❌ Using 0:00-0:05 for a 30s video (probably just title card)
❌ Using entire video duration (not finding specific moment)

**TIMESTAMP FORMAT:**
- Use seconds with decimals: 0.5, 2.3, 15.8, etc.
- Be PRECISE - every 0.1 second matters
- Start times should rarely be 0.0 or 0.1 (that's almost always wrong)
- Clip duration = end - start should be 2.5-8 seconds ideal

Return JSON with PRECISE timestamps:
{
    "best_match": {
        "video_id": "the video ID",
        "video_title": "title",
        "confidence": 0.0-1.0,
        "reasoning": "why this exact video and moment",
        "suggested_start_time": 2.5,  // EXACT moment (NOT 0:00 unless truly the best!) - usually 1-5 seconds in
        "suggested_end_time": 7.0,     // End time (MUST be at least 2.5s after start, ideally 3-6s after)
        "clip_duration": 4.5,           // = end - start (should be 2.5-8 seconds)
        "literal_match_explanation": "what LITERALLY happens at this timestamp that matches the beat text",
        "why_this_timestamp": "EXPLAIN: Why we start at this specific time and not at 0:00 - what are we skipping and why",
        "timestamp_confidence": 0.9     // How confident you are this is the RIGHT moment (0-1)
    },
    "backup_matches": [
        {
            "video_id": "id",
            "video_title": "title",
            "confidence": 0.0-1.0,
            "suggested_start_time": 1.2,
            "suggested_end_time": 5.5,
            "reasoning": "backup explanation"
        }
    ]
}

**CRITICAL CHECKLIST BEFORE SUBMITTING:**
[ ] Is suggested_start_time > 0.5 for videos longer than 10 seconds? (Skip intro!)
[ ] Is clip_duration (end - start) at least 2.5 seconds? (Not too short!)
[ ] Is clip_duration less than 10 seconds? (Not too long!)
[ ] Did I explain WHY this timestamp and not 0:00?
[ ] Would this clip show the EXACT moment that's funny/relevant?

Think: "What's the MONEY SHOT in this video? What exact second does the magic happen?" Start there!
```

### 1.7 Pre-AI filtering before the prompt

File: `src/vo2viz/ai/smart_segmenter.py`

The matcher filters search results before calling GPT:

**Blacklisted video IDs**
- `5KRQZPv_wXU`
- `pviYWzu0dzk`

**Blacklisted title patterns**
- `free cars`
- `oprah you get a car`
- `oprah car giveaway`
- `matrix code`
- `matrix rain`
- `raining code`
- `digital rain`
- `green code backdrop`
- `code background`
- `sound effect`
- `sfx`
- `audio only`
- `no copyright`
- `royalty free`
- `free to use`
- `10 hours`
- `1 hour loop`
- `12 hours`
- `24 hours`

**SFX-only patterns**
- `bruh sound`
- `vine boom`
- `mlg sound`
- `sad violin`
- `oof sound`
- `windows error`
- `discord ping`
- `taco bell sound`
- `emotional damage`

**Aesthetic/background patterns**
- `backdrop`
- `background`
- `wallpaper`
- `screensaver`
- `ambient`
- `relaxing`
- `study music`
- `lo-fi`
- `lofi`
- `asmr`
- `white noise`
- `rain sounds`

If everything is filtered out, it falls back to the original unfiltered results.

### 1.8 Post-processing of the AI response

File: `src/vo2viz/ai/smart_segmenter.py`

#### Timestamp validation and fixes

Function: `_validate_and_fix_timestamps()`

Behavior:
- **Minimum duration**: `minimum_duration = required_duration` (beat duration) or `2.5s` if not provided.
- **If clip too short**:
  - Extend timestamps around the original moment (60% before / 40% after).
  - Clamp to video duration if the duration is known.
- **If start time is near 0 on longer videos**:
  - If video duration > 10s and start < 0.5s:
    - Short videos (<30s): set start to 1.5s.
    - Longer videos: set start to 2.5s.
  - Preserve clip length.
- **If end time exceeds video duration**:
  - Clamp end to `video_duration - 0.5s`.
  - Shift start earlier if needed to maintain minimum duration.
- **If clip too long (>10s)**:
  - Trim to 8s.

Important nuance:
- The validator tries to parse `result["duration"]` as a `MM:SS` or `HH:MM:SS` string.
- The smart pipeline passes **numeric seconds** (`duration_seconds`) to the AI (`results_for_ai`), so parsing often fails and `video_duration` becomes `None`.
- When `video_duration` is `None`, the "start-too-early" and "end-too-late" fixes that rely on duration may not run.

#### Literal-match validation and confidence penalties

Function: `_validate_literal_match()`

Checks and penalties:
- **Hard fail**:
  - If video ID is blacklisted: confidence forced to `0.1` and warning added.
  - If title matches a blacklisted pattern: confidence `0.1` and warning.
  - If title matches SFX-only pattern: confidence `0.15` and warning.

- **Red flag patterns** (add warning + -0.25 confidence):
  - `compilation`, `top 10`, `reaction`, `explained`, `analysis`,
  - `10 hours`, `1 hour`, `extended`, `full episode`, `full movie`,
  - `lyric video`, `lyrics`, `karaoke`, `text`, `title card`,
  - `backdrop`, `background`, `wallpaper`, `ambient`, `lofi`

- **Metaphorical language detection** (add warning + -0.35 confidence):
  - Looks for words like `symbolizes`, `represents`, `metaphor`, `mirrors`,
    `embodies`, `captures the essence`, `conveys the idea`, `reflects the`,
    `evokes`, `parallels`, `similar to`, `like how`.

- **Common metaphor misuse checks** (add warning + -0.40 confidence):
  - `oprah` requires beat mention of `oprah`, `car giveaway`, `talk show`, `winfrey`
  - `matrix` requires beat mention of `matrix`, `neo`, `morpheus`, `red pill`, `keanu`
  - `thanos` requires beat mention of `thanos`, `marvel`, `avengers`, `snap`, `infinity`
  - `galaxy` requires beat mention of `space`, `galaxy`, `universe`, `astronomy`, `cosmos`
  - `cosmos` requires beat mention of `space`, `cosmos`, `universe`, `carl sagan`
  - `boulder` requires beat mention of `indiana jones`, `boulder`, `raiders`, `temple`

- **Action mismatch detection** (each mismatch adds warning and -0.15):
  - If beat mentions a keyword but `literal_match_explanation` doesn't include required action words.
  - Example action sets:
    - `handshake` -> `shaking hands`, `handshake`, `greeting`, `dap`, `fist bump`, `hands clasp`
    - `dancing` -> `dancing`, `dance move`, `choreography`, `moving`, `grooving`
    - `phones` -> `holding phone`, `recording`, `filming`, `phone out`, `camera up`, `scrolling`
    - `everybody` -> `multiple people`, `crowd`, `many`, `everyone`, `group`
    - `viral` -> `spreading`, `sharing`, `explosion`, `domino`, `ripple effect`
    - `social media` -> `app`, `scrolling`, `notification`, `feed`, `likes`, `followers`
    - `internet` -> `browser`, `website`, `screen`, `computer`, `online`

Resulting warnings are saved to `best_match.literal_match_warnings` and also printed in the pipeline.

### 1.9 Low-confidence fallback searches

File: `src/vo2viz/ai/pipeline.py`

- If `best_match.confidence < 0.35` and `alternative_clips` exist:
  - Try alternative search queries (up to 5 results each).
  - Use the first alternative that yields a higher confidence.

### 1.10 Final clip selection for a beat

File: `src/vo2viz/ai/pipeline.py`

After AI selection + validation:

- `video_id`:
  - `best_match.video_id`, or fallback to the first filtered result.
- `clip_start`:
  - `best_match.suggested_start_time`, or `0`.
- `clip_end`:
  - `best_match.suggested_end_time`, or `clip_start + beat_duration`.
- `video_info` is resolved from the filtered results list by `video_id`.
- `fallback_options` are the next 3 filtered results (`filtered_results[1:4]`).

### 1.11 Saved outputs from smart pipeline

`output/clip_selections.json` includes, per beat:

- Beat info: `beat_text`, `beat_start`, `beat_end`, `words`
- Selected clip info: `video_id`, `video_title`, `video_url`, `clip_start`, `clip_end`, `confidence`
- AI intent fields: `primary_clip_query`, `clip_description`, `why_it_fits`

### 1.12 How selected timestamps are used

File: `src/vo2viz/video_editor/editor.py`

In `create_video_from_smart_clips()`:
- The source video is clipped using `clip_start`/`clip_end`.
- If the extracted clip is shorter than the required beat/segment:
  - It does **not** loop; it logs a critical warning and uses the shorter clip.
- Timeline gaps are then filled by extending adjacent clips (not by looping).

This is why the AI prompt is strict about "clip duration >= beat duration".

---

## 2) Plan pipeline (`vo2viz plan`) and candidate ranking

Entry point: `src/vo2viz/cli.py`

This pipeline does **not** auto-choose a single clip. It produces a ranked list of candidates per beat.

### 2.1 Beat segmentation + NLP analysis

Files:
- `src/vo2viz/core/beats.py`
- `src/vo2viz/core/intent.py`

Outputs:
- `Beat` objects with `keywords`, `entities`, `punchline_score`, `tone`, etc.

### 2.2 Query generation

File: `src/vo2viz/core/queries.py`

Two modes:
- **Rule-based** (default): keyword-based topic queries + cutaway templates.
- **AI-assisted** (`--use-ai`): OpenAI generates search queries per beat.

#### AI query generation prompt (AIVideoSuggester)

File: `src/vo2viz/ai/suggestions.py`

System prompt:
```text
You are an expert video editor who suggests funny, relevant B-roll footage for voiceover narration. Your suggestions should be creative, contextually appropriate, and enhance the comedic or informative value of the content.
```

User prompt template:
```text
Analyze this voiceover segment and suggest relevant, funny YouTube video clips to use as B-roll.

**Current Segment:** "{beat_text}"
**Tone:** {beat_tone}
**Is Punchline:** {is_punchline}
**Context Before:** "{context_before}"
**Context After:** "{context_after}"

Provide video suggestions that:
1. Are visually relevant to what's being said
2. Add humor or emphasize the point being made
3. Would make sense to a viewer watching the content
4. Are likely to be found on YouTube

{"⚠️ This is a PUNCHLINE moment - suggest funny cutaway/reaction clips!" if is_punchline else ""}

Return your response as JSON with this exact structure:
{
  "primary_suggestion": {
    "description": "Brief description of what video to show (e.g., 'someone doing a backflip', 'excited reaction', 'cat falling off table')",
    "search_query": "YouTube search query to find this type of video",
    "reasoning": "Why this clip fits the narration",
    "visual_style": "stock footage, vlog, tutorial, meme, reaction, etc."
  },
  "alternative_suggestions": [
    {
      "description": "Alternative video idea",
      "search_query": "Alternative search query",
      "reasoning": "Why this also works"
    }
  ],
  "cutaway_suggestion": {
    "description": "Funny cutaway/reaction if this is a punchline moment",
    "search_query": "Search query for cutaway",
    "cutaway_style": "reaction, absurd, ironic, etc."
  }
}
```

### 2.3 YouTube search + timestamp hints

Files:
- `src/vo2viz/clients/youtube_client.py`
- `src/vo2viz/core/timestamps.py`

For each beat:
- Searches YouTube for `topic_queries` + `cutaway_queries`.
- Extracts timestamp chapters from each video description.
- Adds `timestamp_hints` if matched.

### 2.4 Candidate scoring + ranking

File: `src/vo2viz/core/scoring.py`

Scores each candidate with a `ScoreBreakdown`:
- **relevance**: keyword overlap in title/description, exact phrase bonus.
  - Heavy penalties for compilation/reaction, background/aesthetic, SFX-only, and stock footage.
- **quality**: view count (log scaled).
- **recency**: prefers 2020+ content, penalizes old viral classics.
- **duration_fit**: prefers 10-60s clips, penalizes long compilations.
- **timestamp_bonus**: more chapters = higher bonus.
- **diversity_penalty**: applied later if a channel dominates.

Weights (from `ScoreBreakdown.total` in `src/vo2viz/models/candidate.py`):
- relevance: 0.35
- recency: 0.20
- humor_potential: 0.15 (currently NOT computed in pipeline)
- duration_fit: 0.10
- recognizability: 0.08 (currently NOT computed in pipeline)
- quality: 0.07
- timestamp_bonus: 0.03
- visual_quality: 0.02 (currently NOT computed in pipeline)
- minus diversity_penalty

Important: `humor_potential`, `recognizability`, and `visual_quality` exist but are not populated in the current pipeline, so they stay at `0.0`.

Diversity rules:
- `apply_diversity_constraints()` limits max per channel in top results.
- `penalize_adjacent_channel_repetition()` reduces score if the previous beat's top pick is from the same channel.

### 2.5 Outputs

The plan pipeline writes:
- `storyboard.json`
- `storyboard.md`
- `storyboard.csv`
- `candidates.csv` (full detailed list with scores)

No clip is auto-selected; you pick from the ranked candidates.

---

## 3) Disabled or currently unused clip-selection helpers

These exist in the repo but are not used by the active selection pipelines:

- `src/vo2viz/ai/meme_database.py` (explicitly disabled; returns None/empty).
- `src/vo2viz/ai/known_timestamps.py` (not referenced by pipeline).
- `src/vo2viz/core/visual_scoring.py` (no callers in current pipeline).
- `suggest_timestamp_range()` in `src/vo2viz/core/timestamps.py` (unused).

---

## 4) Quick trace map (files to read)

- Smart pipeline entry: `src/vo2viz/commands/smart.py`
- Smart orchestration: `src/vo2viz/ai/pipeline.py`
- Smart AI prompts: `src/vo2viz/ai/smart_segmenter.py`
- Search client: `src/vo2viz/clients/youtube_client.py`
- Editing/usage of timestamps: `src/vo2viz/video_editor/editor.py`
- Plan pipeline entry: `src/vo2viz/cli.py`
- Candidate scoring: `src/vo2viz/core/scoring.py`
- Query generation: `src/vo2viz/core/queries.py`
- AI query prompts: `src/vo2viz/ai/suggestions.py`
