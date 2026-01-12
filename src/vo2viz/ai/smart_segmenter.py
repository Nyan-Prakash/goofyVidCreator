"""
AI-powered smart segmentation for voiceover.
Analyzes transcript and creates intelligent beat splits based on:
- Comedic timing and punchlines
- Topic/subject changes
- Natural pauses and emphasis points
- Optimal clip transition moments
"""

import json
import logging
import os
from dataclasses import dataclass, field
from typing import Optional

import openai

logger = logging.getLogger(__name__)


@dataclass
class SmartBeat:
    """A smart beat with AI-determined boundaries and clip suggestions."""

    start_time: float
    end_time: float
    text: str
    beat_type: str  # "setup", "punchline", "transition", "emphasis", "reaction_moment"
    energy_level: str  # "low", "medium", "high", "explosive"
    suggested_visual_type: str  # "meme_clip", "reaction", "stock_footage", "movie_scene", "tv_moment"

    # AI-generated specific clip suggestions
    primary_clip: dict  # {"search_query": str, "clip_description": str, "ideal_moment": str}
    alternative_clips: list[dict]

    # Timing hints
    needs_quick_cut: bool  # For rapid-fire jokes
    hold_duration: Optional[float]  # For dramatic pauses

    # Context
    comedic_context: str  # Why this moment is funny/important
    transition_note: str  # How to transition to next beat

    # Word-level timing data (for precise synchronization)
    words: Optional[list[dict]] = field(default=None)  # List of {"text": str, "start": float, "end": float}


