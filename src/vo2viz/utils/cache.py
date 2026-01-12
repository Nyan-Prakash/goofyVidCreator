"""Caching utilities for vo2viz."""

import hashlib
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class FileCache:
    """Simple file-based cache with TTL support."""

    def __init__(self, cache_dir: Path, default_ttl_hours: int = 24):
        """Initialize the file cache.

        Args:
            cache_dir: Directory to store cache files
            default_ttl_hours: Default time-to-live in hours
        """
        self.cache_dir = cache_dir
        self.default_ttl = timedelta(hours=default_ttl_hours)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_path(self, key: str) -> Path:
        """Get the file path for a cache key."""
        # Hash the key to create a safe filename
        key_hash = hashlib.sha256(key.encode()).hexdigest()[:32]
        return self.cache_dir / f"{key_hash}.json"

    def get(self, key: str) -> Optional[Any]:
        """Get a value from the cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found/expired
        """
        cache_path = self._get_cache_path(key)

        if not cache_path.exists():
            return None

        try:
            with open(cache_path) as f:
                data = json.load(f)

            # Check TTL
            cached_at = datetime.fromisoformat(data["cached_at"])
            ttl_hours = data.get("ttl_hours", self.default_ttl.total_seconds() / 3600)
            ttl = timedelta(hours=ttl_hours)

            if datetime.now(timezone.utc) - cached_at > ttl:
                logger.debug(f"Cache expired for key: {key[:20]}...")
                cache_path.unlink(missing_ok=True)
                return None

            return data["value"]

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning(f"Failed to read cache for key {key[:20]}...: {e}")
            cache_path.unlink(missing_ok=True)
            return None

    def set(self, key: str, value: Any, ttl_hours: Optional[int] = None) -> None:
        """Set a value in the cache.

        Args:
            key: Cache key
            value: Value to cache (must be JSON-serializable)
            ttl_hours: Override default TTL for this entry
        """
        cache_path = self._get_cache_path(key)

        try:
            data = {
                "cached_at": datetime.now(timezone.utc).isoformat(),
                "ttl_hours": ttl_hours or (self.default_ttl.total_seconds() / 3600),
                "value": value,
            }

            with open(cache_path, "w") as f:
                json.dump(data, f, default=str)

        except (TypeError, OSError) as e:
            logger.warning(f"Failed to write cache for key {key[:20]}...: {e}")

    def delete(self, key: str) -> bool:
        """Delete a cache entry.

        Args:
            key: Cache key

        Returns:
            True if entry was deleted, False if not found
        """
        cache_path = self._get_cache_path(key)

        if cache_path.exists():
            cache_path.unlink()
            return True
        return False

    def clear(self) -> int:
        """Clear all cache entries.

        Returns:
            Number of entries cleared
        """
        count = 0
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                cache_file.unlink()
                count += 1
            except OSError:
                pass
        return count

    def cleanup_expired(self) -> int:
        """Remove expired cache entries.

        Returns:
            Number of entries removed
        """
        count = 0
        now = datetime.now(timezone.utc)

        for cache_file in self.cache_dir.glob("*.json"):
            try:
                with open(cache_file) as f:
                    data = json.load(f)

                cached_at = datetime.fromisoformat(data["cached_at"])
                ttl_hours = data.get("ttl_hours", self.default_ttl.total_seconds() / 3600)
                ttl = timedelta(hours=ttl_hours)

                if now - cached_at > ttl:
                    cache_file.unlink()
                    count += 1

            except (json.JSONDecodeError, KeyError, ValueError, OSError):
                # Remove corrupted cache files
                cache_file.unlink(missing_ok=True)
                count += 1

        return count


def hash_file(file_path: Path) -> str:
    """Generate a hash for a file.

    Uses first 1MB + file size for quick fingerprinting.

    Args:
        file_path: Path to file

    Returns:
        Hex hash string
    """
    hasher = hashlib.sha256()

    with open(file_path, "rb") as f:
        # Read first 1MB
        data = f.read(1024 * 1024)
        hasher.update(data)

    # Include file size
    hasher.update(str(file_path.stat().st_size).encode())

    return hasher.hexdigest()[:16]
