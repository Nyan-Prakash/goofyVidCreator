"""YouTube client using yt-dlp for search and metadata."""

import hashlib
import json
import logging
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from vo2viz.models.candidate import VideoCandidate
from vo2viz.models.config import YouTubeConfig
from typing import Optional

logger = logging.getLogger(__name__)


def _ytdlp_cookie_opts() -> dict[str, object]:
    """Build yt-dlp cookie options from environment variables.

    Supports:
    - YTDLP_COOKIES: Path to Netscape format cookie file
    - YTDLP_COOKIEFILE: Alternative name for cookie file path
    - YTDLP_COOKIES_FROM_BROWSER: Browser to extract cookies from (e.g., 'chrome', 'firefox', 'safari')

    Returns:
        Dictionary of cookie options for yt-dlp
    """
    opts: dict[str, object] = {}
    cookie_file = os.environ.get("YTDLP_COOKIES") or os.environ.get("YTDLP_COOKIEFILE")
    cookies_from_browser = os.environ.get("YTDLP_COOKIES_FROM_BROWSER")

    if cookies_from_browser:
        parts = cookies_from_browser.split(":", 1)
        opts["cookiesfrombrowser"] = tuple(parts)
        logger.info(f"Using cookies from browser: {cookies_from_browser}")
    elif cookie_file:
        # Validate cookie file exists
        from pathlib import Path
        cookie_path = Path(cookie_file).expanduser()
        if not cookie_path.exists():
            logger.warning(
                f"Cookie file not found: {cookie_file}\n"
                f"To fix: Export cookies from your browser and update YTDLP_COOKIES in .env\n"
                f"Some videos may be inaccessible without cookies."
            )
        else:
            opts["cookiefile"] = str(cookie_path)
            logger.info(f"Using cookie file: {cookie_path}")
    else:
        # No cookies configured - this is fine for public videos
        logger.debug("No cookies configured (set YTDLP_COOKIES in .env for restricted content)")

    return opts


class YouTubeQuotaExceededError(Exception):
    """Raised when YouTube API quota is exceeded (not used with yt-dlp)."""
    pass