class SmartSegmenter:
    """AI-powered segmentation that understands comedic timing."""
    
    SYSTEM_PROMPT = """You are a professional video editor specializing in fast-paced, meme-heavy commentary videos (like Degenerocity, Emp Lemon, Turkey Tom style).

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

The clips should make viewers go "OH I KNOW THAT ONE!" and laugh because it fits perfectly."""

    SEGMENTATION_PROMPT = """Analyze this transcript and create smart beat segments with VIRAL MEME suggestions.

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
{{
    "beats": [
        {{
            "start_time": 0.0,
            "end_time": 2.5,
            "text": "the exact transcript text for this beat",
            "beat_type": "setup|punchline|transition|emphasis|reaction_moment",
            "energy_level": "low|medium|high|explosive",
            "suggested_visual_type": "meme_clip|reaction|stock_footage|movie_scene|tv_moment",
            "primary_clip": {{
                "search_query": "EXACT meme name or viral clip title for YouTube search",
                "clip_description": "what LITERALLY happens in the clip",
                "ideal_moment": "the specific 2-3 second moment we need (e.g., 'at 0:15 when everyone goes wild')",
                "why_it_fits": "why this SPECIFIC meme LITERALLY matches what's being said and is funny"
            }},
            "alternative_clips": [
                {{
                    "search_query": "another FAMOUS meme or clip",
                    "clip_description": "what it shows",
                    "why_it_works": "why this reference would also land"
                }}
            ],
            "needs_quick_cut": false,
            "hold_duration": null,
            "comedic_context": "why this moment matters comedically",
            "transition_note": "how to flow to next beat"
        }}
    ],
    "overall_pacing": "description of the video's rhythm",
    "key_moments": ["list of the most important visual moments"]
}}

Remember: Famous memes > Generic footage. Viewers should recognize EVERY clip!"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key required for smart segmentation")
        self.client = openai.OpenAI(api_key=self.api_key)
    
    def segment_transcript(
        self,
        transcript: dict,
        topic: str = "general commentary",
        style: str = "degenerocity-style internet commentary with memes and reactions",
    ) -> list[SmartBeat]:
        """
        Analyze transcript and create smart beat segments.
        
        Args:
            transcript: Whisper transcript with word-level timestamps
            topic: What the voiceover is about
            style: Desired visual style
            
        Returns:
            List of SmartBeat objects with AI-determined segmentation
        """
        # Format transcript with timestamps for AI
        formatted_transcript = self._format_transcript_for_ai(transcript)
        
        # Call GPT-4 for intelligent segmentation
        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": self.SEGMENTATION_PROMPT.format(
                        transcript=formatted_transcript,
                        topic=topic,
                        style=style,
                    ),
                },
            ],
            temperature=0.8,  # More creative
            response_format={"type": "json_object"},
        )
        
        result = json.loads(response.choices[0].message.content)

        # Extract word-level timing data from transcript
        all_words = self._extract_all_words(transcript)

        # Convert to SmartBeat objects
        beats = []
        for beat_data in result.get("beats", []):
            start_time = beat_data["start_time"]
            end_time = beat_data["end_time"]

            # Find words that fall within this beat's time range
            beat_words = [
                {
                    "text": w["text"],
                    "start": w["start"],
                    "end": w["end"],
                }
                for w in all_words
                if w["start"] >= start_time and w["end"] <= end_time
            ]

            beat = SmartBeat(
                start_time=start_time,
                end_time=end_time,
                text=beat_data["text"],
                beat_type=beat_data["beat_type"],
                energy_level=beat_data["energy_level"],
                suggested_visual_type=beat_data["suggested_visual_type"],
                primary_clip=beat_data["primary_clip"],
                alternative_clips=beat_data.get("alternative_clips", []),
                needs_quick_cut=beat_data.get("needs_quick_cut", False),
                hold_duration=beat_data.get("hold_duration"),
                comedic_context=beat_data.get("comedic_context", ""),
                transition_note=beat_data.get("transition_note", ""),
                words=beat_words if beat_words else None,
            )
            beats.append(beat)

        logger.info(f"Created {len(beats)} smart beats with word-level timing data")
        return beats
    
    def _extract_all_words(self, transcript: dict) -> list[dict]:
        """Extract all words with timestamps from transcript.

        Args:
            transcript: Transcript dict with segments and words

        Returns:
            List of dicts with {"text": str, "start": float, "end": float}
        """
        all_words = []
        segments = transcript.get("segments", [])

        for segment in segments:
            words = segment.get("words", [])
            for word in words:
                all_words.append({
                    "text": word.get("word", word.get("text", "")),
                    "start": word.get("start", 0),
                    "end": word.get("end", 0),
                })

        return all_words

    def _format_transcript_for_ai(self, transcript: dict) -> str:
        """Format transcript with timestamps for AI analysis."""
        lines = []

        # Use segments if available
        segments = transcript.get("segments", [])
        if segments:
            for seg in segments:
                start = seg.get("start", 0)
                end = seg.get("end", 0)
                text = seg.get("text", "").strip()
                lines.append(f"[{start:.1f}s - {end:.1f}s] {text}")
        else:
            # Fall back to full text
            lines.append(transcript.get("text", ""))
        
        return "\n".join(lines)


class SmartClipMatcher:
    """AI-powered clip matching that finds specific moments."""
    
    # BLACKLIST: Videos that should NEVER be used (timing issues, overused, etc.)
    BLACKLISTED_VIDEO_IDS = {
        "5KRQZPv_wXU",  # Free Cars Oprah - different version, also bad timing
        "pviYWzu0dzk",  # Oprah "you get a car" - timing issues, overused
        # Add more video IDs here as needed
    }
    
    BLACKLISTED_PATTERNS = [
        "free cars",  # catch all Oprah car variants
        "oprah you get a car",
        "oprah car giveaway",
        "matrix code",
        "matrix rain",
        "raining code",
        "digital rain",
        "green code backdrop",
        "code background",
        "sound effect",
        "sfx",
        "audio only",
        "no copyright",
        "royalty free",
        "free to use",
        "10 hours",
        "1 hour loop",
        "12 hours",
        "24 hours",
        # Add more title patterns to block
    ]
    
    # SFX-only memes that have no good visual
    SFX_ONLY_PATTERNS = [
        "bruh sound",
        "vine boom",
        "mlg sound",
        "sad violin",
        "oof sound",
        "windows error",
        "discord ping",
        "taco bell sound",
        "emotional damage",
    ]
    
    CLIP_ANALYSIS_PROMPT = """You are a professional video editor finding the PERFECT moment in a video for a comedic edit.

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
{{
    "best_match": {{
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
    }},
    "backup_matches": [
        {{
            "video_id": "id",
            "video_title": "title",
            "confidence": 0.0-1.0,
            "suggested_start_time": 1.2,
            "suggested_end_time": 5.5,
            "reasoning": "backup explanation"
        }}
    ]
}}

