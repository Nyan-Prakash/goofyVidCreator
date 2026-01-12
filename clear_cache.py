#!/usr/bin/env python3
"""Clear all cached data (videos, searches, transcripts, meme database)."""

import shutil
from pathlib import Path


def clear_cache(verbose: bool = True) -> dict[str, int]:
    """Clear all cache directories and files.
    
    Args:
        verbose: Print progress messages
        
    Returns:
        Dictionary with counts of deleted items
    """
    stats = {
        "yt_searches": 0,
        "videos": 0,
        "transcripts": 0,
        "directories": 0,
        "total_mb": 0,
    }
    
    base_dir = Path(__file__).parent
    
    # Patterns to find and clear
    cache_patterns = [
        # YouTube search cache
        ("output*/cache/yt_search_*.json", "yt_searches"),
        ("data/cache/yt_search_*.json", "yt_searches"),
        
        # Downloaded videos
        ("output*/cache/videos/", "videos"),
        ("data/cache/*.mp4", "videos"),
        
        # Transcript cache
        ("output*/cache/transcript_*.json", "transcripts"),
        ("data/cache/transcript_*.json", "transcripts"),
    ]
    
    # Clear pattern-based caches
    for pattern, stat_key in cache_patterns:
        for path in base_dir.glob(pattern):
            try:
                if path.is_file():
                    size_mb = path.stat().st_size / (1024 * 1024)
                    stats["total_mb"] += size_mb
                    path.unlink()
                    stats[stat_key] += 1
                    if verbose:
                        print(f"  ✓ Deleted: {path.relative_to(base_dir)}")
                        
                elif path.is_dir():
                    # Count files in directory before deletion
                    file_count = len(list(path.glob("*")))
                    if file_count > 0:
                        for file in path.glob("*"):
                            if file.is_file():
                                stats["total_mb"] += file.stat().st_size / (1024 * 1024)
                        shutil.rmtree(path)
                        stats[stat_key] += file_count
                        stats["directories"] += 1
                        if verbose:
                            print(f"  ✓ Deleted directory: {path.relative_to(base_dir)} ({file_count} files)")
                            
            except Exception as e:
                if verbose:
                    print(f"  ✗ Error deleting {path}: {e}")
    
    # Clear meme database cache
    meme_db_path = Path.home() / ".cache" / "vo2viz" / "extended_meme_database.json"
    if meme_db_path.exists():
        try:
            size_mb = meme_db_path.stat().st_size / (1024 * 1024)
            stats["total_mb"] += size_mb
            meme_db_path.unlink()
            if verbose:
                print(f"  ✓ Deleted: {meme_db_path}")
        except Exception as e:
            if verbose:
                print(f"  ✗ Error deleting meme database: {e}")
    
    return stats


def main():
    """CLI entry point."""
    import sys
    
    print("🗑️  Clearing all caches...")
    print()
    
    stats = clear_cache(verbose=True)
    
    print()
    print("=" * 60)
    print("📊 Cache Cleanup Summary:")
    print(f"  • YouTube searches cleared: {stats['yt_searches']}")
    print(f"  • Videos deleted: {stats['videos']}")
    print(f"  • Transcripts cleared: {stats['transcripts']}")
    print(f"  • Directories removed: {stats['directories']}")
    print(f"  • Total space freed: {stats['total_mb']:.2f} MB")
    print("=" * 60)
    print()
    print("✅ All caches cleared! Next run will fetch fresh data.")
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