class YouTubeClient:
    """YouTube client using yt-dlp for searching."""

    def __init__(self, config: YouTubeConfig, cache_dir: Optional[Path] = None):
        """Initialize the YouTube client.

        Args:
            config: YouTube configuration
            cache_dir: Directory for caching API responses
        """
        self.config = config
        self.cache_dir = cache_dir
        self._request_times: list[float] = []

        # Rate limiting: max 30 requests per minute to be nice to YouTube
        self._rate_limit = 30
        self._rate_window = 60.0

        if cache_dir:
            cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_key(self, query: str, max_results: int) -> str:
        """Generate cache key for a query."""
        key_str = f"{query}:{max_results}"
        return hashlib.sha256(key_str.encode()).hexdigest()[:16]

    def _get_cache_path(self, cache_key: str) -> Optional[Path]:
        """Get cache file path."""
        if not self.cache_dir:
            return None
        return self.cache_dir / f"yt_search_{cache_key}.json"

    def _load_from_cache(self, cache_key: str) -> Optional[list[VideoCandidate]]:
        """Load results from cache if valid."""
        cache_path = self._get_cache_path(cache_key)
        if not cache_path or not cache_path.exists():
            return None

        try:
            with open(cache_path) as f:
                data = json.load(f)

            # Check TTL
            cached_at = datetime.fromisoformat(data["cached_at"])
            ttl = timedelta(hours=self.config.cache_ttl_hours)
            if datetime.now(timezone.utc) - cached_at > ttl:
                logger.debug(f"Cache expired for {cache_key}")
                return None

            # Parse candidates
            candidates = [VideoCandidate.model_validate(c) for c in data["candidates"]]
            logger.debug(f"Loaded {len(candidates)} candidates from cache")
            return candidates

        except Exception as e:
            logger.warning(f"Failed to load cache: {e}")
            return None

    def _save_to_cache(self, cache_key: str, candidates: list[VideoCandidate]) -> None:
        """Save results to cache."""
        cache_path = self._get_cache_path(cache_key)
        if not cache_path:
            return

        try:
            data = {
                "cached_at": datetime.now(timezone.utc).isoformat(),
                "candidates": [c.model_dump(mode="json") for c in candidates],
            }
            with open(cache_path, "w") as f:
                json.dump(data, f, default=str)
        except Exception as e:
            logger.warning(f"Failed to save cache: {e}")

    def _wait_for_rate_limit(self) -> None:
        """Wait if rate limit would be exceeded."""
        now = time.time()

        # Remove old requests outside window
        self._request_times = [t for t in self._request_times if now - t < self._rate_window]

        # Wait if at limit
        if len(self._request_times) >= self._rate_limit:
            oldest = min(self._request_times)
            wait_time = self._rate_window - (now - oldest) + 0.1
            if wait_time > 0:
                logger.debug(f"Rate limit reached, waiting {wait_time:.1f}s")
                time.sleep(wait_time)

        self._request_times.append(time.time())

    def _search_ytdlp(self, query: str, max_results: int) -> list[VideoCandidate]:
        """Search YouTube using yt-dlp."""
        import yt_dlp

        self._wait_for_rate_limit()

        # yt-dlp search options
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': True,  # Don't download, just get metadata
            'ignoreerrors': True,
            **_ytdlp_cookie_opts(),
        }

        search_url = f"ytsearch{max_results}:{query}"
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                result = ydl.extract_info(search_url, download=False)
                
            if not result or 'entries' not in result:
                return []

            candidates = []
            for entry in result.get('entries', []):
                if not entry:
                    continue
                    
                try:
                    # Get duration (in seconds)
                    duration = entry.get('duration') or 0
                    
                    # Get view count
                    view_count = entry.get('view_count') or 0
                    
                    # Get upload date
                    published_at = None
                    upload_date = entry.get('upload_date')
                    if upload_date:
                        try:
                            published_at = datetime.strptime(upload_date, '%Y%m%d').replace(tzinfo=timezone.utc)
                        except:
                            pass
                    
                    # Get thumbnail
                    thumbnail_url = ""
                    thumbnails = entry.get('thumbnails', [])
                    if thumbnails:
                        # Get medium quality thumbnail
                        for thumb in thumbnails:
                            if thumb.get('url'):
                                thumbnail_url = thumb['url']
                                break
                    
                    candidate = VideoCandidate(
                        video_id=entry.get('id', ''),
                        title=entry.get('title', ''),
                        channel_id=entry.get('channel_id', '') or entry.get('uploader_id', ''),
                        channel_name=entry.get('channel', '') or entry.get('uploader', ''),
                        description=entry.get('description', '') or '',
                        view_count=view_count,
                        duration_seconds=duration,
                        published_at=published_at,
                        thumbnail_url=thumbnail_url,
                        query_source=query,
                    )
                    candidates.append(candidate)
                    
                except Exception as e:
                    logger.warning(f"Failed to parse search result: {e}")
                    continue

            logger.debug(f"yt-dlp search returned {len(candidates)} results for: {query}")
            return candidates

        except Exception as e:
            logger.error(f"yt-dlp search failed: {e}")
            return []

    def search(self, query: str, max_results: Optional[int] = None) -> list[VideoCandidate]:
        """Search YouTube for videos matching the query.

        Args:
            query: Search query string
            max_results: Maximum number of results (defaults to config value)

        Returns:
            List of video candidates
        """
        if max_results is None:
            max_results = self.config.max_results_per_query

        # Always search fresh - no caching to ensure we get the best clips
        candidates = self._search_ytdlp(query, max_results)
        return candidates

    def get_video_details(self, video_ids: list[str]) -> dict[str, VideoCandidate]:
        """Fetch detailed information for multiple videos using yt-dlp.

        Args:
            video_ids: List of YouTube video IDs

        Returns:
            Dict mapping video_id to VideoCandidate with full details
        """
        import yt_dlp

        if not video_ids:
            return {}

        results = {}
        
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,  # Get full metadata
            'ignoreerrors': True,
            **_ytdlp_cookie_opts(),
        }

        for video_id in video_ids:
            self._wait_for_rate_limit()
            
            try:
                url = f"https://www.youtube.com/watch?v={video_id}"
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                
                if not info:
                    continue

                # Get upload date
                published_at = None
                upload_date = info.get('upload_date')
                if upload_date:
                    try:
                        published_at = datetime.strptime(upload_date, '%Y%m%d').replace(tzinfo=timezone.utc)
                    except:
                        pass

                # Get thumbnail
                thumbnail_url = ""
                thumbnails = info.get('thumbnails', [])
                if thumbnails:
                    for thumb in thumbnails:
                        if thumb.get('url'):
                            thumbnail_url = thumb['url']
                            break

                candidate = VideoCandidate(
                    video_id=video_id,
                    title=info.get('title', ''),
                    channel_id=info.get('channel_id', '') or info.get('uploader_id', ''),
                    channel_name=info.get('channel', '') or info.get('uploader', ''),
                    description=info.get('description', '') or '',
                    view_count=info.get('view_count', 0) or 0,
                    duration_seconds=info.get('duration', 0) or 0,
                    published_at=published_at,
                    thumbnail_url=thumbnail_url,
                    query_source="",
                )
                results[video_id] = candidate

            except Exception as e:
                logger.warning(f"Failed to get details for {video_id}: {e}")
                continue

        return results
