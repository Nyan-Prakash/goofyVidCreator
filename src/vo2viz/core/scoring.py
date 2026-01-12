"""Candidate scoring and ranking with diversity constraints."""

import logging
import math
import re
from datetime import datetime, timedelta, timezone

from vo2viz.models.beat import Beat, CutawayStyle
from vo2viz.models.candidate import ScoreBreakdown, VideoCandidate
from vo2viz.models.config import ScoringConfig
from typing import Optional

logger = logging.getLogger(__name__)


def _calculate_relevance_score(
    candidate: VideoCandidate,
    keywords: list[str],
) -> float:
    """Calculate relevance score based on keyword matching.

    Matches against title and description. Prioritizes literal/exact matches
    and penalizes generic compilations or reaction videos.
    """
    if not keywords:
        return 0.5  # Neutral if no keywords

    # Normalize keywords
    keywords_lower = {kw.lower() for kw in keywords}

    # Check title
    title_lower = candidate.title.lower()
    title_words = set(re.findall(r"\b\w+\b", title_lower))
    title_matches = len(title_words & keywords_lower)

    # Check description (first 500 chars)
    desc_text = candidate.description[:500].lower()
    desc_words = set(re.findall(r"\b\w+\b", desc_text))
    desc_matches = len(desc_words & keywords_lower)

    # BONUS: Exact phrase match in title (literal clips)
    exact_bonus = 0.0
    for keyword in keywords_lower:
        if len(keyword) > 3 and keyword in title_lower:
            exact_bonus += 0.15  # Boost for exact matches

    # PENALTY: Non-literal content (compilations, reactions, etc.)
    non_literal_keywords = [
        "compilation", "reaction", "reactions", "reacting to",
        "top 10", "best of", "moments", "explained", "analysis",
        "review", "breakdown", "commentary", "all", "every"
    ]
    
    penalty = 0.0
    for bad_kw in non_literal_keywords:
        if bad_kw in title_lower:
            penalty += 0.25  # Heavy penalty for non-literal content
    
    # HEAVY PENALTY: Background/aesthetic content (Matrix code, abstract, etc.)
    aesthetic_keywords = [
        "backdrop", "background", "wallpaper", "screensaver",
        "matrix code", "raining code", "digital rain", "code rain",
        "ambient", "relaxing", "lo-fi", "lofi", "study music",
        "asmr", "white noise", "rain sounds", "10 hours", "1 hour loop"
    ]
    for bad_kw in aesthetic_keywords:
        if bad_kw in title_lower:
            penalty += 0.50  # Very heavy penalty for aesthetic/background content
    
    # HEAVY PENALTY: SFX-only content (no visual)
    sfx_keywords = [
        "sound effect", "sfx", "audio only", "bruh sound",
        "vine boom", "mlg sound", "emotional damage"
    ]
    for bad_kw in sfx_keywords:
        if bad_kw in title_lower:
            penalty += 0.50  # Very heavy penalty for SFX-only
    
    # HEAVY PENALTY: Royalty-free/stock content
    stock_keywords = [
        "no copyright", "royalty free", "free to use", "copyright free",
        "stock footage", "free stock"
    ]
    for bad_kw in stock_keywords:
        if bad_kw in title_lower:
            penalty += 0.40  # Heavy penalty for generic stock
    
    # Weight title matches higher
    total_matches = title_matches * 2 + desc_matches
    max_possible = len(keywords) * 3  # 2 for title + 1 for desc

    base_score = min(total_matches / max(max_possible, 1), 1.0)
    final_score = base_score + exact_bonus - penalty
    
    return max(0.0, min(final_score, 1.0))


def _calculate_quality_score(candidate: VideoCandidate) -> float:
    """Calculate quality score based on view count.

    Uses aggressive logarithmic scaling to prevent viral classics (100M+ views)
    from dominating over more relevant clips with 100K-1M views.
    """
    if candidate.view_count <= 0:
        return 0.3  # Baseline for unknown

    # Aggressive log scale to compress the range:
    # 10K views = 0.40
    # 100K views = 0.55
    # 1M views = 0.70
    # 10M views = 0.85
    # 100M views = 1.0
    log_views = math.log10(max(candidate.view_count, 1))

    # Scale: 4 (10K) to 8 (100M) -> 0.4 to 1.0
    score = (log_views - 4) / 4 * 0.6 + 0.4
    return max(0.0, min(score, 1.0))


