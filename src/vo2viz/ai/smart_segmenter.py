"""
AI-powered smart segmentation for voiceover.
Analyzes transcript and creates intelligent beat splits based on:
- Comedic timing and punchlines
- Topic/subject changes
- Natural pauses and emphasis points
- Optimal clip transition moments
"""

import json
import os
from dataclasses import dataclass
from typing import Optional

import openai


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


class SmartSegmenter:
    """AI-powered segmentation that understands comedic timing."""
    
    SYSTEM_PROMPT = """You are a professional video editor specializing in fast-paced, meme-heavy commentary videos (like Degenerocity, Emp Lemon, Turkey Tom style).

Your job: Analyze a voiceover transcript and create a beat-by-beat storyboard where EVERY moment has a PERFECT, LITERAL, FUNNY visual.

CORE PHILOSOPHY - BE LITERAL AND DIRECT:
Every word should have a matching visual that is:
1. **LITERAL** - If they say "dancing", show someone ACTUALLY dancing RIGHT NOW
2. **FUNNY** - Choose the most ridiculous, meme-worthy version
3. **RECOGNIZABLE** - Use clips people will instantly recognize and laugh at
4. **SPECIFIC** - Not generic stock footage, but EXACT moments from famous memes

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

LITERAL MATCHING RULES:
1. Match ACTION to ACTION:
   - "doing a backflip" → Find someone LITERALLY doing a backflip
   - "Mark Zuckerberg" → Show ACTUAL Zuckerberg footage
   - "everybody participating" → Show MULTIPLE people doing the thing

2. Match EMOTION to FAMOUS EMOTIONAL MOMENTS:
   - "confused" → Confused Nick Young, NOT generic confused person
   - "excited" → Overly excited reactions, NOT stock footage of smiling

3. Match CONCEPT to VISUAL METAPHOR:
   - "goes viral" → Domino effect, explosion spreading, phones everywhere
   - "pop culture" → Montage of iconic moments, NOT just people watching TV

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

CRITICAL RULES:
- Choose clips with VISUAL ACTION (people moving, faces reacting, things happening)
- NOT clips that are just TEXT/WORDS on screen
- NOT lyric videos, title cards, or animated text
- We want to see PEOPLE, FACES, MOVEMENT - not flashing words!

For each beat, think:
1. What is LITERALLY being said?
2. What famous meme/moment shows that EXACT thing?
3. What's the FUNNIEST version of that?
4. What's the EXACT MOMENT in that video we need?

The clips should make viewers go "OH I KNOW THAT ONE!" and laugh because it fits perfectly."""

    SEGMENTATION_PROMPT = """Analyze this transcript and create smart beat segments with VIRAL MEME suggestions.

TRANSCRIPT:
{transcript}

CONTEXT/TOPIC: {topic}
DESIRED STYLE: {style}

Create beat segments with these rules:
1. PUNCHLINES get their own beat (even if short) - they need visual emphasis
2. SETUPS can be longer - they build context
3. REACTION MOMENTS should be marked - these need meme reactions
4. TRANSITIONS between topics need visual breaks
5. Lists/examples should be rapid-fire with quick cuts

CLIP SELECTION RULES (VERY IMPORTANT):
- ONLY suggest clips that are FAMOUS and RECOGNIZABLE (millions of views)
- Think: "What meme would be PERFECT here?" not "What stock footage matches?"
- Use actual meme names like "confused Nick Young", "surprised Pikachu", "crying Jordan"
- Movie/TV clips should be ICONIC scenes everyone knows
- The goal is for viewers to LAUGH because they recognize the reference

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
        
        # Convert to SmartBeat objects
        beats = []
        for beat_data in result.get("beats", []):
            beat = SmartBeat(
                start_time=beat_data["start_time"],
                end_time=beat_data["end_time"],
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
            )
            beats.append(beat)
        
        return beats
    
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
    
    CLIP_ANALYSIS_PROMPT = """You are a professional video editor finding the PERFECT moment in a video for a comedic edit.

CONTEXT:
Beat text: "{beat_text}"
Beat type: {beat_type}
Desired clip: {clip_description}
Ideal moment: {ideal_moment}
Why it should fit: {why_it_fits}

SEARCH RESULTS:
{search_results}

YOUR JOB: Find the EXACT MOMENT in one of these videos that matches what we need.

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

TIMESTAMP GUIDANCE:
- Meme videos: The punchline is usually 2-8 seconds in
- Reaction videos: Skip the context, go straight to the reaction peak
- Dance videos: Find the signature move or hook
- Movie/TV scenes: Find the iconic line/moment, not the setup
- Viral moments: The "oh shit" moment, not the 30 seconds before

EXAMPLES OF GOOD TIMESTAMP CHOICES:
- Harlem Shake: Start at 0:15 (when everyone goes wild), not 0:00
- Oprah car meme: Start at 0:03 (the "YOU GET A CAR!" moment), not 0:00
- Thanos snap: Start at 0:42 (right before the snap), not 0:00
- Confused Nick Young: Start at 0:02 (when question marks appear), not 0:00
- Distracted boyfriend: Start at 0:01 (the turn), not 0:00

Return JSON with PRECISE timestamps:
{{
    "best_match": {{
        "video_id": "the video ID",
        "video_title": "title",
        "confidence": 0.0-1.0,
        "reasoning": "why this exact video and moment",
        "suggested_start_time": 0.0,  // EXACT moment the good part starts (NOT 0:00 unless that's truly the best moment)
        "suggested_end_time": 5.0,     // When to cut (usually 3-8 seconds after start)
        "literal_match_explanation": "what LITERALLY happens at this timestamp that matches the beat text",
        "why_this_timestamp": "why we start at this specific time and not at 0:00"
    }},
    "backup_matches": [
        {{
            "video_id": "id",
            "video_title": "title",  
            "confidence": 0.0-1.0,
            "suggested_start_time": 0.0,
            "reasoning": "backup explanation"
        }}
    ]
}}

Think: "What's the MONEY SHOT in this video?" Start there, not at the beginning!"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key required for smart clip matching")
        self.client = openai.OpenAI(api_key=self.api_key)
    
    def find_best_clip(
        self,
        beat: SmartBeat,
        search_results: list[dict],
    ) -> dict:
        """
        Analyze search results and find the best clip for a beat.
        
        Args:
            beat: The SmartBeat needing a clip
            search_results: YouTube search results to analyze
            
        Returns:
            Best match info with video ID and timestamps
        """
        # Format search results for AI
        formatted_results = self._format_search_results(search_results)
        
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
                    ),
                },
            ],
            temperature=0.3,  # More precise for matching
            response_format={"type": "json_object"},
        )
        
        return json.loads(response.choices[0].message.content)
    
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
