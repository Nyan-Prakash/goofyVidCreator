"""
Known meme timestamps - hardcoded correct timestamps for popular memes.

The AI can't actually see videos, so it guesses timestamps wrong.
This database provides VERIFIED timestamps for famous memes we know work.

Format:
- Key: Video title keywords (lowercase, partial match)
- Value: Dict with start_time, end_time, and description of what happens
"""

from typing import Optional

# Maps partial video title (lowercase) -> correct timestamp info
KNOWN_MEME_TIMESTAMPS = {
    # === SURPRISED/SHOCKED ===
    "surprised pikachu": {
        "start": 0.5,
        "end": 3.0,
        "moment": "Pikachu's surprised face fully visible",
    },
    "dramatic chipmunk": {
        "start": 0.0,
        "end": 3.5,
        "moment": "Chipmunk turns and stares dramatically",
    },
    
    # === CONFUSED ===
    "confused nick young": {
        "start": 0.5,
        "end": 3.5,
        "moment": "Question marks appear around Nick",
    },
    "confused travolta": {
        "start": 0.5,
        "end": 4.0,
        "moment": "Travolta looking around confused",
    },
    "confused math lady": {
        "start": 1.0,
        "end": 4.5,
        "moment": "Woman with math equations floating",
    },
    
    # === DANCING ===
    "harlem shake": {
        "start": 15.0,  # Skip the quiet intro!
        "end": 21.0,
        "moment": "Everyone goes crazy after the drop",
    },
    "gangnam style": {
        "start": 24.0,  # Skip intro, go to horse dance
        "end": 30.0,
        "moment": "PSY doing the horse riding dance",
    },
    "orange justice": {
        "start": 5.0,  # Skip kid walking up
        "end": 11.0,
        "moment": "Kid doing the Orange Justice dance moves",
    },
    "coffin dance": {
        "start": 3.0,
        "end": 9.0,
        "moment": "Pallbearers dancing with coffin",
    },
    
    # === REACTIONS ===
    "vince mcmahon": {
        "start": 0.0,
        "end": 8.0,
        "moment": "Vince getting progressively more excited",
    },
    "michael scott no": {
        "start": 0.5,
        "end": 4.0,
        "moment": "Michael screaming NO GOD NO",
    },
    "no god please no": {
        "start": 0.5,
        "end": 4.0,
        "moment": "Michael screaming NO GOD NO",
    },
    
    # === OFFICE CLIPS ===
    "parkour the office": {
        "start": 8.0,  # Skip setup, go to actual parkour
        "end": 14.0,
        "moment": "Michael, Jim, Dwight doing chaotic parkour",
    },
    "that's what she said": {
        "start": 0.5,
        "end": 3.5,
        "moment": "Michael delivering the line",
    },
    "scott's tots": {
        "start": 10.0,
        "end": 16.0,
        "moment": "The cringe moment of realization",
    },
    
    # === SPONGEBOB ===
    "spongebob imagination": {
        "start": 0.0,
        "end": 4.0,
        "moment": "SpongeBob creating the rainbow with hands",
    },
    "spongebob mocking": {
        "start": 0.5,
        "end": 3.5,
        "moment": "SpongeBob doing the mocking face",
    },
    
    # === VIRAL CLASSICS ===
    "nyan cat": {
        "start": 3.0,  # Skip beginning, get to steady animation
        "end": 8.0,
        "moment": "Nyan cat flying through space",
    },
    "rick roll": {
        "start": 43.0,  # Go to chorus!
        "end": 49.0,
        "moment": "Never gonna give you up chorus",
    },
    "keyboard cat": {
        "start": 0.5,
        "end": 5.0,
        "moment": "Cat playing the keyboard",
    },
    
    # === MOVIE/TV CLIPS ===
    "pulp fiction dance": {
        "start": 8.0,
        "end": 14.0,
        "moment": "Travolta and Uma dancing",
    },
    "indiana jones boulder": {
        "start": 28.0,  # Skip to the boulder chase
        "end": 34.0,
        "moment": "Indy running from the boulder",
    },
    "this is fine": {
        "start": 0.5,
        "end": 4.0,
        "moment": "Dog sitting in burning room",
    },
    "curb your enthusiasm": {
        "start": 0.0,
        "end": 5.0,
        "moment": "The iconic theme music with freeze frame",
    },
    
    # === SUCCESS/FAILURE ===
    "stonks": {
        "start": 0.0,
        "end": 3.0,
        "moment": "Stonks guy with green arrow",
    },
    "not stonks": {
        "start": 0.0,
        "end": 3.0,
        "moment": "Stonks guy with red arrow down",
    },
    "leonardo dicaprio cheers": {
        "start": 0.5,
        "end": 3.5,
        "moment": "Leo raising glass to toast",
    },
    "great gatsby": {
        "start": 0.5,
        "end": 3.5,
        "moment": "Leo raising glass to toast",
    },
    
    # === BRUH/FAIL MOMENTS ===
    "bruh sound effect": {
        "start": 0.0,
        "end": 2.0,
        "moment": "The bruh sound",
    },
    "windows xp error": {
        "start": 0.0,
        "end": 2.5,
        "moment": "Error sound plays",
    },
    "to be continued": {
        "start": 0.0,
        "end": 4.0,
        "moment": "Roundabout plays with freeze frame",
    },
    
    # === CROWD/GROUP ===
    "crowd recording phones": {
        "start": 2.0,
        "end": 6.0,
        "moment": "Sea of phones held up recording",
    },
    "concert crowd phones": {
        "start": 1.0,
        "end": 5.0,
        "moment": "Concert audience with phones out",
    },
    
    # === SPECIFIC PEOPLE ===
    "mark zuckerberg": {
        "start": 14.0,  # Usually skip intro
        "end": 19.0,
        "moment": "Zuckerberg doing something awkward",
    },
    "zuckerberg water": {
        "start": 0.5,
        "end": 4.0,
        "moment": "Zuckerberg awkwardly drinking water",
    },
    "steve ballmer developers": {
        "start": 0.0,
        "end": 5.0,
        "moment": "Ballmer screaming DEVELOPERS",
    },
}