def _calculate_recency_score(candidate: VideoCandidate) -> float:
    """Calculate recency score preferring videos from 2020+.

    Heavily penalizes old viral classics (pre-2018) to avoid repetitive clips.
    Modern clips (2020+) get highest scores.
    """
    if not candidate.published_at:
        return 0.5  # Neutral if unknown

    now = datetime.now(timezone.utc)
    age_days = (now - candidate.published_at).days
    age_years = age_days / 365

    # PRIORITY: Modern clips (0-2 years old) = BEST
    if age_years <= 2:
        return 1.0
    
    # GOOD: Recent clips (2-4 years) = GOOD
    elif age_years <= 4:
        return 0.85
    
    # OK: Somewhat recent (4-6 years, 2018-2020) = OK
    elif age_years <= 6:
        return 0.60
    
    # BAD: Old clips (6-10 years, 2014-2018) = PENALIZED
    elif age_years <= 10:
        return 0.30
    
    # VERY BAD: Ancient viral classics (10+ years, pre-2014) = HEAVILY PENALIZED
    else:
        return 0.10  # Nearly eliminates Charlie Bit My Finger, old Oprah, etc.


def _calculate_duration_fit_score(
    candidate: VideoCandidate,
    config: ScoringConfig,
) -> float:
    """Calculate duration fit score.

    Prefers short, literal clips (10s-2min) over long compilations or full episodes.
    Memes are typically 10-60 seconds, so prioritize those.
    
    IDEAL: 10-60 seconds (the actual meme clip)
    GOOD: 60-120 seconds (clean upload with minimal intro)
    OK: 5-10 seconds or 2-5 minutes
    BAD: Under 5 seconds (too short) or over 5 minutes (likely compilation)
    """
    duration = candidate.duration_seconds
    if duration <= 0:
        return 0.5  # Neutral if unknown

    # OPTIMAL: 10-60 seconds (literal meme clips - this is where the gold is!)
    if 10 <= duration <= 60:
        return 1.0
    
    # VERY GOOD: 60-120 seconds (clean uploads, slightly longer memes)
    elif 60 < duration <= 120:
        return 0.90
    
    # GOOD: 5-10 seconds (might be the actual clip but very short)
    elif 5 <= duration < 10:
        return 0.70
    
    # OK: 2-5 minutes (could be full video with some context)
    elif 120 < duration <= 300:
        return 0.50
    
    # BAD: Under 5 seconds (might be too short to use)
    elif duration < 5:
        return 0.40
    
    # BAD: 5-10 minutes (likely compilation or full video)
    elif 300 < duration <= 600:
        return 0.25
    
    # VERY BAD: 10-30 minutes (definitely compilation/episode)
    elif 600 < duration <= 1800:
        return 0.15
    
    # TERRIBLE: 30+ minutes or "10 hours" type videos
    else:
        return 0.05  # Nearly eliminate these


def _calculate_timestamp_bonus(candidate: VideoCandidate) -> float:
    """Calculate bonus for having timestamp hints."""
    if not candidate.timestamp_hints:
        return 0.0

    # More chapters = better (up to a point)
    chapter_count = len(candidate.timestamp_hints)

    if chapter_count >= 5:
        return 1.0
    elif chapter_count >= 3:
        return 0.8
    elif chapter_count >= 1:
        return 0.5

    return 0.0


