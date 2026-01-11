"""
Meme-aware clip database with known timestamps for popular clips.
This helps find the EXACT right moment in well-known memes.
"""

# Database of well-known memes and their typical video characteristics
MEME_DATABASE = {
    # Reaction memes
    "vince mcmahon reaction": {
        "keywords": ["vince mcmahon", "wwe reaction", "vince excited"],
        "typical_duration": (10, 30),
        "key_moments": {
            "slight interest": (0, 2),
            "getting excited": (2, 5),
            "very excited": (5, 8),
            "falling off chair": (8, 12),
        },
        "description": "Progressive excitement reaction, great for escalating reveals",
    },
    "walter white falling": {
        "keywords": ["walter white pool", "breaking bad pool", "walter white falling"],
        "typical_duration": (5, 15),
        "key_moments": {
            "the fall": (0, 3),
            "hitting water": (2, 4),
        },
        "description": "Defeat, giving up, everything falling apart",
    },
    "surprised pikachu": {
        "keywords": ["surprised pikachu", "pikachu meme", "shocked pikachu"],
        "typical_duration": (2, 8),
        "key_moments": {
            "the face": (0, 2),
        },
        "description": "When something obvious happens that was predicted",
    },
    "coffin dance": {
        "keywords": ["coffin dance", "astronomia meme", "funeral dance"],
        "typical_duration": (10, 60),
        "key_moments": {
            "intro": (0, 5),
            "main dance": (5, 15),
            "drop": (10, 20),
        },
        "description": "When something dies/fails/ends dramatically",
    },
    "michael scott no": {
        "keywords": ["michael scott no", "no god please no", "the office no"],
        "typical_duration": (5, 15),
        "key_moments": {
            "no": (0, 2),
            "god no": (2, 4),
            "please no": (4, 6),
            "nooooo": (6, 10),
        },
        "description": "Dread, denial, something terrible happening",
    },
    "it's always sunny title": {
        "keywords": ["always sunny title card", "iasip title", "the gang"],
        "typical_duration": (3, 8),
        "key_moments": {
            "title card": (0, 4),
        },
        "description": "Ironic contradiction to what was just said",
    },
    "saul goodman 3d": {
        "keywords": ["saul goodman 3d", "better call saul spinning", "saul 3d rotate"],
        "typical_duration": (5, 15),
        "key_moments": {
            "spin": (0, 5),
        },
        "description": "Legal stuff, lawyer mentions, schemes",
    },
    "to be continued": {
        "keywords": ["to be continued jojo", "roundabout meme", "jojo to be continued"],
        "typical_duration": (5, 20),
        "key_moments": {
            "freeze": (0, 3),
            "arrow": (2, 5),
            "music": (0, 10),
        },
        "description": "Cliffhanger, something about to go wrong",
    },
    "we'll be right back": {
        "keywords": ["we'll be right back", "eric andre be right back", "adult swim bump"],
        "typical_duration": (3, 8),
        "key_moments": {
            "freeze and text": (0, 4),
        },
        "description": "Something went wrong, awkward pause",
    },
    "curb your enthusiasm": {
        "keywords": ["curb your enthusiasm theme", "curb your meme", "larry david theme"],
        "typical_duration": (10, 30),
        "key_moments": {
            "credits start": (0, 5),
            "main theme": (5, 15),
        },
        "description": "Awkward situation, someone messed up",
    },
    "directed by robert b weide": {
        "keywords": ["directed by robert", "robert b weide", "curb credits"],
        "typical_duration": (5, 15),
        "key_moments": {
            "freeze and credits": (0, 8),
        },
        "description": "Alternative curb ending, same energy",
    },
    "emotional damage": {
        "keywords": ["emotional damage", "steven he damage", "asian dad emotional damage"],
        "typical_duration": (3, 10),
        "key_moments": {
            "the line": (0, 3),
        },
        "description": "When someone gets roasted or hurt emotionally",
    },
    "why are you running": {
        "keywords": ["why are you running", "african interview running"],
        "typical_duration": (5, 15),
        "key_moments": {
            "question": (0, 3),
            "running": (2, 6),
        },
        "description": "Someone fleeing, avoiding something",
    },
    "that's the neat part": {
        "keywords": ["that's the neat part", "invincible that's the neat part", "you don't"],
        "typical_duration": (3, 10),
        "key_moments": {
            "the punchline": (0, 4),
        },
        "description": "When there's no solution/answer",
    },
    "oh no anyway": {
        "keywords": ["oh no anyway", "clarkson oh no", "jeremy clarkson anyway"],
        "typical_duration": (3, 10),
        "key_moments": {
            "oh no": (0, 2),
            "anyway": (2, 4),
        },
        "description": "Fake sympathy, not caring about something bad",
    },
    "he's speaking facts": {
        "keywords": ["he's speaking", "spitting facts", "speaking fax"],
        "typical_duration": (3, 10),
        "key_moments": {
            "agreement": (0, 3),
        },
        "description": "Strong agreement with a point being made",
    },
    "math lady": {
        "keywords": ["confused math lady", "math meme lady", "calculating meme"],
        "typical_duration": (5, 15),
        "key_moments": {
            "confusion": (0, 5),
            "equations appearing": (2, 8),
        },
        "description": "Confusion, trying to understand something complex",
    },
    "stonks": {
        "keywords": ["stonks meme", "meme man stonks", "stonks guy"],
        "typical_duration": (2, 8),
        "key_moments": {
            "stonks": (0, 3),
        },
        "description": "Financial decisions (usually bad ones presented as good)",
    },
    "this is fine": {
        "keywords": ["this is fine dog", "this is fine meme", "dog fire this is fine"],
        "typical_duration": (5, 15),
        "key_moments": {
            "sitting in fire": (0, 5),
            "this is fine": (2, 6),
        },
        "description": "Denial, pretending everything is okay when it's not",
    },
    "john cena": {
        "keywords": ["john cena meme", "and his name is", "unexpected cena"],
        "typical_duration": (5, 15),
        "key_moments": {
            "and his name is": (0, 3),
            "trumpets": (2, 8),
        },
        "description": "Unexpected reveal, something appearing out of nowhere",
    },
    "vin diesel family": {
        "keywords": ["vin diesel family", "dom toretto family", "fast and furious family"],
        "typical_duration": (5, 15),
        "key_moments": {
            "family": (0, 4),
        },
        "description": "Family mentions, found family, loyalty",
    },
    "metal gear solid alert": {
        "keywords": ["metal gear alert", "mgs alert", "snake alert sound"],
        "typical_duration": (2, 8),
        "key_moments": {
            "alert": (0, 3),
        },
        "description": "Sudden realization, being spotted, alert",
    },
    "gta wasted": {
        "keywords": ["gta wasted", "wasted gta", "gta death screen"],
        "typical_duration": (3, 10),
        "key_moments": {
            "wasted": (0, 4),
        },
        "description": "Failure, death, getting destroyed",
    },
    "windows xp shutdown": {
        "keywords": ["windows xp shutdown", "xp shutdown sound", "windows error"],
        "typical_duration": (3, 10),
        "key_moments": {
            "shutdown": (0, 4),
        },
        "description": "Brain shutdown, processing error, giving up",
    },
    "amongus": {
        "keywords": ["among us", "amongus meme", "sus among us"],
        "typical_duration": (3, 15),
        "key_moments": {
            "sus": (0, 3),
            "imposter": (2, 6),
        },
        "description": "Something suspicious, untrustworthy",
    },
    "mission failed": {
        "keywords": ["mission failed", "we'll get em next time", "cod mission failed"],
        "typical_duration": (3, 10),
        "key_moments": {
            "mission failed": (0, 5),
        },
        "description": "Failure, task not completed",
    },
    "wide putin": {
        "keywords": ["wide putin", "putin walking", "wide putin song"],
        "typical_duration": (10, 30),
        "key_moments": {
            "walking": (0, 10),
        },
        "description": "Power walking, dominance, assertiveness",
    },
}

