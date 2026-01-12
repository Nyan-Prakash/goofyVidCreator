"""Video downloader using yt-dlp."""

import hashlib
import logging
import os
from pathlib import Path
from typing import Any, Optional

import yt_dlp

logger = logging.getLogger(__name__)


def _ytdlp_cookie_opts() -> dict[str, Any]:
    """Build yt-dlp cookie options from environment variables.

    Supports:
    - YTDLP_COOKIES: Path to Netscape format cookie file
    - YTDLP_COOKIEFILE: Alternative name for cookie file path
    - YTDLP_COOKIES_FROM_BROWSER: Browser to extract cookies from (e.g., 'chrome', 'firefox', 'safari')

    Returns:
        Dictionary of cookie options for yt-dlp
    """
    opts: dict[str, Any] = {}
    cookie_file = os.environ.get("YTDLP_COOKIES") or os.environ.get("YTDLP_COOKIEFILE")
    cookies_from_browser = os.environ.get("YTDLP_COOKIES_FROM_BROWSER")

    if cookies_from_browser:
        parts = cookies_from_browser.split(":", 1)
        opts["cookiesfrombrowser"] = tuple(parts)
        logger.info(f"Using cookies from browser: {cookies_from_browser}")
    elif cookie_file:
        # Validate cookie file exists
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


class VideoDownloader:
    """Download videos from YouTube using yt-dlp."""

    def __init__(self, cache_dir: Path):
        """Initialize the downloader.
        
        Args:
            cache_dir: Directory to store downloaded videos
        """
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def download(self, video_id: str, video_url: Optional[str] = None, max_duration: int = 3600) -> Path:
        """Download a video and return the path to the file.
        
        Args:
            video_id: YouTube video ID
            video_url: Full YouTube URL (optional, will be constructed if not provided)
            max_duration: Maximum video duration in seconds (default: 3600 = 1 hour)
            
        Returns:
            Path to the downloaded video file
            
        Raises:
            Exception: If download fails or video is too long
        """
        if video_url is None:
            video_url = f"https://www.youtube.com/watch?v={video_id}"

        # Generate output path (always re-download to get fresh clips)
        video_hash = hashlib.md5(video_id.encode()).hexdigest()[:12]
        output_path = self.cache_dir / f"{video_hash}.mp4"

        # Delete existing file if present to force fresh download
        if output_path.exists():
            logger.info(f"Removing cached video {video_id} to download fresh")
            output_path.unlink()

        # First, check video duration WITHOUT downloading
        logger.info(f"Checking video {video_id} duration...")
        info_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
            **_ytdlp_cookie_opts(),
        }
        
        try:
            with yt_dlp.YoutubeDL(info_opts) as ydl:
                info = ydl.extract_info(video_url, download=False)
                duration = info.get('duration', 0)
                
                if duration > max_duration:
                    raise Exception(
                        f"Video too long: {duration}s (max: {max_duration}s / {max_duration/3600:.1f}h). "
                        f"Skipping '{info.get('title', 'Unknown')}'."
                    )
                
                logger.info(f"Video duration: {duration}s ({duration/60:.1f}m) - OK to download")
        except Exception as e:
            logger.error(f"Failed to check video info for {video_id}: {e}")
            raise

        logger.info(f"Downloading video {video_id} from {video_url}")

        ydl_opts: dict[str, Any] = {
            "format": "bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[ext=mp4][height<=1080]/best",
            "outtmpl": str(output_path),
            "quiet": False,
            "no_warnings": False,
            "extract_flat": False,
            "socket_timeout": 30,
            "retries": 3,
            "merge_output_format": "mp4",
            **_ytdlp_cookie_opts(),
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([video_url])
            logger.info(f"Successfully downloaded {video_id} to {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Failed to download {video_id}: {e}")
            raise


def download_video(video_id: str, cache_dir: Path, video_url: Optional[str] = None) -> Path:
    """Convenience function to download a single video.
    
    Args:
        video_id: YouTube video ID
        cache_dir: Directory to store downloaded videos
        video_url: Full YouTube URL (optional)
        
    Returns:
        Path to the downloaded video file
    """
    downloader = VideoDownloader(cache_dir)
    return downloader.download(video_id, video_url)


def download_videos_for_storyboard(
    storyboard_data: dict[str, Any],
    cache_dir: Path,
    max_downloads: Optional[int] = None,
) -> dict[str, Path]:
    """Download all top-ranked videos from a storyboard.
    
    Args:
        storyboard_data: Parsed storyboard.json data
        cache_dir: Directory to store downloaded videos
        max_downloads: Maximum number of videos to download (None for all)
        
    Returns:
        Dictionary mapping video_id to local file path
    """
    downloader = VideoDownloader(cache_dir)
    downloaded: dict[str, Path] = {}
    
    beats = storyboard_data.get("beats", [])
    download_count = 0
    
    for beat in beats:
        candidates = beat.get("candidates", [])
        if not candidates:
            continue
            
        # Download top candidate for this beat
        top_candidate = candidates[0]
        video_id = top_candidate.get("video_id")
        video_url = top_candidate.get("url")
        
        if not video_id:
            continue
            
        if video_id in downloaded:
            continue  # Already downloaded
            
        try:
            path = downloader.download(video_id, video_url)
            downloaded[video_id] = path
            download_count += 1
            
            if max_downloads and download_count >= max_downloads:
                logger.info(f"Reached download limit of {max_downloads}")
                break
                
        except Exception as e:
            logger.warning(f"Skipping video {video_id} due to download error: {e}")
            continue
    
    logger.info(f"Downloaded {len(downloaded)} videos")
    return downloaded