def calculate_humor_potential_score(candidate: VideoCandidate) -> float:
    """Calculate how funny/memeable a clip is (deterministic).

    Scoring factors:
    - Title humor markers (meme, wtf, bruh, fail, etc.)
    - Viral velocity (views per day since upload)
    - Channel credibility (meme channels vs educational)
    - Engagement indicators in title/description

    Returns:
        Score from 0-1 where 1 = maximum humor potential
    """
    score = 0.0

    # FACTOR 1: Humor keywords in title
    humor_markers = {
        "tier_1": ["meme", "wtf", "bruh", "fail", "epic", "legendary", "cursed"],  # 0.20
        "tier_2": ["funny", "hilarious", "reaction", "shocked", "confused", "cringe"],  # 0.15
        "tier_3": ["original", "classic", "iconic", "official", "best"],  # 0.10
    }

    title_lower = candidate.title.lower()

    # Check tier 1 first (highest priority)
    if any(kw in title_lower for kw in humor_markers["tier_1"]):
        score += 0.20
    elif any(kw in title_lower for kw in humor_markers["tier_2"]):
        score += 0.15
    elif any(kw in title_lower for kw in humor_markers["tier_3"]):
        score += 0.10

    # FACTOR 2: Viral velocity (views per day since upload)
    if candidate.published_at and candidate.view_count > 0:
        now = datetime.now(timezone.utc)
        age_days = (now - candidate.published_at).days

        if age_days > 0:
            views_per_day = candidate.view_count / age_days

            if views_per_day > 100_000:  # Extremely viral
                score += 0.25
            elif views_per_day > 10_000:  # Very viral
                score += 0.15
            elif views_per_day > 1_000:  # Moderately viral
                score += 0.10

    # FACTOR 3: Channel credibility
    meme_channel_indicators = ["meme", "clips", "moments", "compilation", "best of"]
    channel_lower = candidate.channel_name.lower()

    if any(ind in channel_lower for ind in meme_channel_indicators):
        score += 0.10

    # FACTOR 4: Description engagement indicators
    desc_lower = candidate.description.lower()
    engagement_keywords = ["subscribe", "like", "follow", "viral", "trending"]

    if any(kw in desc_lower for kw in engagement_keywords):
        score += 0.05

    return min(1.0, score)


def calculate_meme_recognizability(
    candidate: VideoCandidate,
    visual_metrics: dict[str, float | int] | None = None,
) -> float:
    """Calculate how viral/iconic a meme clip is (deterministic).

    Scoring factors:
    - Viral view count (10M+ = must use)
    - Short duration (5-60s = sweet spot for memes)
    - Low text density (avoid lyric videos)
    - High motion (action clips)
    - Face detection (reaction clips)
    - Blacklist keywords (compilations, 10 hours, etc.)

    Args:
        candidate: Video candidate to score
        visual_metrics: Optional visual analysis from VisualQualityAnalyzer

    Returns:
        Score from 0-1 where 1 = maximum recognizability
    """
    score = 0.0

    # RULE 1: Viral view count (logarithmic)
    if candidate.view_count > 10_000_000:  # 10M+ = viral meme
        score += 0.25
    elif candidate.view_count > 1_000_000:  # 1M+ = popular
        score += 0.15
    elif candidate.view_count > 100_000:  # 100K+ = decent
        score += 0.05

    # RULE 2: Short duration = meme clip (NOT compilation)
    duration = candidate.duration_seconds

    if 5 <= duration <= 60:  # 5-60 seconds = perfect meme length
        score += 0.20
    elif duration < 5:  # Too short, might be GIF
        score += 0.10
    elif 60 < duration <= 300:  # 1-5 minutes = ok
        score += 0.05
    # Longer videos get no bonus

    # RULE 3: Visual quality metrics (if available)
    if visual_metrics:
        # Low text density = actual footage (not lyric video)
        text_density = visual_metrics.get("text_density_score", 0.5)
        if text_density > 0.7:  # Mostly visual
            score += 0.20
        elif text_density < 0.3:  # Lyric video penalty
            score -= 0.15

        # Motion = action (not static image)
        motion = visual_metrics.get("motion_score", 0.0)
        if motion > 0.6:
            score += 0.15

        # Faces = reactions (good for memes)
        face_count = visual_metrics.get("face_count", 0)
        if face_count >= 1:
            score += 0.10

    # RULE 4: Title keyword blacklist
    bad_keywords = [
        "compilation",
        "10 hours",
        "extended",
        "full episode",
        "full movie",
        "reaction to",
        "explained",
        "analysis",
        "lyric video",
        "lyrics",
        "karaoke",
        "instrumental",
    ]

    title_lower = candidate.title.lower()
    desc_lower = candidate.description.lower()

    if any(bad in title_lower or bad in desc_lower for bad in bad_keywords):
        score -= 0.25

    return max(0.0, min(1.0, score))