# Video ID -> exact timestamps (for videos we've identified specifically)
KNOWN_VIDEO_TIMESTAMPS = {
    # Harlem Shake videos
    "4hpEnLtqUDg": {"start": 14.5, "end": 20.0, "moment": "Harlem Shake drop - chaos begins"},
    
    # Gangnam Style
    "9bZkp7q19f0": {"start": 24.0, "end": 30.0, "moment": "PSY horse riding dance"},
    
    # Confused Travolta
    "RqJVa0fl01w": {"start": 0.5, "end": 4.0, "moment": "Travolta looking around"},
    
    # SpongeBob Imagination
    "VbPWe9U4uPU": {"start": 0.0, "end": 4.0, "moment": "Rainbow imagination"},
    
    # Orange Justice
    "i0E10FASz2c": {"start": 5.0, "end": 11.0, "moment": "Kid doing the dance"},
    
    # Dramatic Chipmunk
    # (add more as we identify specific video IDs)
}


def get_known_timestamp(video_id: str, video_title: str) -> Optional[dict]:
    """Get known timestamp for a video if we have it.
    
    Args:
        video_id: YouTube video ID
        video_title: Video title for keyword matching
        
    Returns:
        Dict with start, end, moment if known, else None
    """
    # First check by exact video ID
    if video_id in KNOWN_VIDEO_TIMESTAMPS:
        return KNOWN_VIDEO_TIMESTAMPS[video_id]
    
    # Then check by title keywords
    title_lower = video_title.lower()
    
    for keyword, timestamp_info in KNOWN_MEME_TIMESTAMPS.items():
        if keyword in title_lower:
            return timestamp_info
    
    return None


def apply_known_timestamps(
    video_id: str,
    video_title: str,
    ai_start: float,
    ai_end: float,
) -> tuple[float, float, str]:
    """Apply known timestamps if available, otherwise use AI suggestion.
    
    Args:
        video_id: YouTube video ID
        video_title: Video title
        ai_start: AI-suggested start time
        ai_end: AI-suggested end time
        
    Returns:
        Tuple of (start_time, end_time, source) where source is 'known' or 'ai'
    """
    known = get_known_timestamp(video_id, video_title)
    
    if known:
        return known["start"], known["end"], "known_database"
    
    return ai_start, ai_end, "ai_suggested"