**CRITICAL CHECKLIST BEFORE SUBMITTING:**
[ ] Is suggested_start_time > 0.5 for videos longer than 10 seconds? (Skip intro!)
[ ] Is clip_duration (end - start) at least 2.5 seconds? (Not too short!)
[ ] Is clip_duration less than 10 seconds? (Not too long!)
[ ] Did I explain WHY this timestamp and not 0:00?
[ ] Would this clip show the EXACT moment that's funny/relevant?

Think: "What's the MONEY SHOT in this video? What exact second does the magic happen?" Start there!"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key required for smart clip matching")
        self.client = openai.OpenAI(api_key=self.api_key)
    
    def find_best_clip(
        self,
        beat: SmartBeat,
        search_results: list[dict],
        required_duration: Optional[float] = None,
    ) -> dict:
        """
        Analyze search results and find the best clip for a beat.

        Args:
            beat: The SmartBeat needing a clip
            search_results: YouTube search results to analyze
            required_duration: The minimum duration the clip must provide (in seconds)

        Returns:
            Best match info with video ID and timestamps
        """
        # FIRST: Filter out blacklisted videos
        filtered_results = self._filter_blacklisted_videos(search_results)
        
        if not filtered_results:
            logger.warning(
                f"All search results were blacklisted for beat '{beat.text[:50]}...'. "
                f"Using original results as fallback."
            )
            filtered_results = search_results
        
        # Format search results for AI
        formatted_results = self._format_search_results(filtered_results)
        
        clip_info = beat.primary_clip
        
        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": self.CLIP_ANALYSIS_PROMPT.format(
                        beat_text=beat.text,
                        beat_type=beat.beat_type,
                        clip_description=clip_info.get("clip_description", ""),
                        ideal_moment=clip_info.get("ideal_moment", ""),
                        why_it_fits=clip_info.get("why_it_fits", ""),
                        search_results=formatted_results,
                        required_duration=required_duration if required_duration else "not specified",
                    ),
                },
            ],
            temperature=0.2,  # Very precise for literal matching
            response_format={"type": "json_object"},
        )

        result = json.loads(response.choices[0].message.content)

        # Validate and fix timestamps
        result = self._validate_and_fix_timestamps(result, search_results, required_duration)
        
        # NEW: Validate literal match quality
        result = self._validate_literal_match(result, beat, search_results)

        return result
    
    def _filter_blacklisted_videos(self, search_results: list[dict]) -> list[dict]:
        """Filter out blacklisted videos from search results.
        
        Args:
            search_results: Raw search results from YouTube
            
        Returns:
            Filtered list with blacklisted videos removed
        """
        filtered = []
        
        for result in search_results:
            video_id = result.get("video_id", "")
            title = result.get("title", "").lower()
            description = result.get("description", "").lower()
            
            # Check video ID blacklist
            if video_id in self.BLACKLISTED_VIDEO_IDS:
                logger.info(f"🚫 Blacklisted video ID: {video_id} - {result.get('title')}")
                continue
            
            # Check title pattern blacklist
            is_blacklisted = False
            for pattern in self.BLACKLISTED_PATTERNS:
                if pattern.lower() in title:
                    logger.info(f"🚫 Blacklisted by pattern '{pattern}': {result.get('title')}")
                    is_blacklisted = True
                    break
            
            if is_blacklisted:
                continue
            
            # Check for SFX-only patterns
            for sfx_pattern in self.SFX_ONLY_PATTERNS:
                if sfx_pattern.lower() in title:
                    logger.info(f"🔇 Rejected SFX-only video '{sfx_pattern}': {result.get('title')}")
                    is_blacklisted = True
                    break
            
            if is_blacklisted:
                continue
            
            # Check for background/aesthetic videos
            aesthetic_patterns = [
                "backdrop", "background", "wallpaper", "screensaver",
                "ambient", "relaxing", "study music", "lo-fi", "lofi",
                "asmr", "white noise", "rain sounds"
            ]
            for pattern in aesthetic_patterns:
                if pattern in title:
                    logger.info(f"🎨 Rejected aesthetic/background video: {result.get('title')}")
                    is_blacklisted = True
                    break
            
            if not is_blacklisted:
                filtered.append(result)
        
        logger.info(f"Filtered {len(search_results) - len(filtered)} blacklisted videos, {len(filtered)} remaining")
        return filtered
    
    def _validate_literal_match(
        self, 
        result: dict, 
        beat: SmartBeat,
        search_results: list[dict]
    ) -> dict:
        """Validate that the selected clip actually matches the beat text literally.
        
        Checks for common mistakes:
        - Wrong action (sitting vs handshake)
        - Compilation/reaction video instead of actual content
        - Text-only video instead of visual action
        - Metaphorical connections instead of literal ones
        """
        best_match = result.get("best_match", {})
        
        if not best_match:
            return result
        
        video_id = best_match.get("video_id", "")
        video_title = best_match.get("video_title", "").lower()
        literal_explanation = best_match.get("literal_match_explanation", "").lower()
        reasoning = best_match.get("reasoning", "").lower()
        beat_text = beat.text.lower()
        
        # CHECK 1: Is this video blacklisted? (shouldn't happen but double-check)
        if video_id in self.BLACKLISTED_VIDEO_IDS:
            logger.error(f"❌ BLACKLISTED VIDEO SELECTED: {video_id} - {video_title}")
            best_match["literal_match_warnings"] = [
                "❌ THIS VIDEO IS BLACKLISTED - Should not have been selected!"
            ]
            best_match["confidence"] = 0.1  # Nearly zero confidence
            return result
        
        for pattern in self.BLACKLISTED_PATTERNS:
            if pattern.lower() in video_title:
                logger.error(f"❌ BLACKLISTED PATTERN MATCHED: '{pattern}' in {video_title}")
                best_match["literal_match_warnings"] = [
                    f"❌ Blacklisted pattern '{pattern}' found in title"
                ]
                best_match["confidence"] = 0.1
                return result
        
        # CHECK 2: SFX-only patterns
        for sfx_pattern in self.SFX_ONLY_PATTERNS:
            if sfx_pattern.lower() in video_title:
                logger.error(f"🔇 SFX-ONLY VIDEO SELECTED: {video_title}")
                best_match["literal_match_warnings"] = [
                    f"🔇 SFX-only video selected - no visual content: {sfx_pattern}"
                ]
                best_match["confidence"] = 0.15
                return result
        
        # CHECK 3: RED FLAG patterns (compilations, reactions, etc.)
        bad_patterns = [
            "compilation", "top 10", "reaction", "explained", "analysis",
            "10 hours", "1 hour", "extended", "full episode", "full movie",
            "lyric video", "lyrics", "karaoke", "text", "title card",
            "backdrop", "background", "wallpaper", "ambient", "lofi"
        ]
        
        has_red_flag = any(pattern in video_title for pattern in bad_patterns)
        
        # CHECK 4: Detect metaphorical connections (CRITICAL NEW CHECK)
        # These are common metaphorical clip choices that should be rejected
        metaphorical_indicators = [
            # Words in reasoning that indicate metaphorical connection
            "symbolizes", "represents", "metaphor", "mirrors", "embodies",
            "captures the essence", "conveys the idea", "reflects the",
            "evokes", "parallels", "similar to", "like how",
        ]
        
        is_metaphorical = any(indicator in reasoning or indicator in literal_explanation 
                              for indicator in metaphorical_indicators)
        
        # CHECK 5: Common metaphorical clip misuses
        metaphor_clip_misuse = {
            # Clip title patterns : Beat text that MUST be present for it to be literal
            "oprah": ["oprah", "car giveaway", "talk show", "winfrey"],
            "matrix": ["matrix", "neo", "morpheus", "red pill", "keanu"],
            "thanos": ["thanos", "marvel", "avengers", "snap", "infinity"],
            "galaxy": ["space", "galaxy", "universe", "astronomy", "cosmos"],
            "cosmos": ["space", "cosmos", "universe", "carl sagan"],
            "boulder": ["indiana jones", "boulder", "raiders", "temple"],
        }
        
        clip_misuse_detected = False
        for clip_keyword, required_beat_words in metaphor_clip_misuse.items():
            if clip_keyword in video_title:
                # Check if beat actually mentions something related
                if not any(word in beat_text for word in required_beat_words):
                    logger.warning(
                        f"⚠️ Likely metaphorical clip: '{clip_keyword}' in title but "
                        f"beat says '{beat_text[:50]}...'"
                    )
                    clip_misuse_detected = True
                    break
        
        # Check for action mismatch
        action_keywords = {
            "handshake": ["shaking hands", "handshake", "greeting", "dap", "fist bump", "hands clasp"],
            "dancing": ["dancing", "dance move", "choreography", "moving", "grooving"],
            "phones": ["holding phone", "recording", "filming", "phone out", "camera up", "scrolling"],
            "everybody": ["multiple people", "crowd", "many", "everyone", "group"],
            "viral": ["spreading", "sharing", "explosion", "domino", "ripple effect"],
            "social media": ["app", "scrolling", "notification", "feed", "likes", "followers"],
            "internet": ["browser", "website", "screen", "computer", "online"],
        }
        
        # Extract key action words from beat text
        potential_mismatches = []
        for action, required_words in action_keywords.items():
            if action in beat_text:
                # Check if explanation contains ANY of the required words
                if not any(word in literal_explanation for word in required_words):
                    potential_mismatches.append(
                        f"Beat mentions '{action}' but clip explanation doesn't show that action"
                    )
        
        # Add warnings to result and adjust confidence based on issues found
        warnings = []
        confidence_penalty = 0.0
        
        if has_red_flag:
            warnings.append("⚠️ Video title contains compilation/reaction patterns")
            confidence_penalty += 0.25
        
        if is_metaphorical:
            warnings.append("⚠️ Reasoning uses metaphorical language (symbolizes/represents/mirrors)")
            confidence_penalty += 0.35  # Heavy penalty for metaphorical connections
            
        if clip_misuse_detected:
            warnings.append("⚠️ Common metaphorical clip detected without literal connection")
            confidence_penalty += 0.40  # Very heavy penalty
        
        warnings.extend(potential_mismatches)
        if potential_mismatches:
            confidence_penalty += 0.15 * len(potential_mismatches)
        
        if warnings:
            best_match["literal_match_warnings"] = warnings
            original_confidence = best_match.get("confidence", 0.8)
            best_match["confidence"] = max(0.15, original_confidence - confidence_penalty)
            
            logger.warning(
                f"Literal match issues for beat '{beat.text[:50]}...': {warnings} "
                f"(confidence: {original_confidence:.2f} -> {best_match['confidence']:.2f})"
            )
        
        return result
    
    def _validate_and_fix_timestamps(
        self, result: dict, search_results: list[dict], required_duration: Optional[float] = None
    ) -> dict:
        """Validate and fix timestamp issues in AI response.

        Fixes common problems:
        - Clips shorter than required_duration (or 2.5s minimum)
        - Start times at 0.0 when they shouldn't be
        - End times beyond video duration

        Args:
            result: AI response with best_match containing timestamps
            search_results: Search results to get video duration
            required_duration: Minimum duration the clip must provide (in seconds)
        """
        best_match = result.get("best_match", {})

        if not best_match:
            return result

        # Get video duration from search results
        video_id = best_match.get("video_id")
        video_duration = None

        for r in search_results:
            if r.get("video_id") == video_id:
                # Parse duration string like "5:23" or "1:15:30"
                duration_str = r.get("duration", "")
                try:
                    parts = duration_str.split(":")
                    if len(parts) == 2:  # MM:SS
                        video_duration = int(parts[0]) * 60 + int(parts[1])
                    elif len(parts) == 3:  # HH:MM:SS
                        video_duration = int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
                except (ValueError, AttributeError):
                    pass
                break

        start_time = best_match.get("suggested_start_time", 0.0)
        end_time = best_match.get("suggested_end_time", 5.0)
        clip_duration = end_time - start_time

        # Use required_duration if provided, otherwise use minimum
        minimum_duration = required_duration if required_duration else 2.5

        # FIX 1: Clip too short for beat duration
        if clip_duration < minimum_duration:
            logger.warning(
                f"Clip duration ({clip_duration:.2f}s) less than required ({minimum_duration:.2f}s). "
                f"Extending timestamps to provide enough content."
            )

            # Calculate how much to extend
            extension_needed = minimum_duration - clip_duration

            # Try to extend symmetrically (maintain key moment position)
            # Extend 60% before, 40% after (keeps moment near center-end)
            extend_before = extension_needed * 0.6
            extend_after = extension_needed * 0.4

            new_start = max(0, start_time - extend_before)
            new_end = end_time + extend_after

            # If we hit the start boundary (can't go before 0), extend end more
            if new_start == 0 and start_time > 0:
                # We wanted to go before 0 but couldn't
                shortfall = extend_before - start_time
                new_end += shortfall

            # Clamp to video duration if available
            if video_duration and new_end > video_duration:
                new_end = video_duration
                # If we hit end boundary, shift start earlier to maintain duration
                if new_end - new_start < minimum_duration:
                    new_start = max(0, new_end - minimum_duration)

            start_time = new_start
            end_time = new_end
            best_match["suggested_start_time"] = new_start
            best_match["suggested_end_time"] = new_end
            best_match["clip_duration"] = new_end - new_start

            logger.info(
                f"Extended timestamps to {new_start:.2f}-{new_end:.2f} "
                f"(duration: {new_end - new_start:.2f}s)"
            )

        # FIX 2: Start time suspiciously at 0.0 for longer videos
        if video_duration and video_duration > 10 and start_time < 0.5:
            logger.warning(
                f"Start time {start_time:.2f}s suspiciously early for {video_duration}s video, "
                f"adjusting to skip likely intro"
            )
            # For videos > 10s, assume 1-3 second intro
            if video_duration < 30:
                # Short video: start at 1.5s
                new_start = 1.5
            else:
                # Longer video: start at 2.5s
                new_start = 2.5

            # Preserve clip duration
            duration_to_preserve = end_time - start_time
            best_match["suggested_start_time"] = new_start
            best_match["suggested_end_time"] = new_start + duration_to_preserve

        # FIX 3: End time beyond video duration
        if video_duration and end_time > video_duration:
            logger.warning(
                f"End time {end_time:.2f}s exceeds video duration {video_duration}s, "
                f"clamping to video end"
            )
            end_time = video_duration - 0.5  # Leave 0.5s buffer
            best_match["suggested_end_time"] = end_time

            # Ensure minimum duration is still met
            if end_time - start_time < minimum_duration:
                start_time = max(0, end_time - minimum_duration)
                best_match["suggested_start_time"] = start_time

        # FIX 4: Clip too long (> 10 seconds)
        final_duration = best_match["suggested_end_time"] - best_match["suggested_start_time"]
        if final_duration > 10:
            logger.warning(
                f"Clip too long ({final_duration:.2f}s), trimming to 8s maximum"
            )
            best_match["suggested_end_time"] = best_match["suggested_start_time"] + 8.0

        # Update clip_duration field
        best_match["clip_duration"] = (
            best_match["suggested_end_time"] - best_match["suggested_start_time"]
        )

        # Log the final timestamps
        logger.info(
            f"Final timestamps for {video_id}: "
            f"{best_match['suggested_start_time']:.2f}s - {best_match['suggested_end_time']:.2f}s "
            f"(duration: {best_match['clip_duration']:.2f}s)"
        )

        return result

    def _format_search_results(self, results: list[dict]) -> str:
        """Format search results for AI analysis."""
        lines = []
        for i, r in enumerate(results, 1):
            lines.append(f"""
Video {i}:
  ID: {r.get('video_id', 'unknown')}
  Title: {r.get('title', 'No title')}
  Channel: {r.get('channel', 'Unknown')}
  Duration: {r.get('duration', 'Unknown')}
  Views: {r.get('view_count', 'Unknown')}
  Description: {r.get('description', 'No description')[:200]}...
""")
        return "\n".join(lines)