def score_candidate(
    candidate: VideoCandidate,
    beat: Beat,
    config: ScoringConfig,
) -> VideoCandidate:
    """Score a single candidate for a beat.

    Modifies candidate in place with score breakdown.
    """
    breakdown = ScoreBreakdown(
        relevance=_calculate_relevance_score(candidate, beat.keywords),
        quality=_calculate_quality_score(candidate),
        recency=_calculate_recency_score(candidate),
        duration_fit=_calculate_duration_fit_score(candidate, config),
        timestamp_bonus=_calculate_timestamp_bonus(candidate),
        diversity_penalty=0.0,  # Applied later
    )

    candidate.score_breakdown = breakdown
    candidate.total_score = breakdown.total

    # Add relevance notes
    if breakdown.relevance >= 0.7:
        if "high_relevance" not in candidate.notes:
            candidate.notes.append("high_relevance")

    return candidate


def apply_diversity_constraints(
    candidates: list[VideoCandidate],
    max_per_channel: int = 2,
    top_n: int = 10,
) -> list[VideoCandidate]:
    """Apply diversity constraints to ranked candidates.

    Ensures no single channel dominates the top results.

    Args:
        candidates: Pre-sorted list of candidates (highest score first)
        max_per_channel: Maximum videos per channel in top results
        top_n: Number of top results to apply constraints to

    Returns:
        Reordered list with diversity constraints applied
    """
    if not candidates:
        return candidates

    # Sort by score first
    sorted_candidates = sorted(candidates, key=lambda c: c.total_score, reverse=True)

    result = []
    overflow = []
    channel_count: dict[str, int] = {}

    for candidate in sorted_candidates:
        channel = candidate.channel_id or candidate.channel_name

        if channel_count.get(channel, 0) < max_per_channel:
            result.append(candidate)
            channel_count[channel] = channel_count.get(channel, 0) + 1
        else:
            # Apply diversity penalty
            if candidate.score_breakdown:
                candidate.score_breakdown.diversity_penalty = 0.1
                candidate.total_score = candidate.score_breakdown.total
            overflow.append(candidate)

    # Add overflow at the end
    result.extend(overflow)

    return result[:top_n] if top_n else result


def score_and_rank_candidates(
    candidates: list[VideoCandidate],
    beat: Beat,
    config: Optional[ScoringConfig] = None,
) -> list[VideoCandidate]:
    """Score and rank all candidates for a beat.

    Args:
        candidates: List of video candidates
        beat: The beat to score against
        config: Scoring configuration

    Returns:
        Ranked list of candidates with scores
    """
    if config is None:
        config = ScoringConfig()

    # Score each candidate
    for candidate in candidates:
        score_candidate(candidate, beat, config)

    # Apply diversity constraints
    ranked = apply_diversity_constraints(
        candidates,
        max_per_channel=config.max_per_channel,
    )

    return ranked


def penalize_adjacent_channel_repetition(
    current_candidates: list[VideoCandidate],
    previous_top_candidate: Optional[VideoCandidate],
    penalty: float = 0.1,
) -> list[VideoCandidate]:
    """Penalize candidates if they're from same channel as previous beat's top pick.

    Args:
        current_candidates: Candidates for current beat
        previous_top_candidate: Top candidate from previous beat
        penalty: Score penalty to apply

    Returns:
        Candidates with penalties applied
    """
    if not previous_top_candidate:
        return current_candidates

    prev_channel = previous_top_candidate.channel_id or previous_top_candidate.channel_name

    for candidate in current_candidates:
        current_channel = candidate.channel_id or candidate.channel_name

        if current_channel == prev_channel and candidate.score_breakdown:
            candidate.score_breakdown.diversity_penalty += penalty
            candidate.total_score = candidate.score_breakdown.total

    # Re-sort after penalties
    return sorted(current_candidates, key=lambda c: c.total_score, reverse=True)