# Categories for fallback suggestions
CLIP_CATEGORIES = {
    "reaction_positive": [
        "lets go meme",
        "pogchamp reaction",
        "kid yes",
        "success kid",
        "victory royale",
    ],
    "reaction_negative": [
        "disappointed cricket fan",
        "facepalm picard",
        "visible frustration",
        "screaming internally",
    ],
    "reaction_shocked": [
        "shocked face meme",
        "jaw drop reaction",
        "dramatic chipmunk",
        "dramatic look",
    ],
    "reaction_laughing": [
        "wheeze laugh meme",
        "crying laughing",
        "try not to laugh fail",
    ],
    "transition_dramatic": [
        "dun dun dun",
        "dramatic music meme",
        "dramatic reveal",
    ],
    "emphasis_money": [
        "money rain meme",
        "stonks",
        "mr krabs money",
        "breaking bad money pile",
    ],
    "emphasis_smart": [
        "galaxy brain",
        "big brain time",
        "200 iq play",
        "anime glasses push",
    ],
    "emphasis_dumb": [
        "smooth brain",
        "confused unga bunga",
        "he a little confused but he got the spirit",
    ],
}


def get_meme_info(meme_name: str) -> dict | None:
    """Get info about a known meme for better clip selection."""
    # Direct match
    if meme_name.lower() in MEME_DATABASE:
        return MEME_DATABASE[meme_name.lower()]
    
    # Partial match
    for key, info in MEME_DATABASE.items():
        if meme_name.lower() in key or key in meme_name.lower():
            return info
        # Check keywords
        for keyword in info.get("keywords", []):
            if keyword in meme_name.lower() or meme_name.lower() in keyword:
                return info
    
    return None


def suggest_alternative_searches(clip_description: str) -> list[str]:
    """Suggest alternative search queries based on clip description."""
    description_lower = clip_description.lower()
    
    suggestions = []
    
    # Check categories
    for category, queries in CLIP_CATEGORIES.items():
        category_words = category.split("_")
        if any(word in description_lower for word in category_words):
            suggestions.extend(queries[:2])
    
    # Check meme database
    for meme_name, info in MEME_DATABASE.items():
        if any(word in description_lower for word in meme_name.split()):
            suggestions.append(info["keywords"][0])
    
    return suggestions[:5]
