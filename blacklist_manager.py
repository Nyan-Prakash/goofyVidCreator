#!/usr/bin/env python3
"""
Manage video blacklist - easily block videos that keep getting selected incorrectly.
"""

import sys
from pathlib import Path


def show_blacklist():
    """Display current blacklist."""
    print("\n📋 Current Video Blacklist")
    print("=" * 60)
    
    # Read from smart_segmenter.py
    segmenter_path = Path(__file__).parent / "src" / "vo2viz" / "ai" / "smart_segmenter.py"
    
    if not segmenter_path.exists():
        print("❌ Could not find smart_segmenter.py")
        return
    
    content = segmenter_path.read_text()
    
    # Extract blacklist
    in_video_ids = False
    in_patterns = False
    
    print("\n🚫 Blacklisted Video IDs:")
    for line in content.split("\n"):
        if "BLACKLISTED_VIDEO_IDS = {" in line:
            in_video_ids = True
            continue
        if in_video_ids:
            if "}" in line:
                in_video_ids = False
                continue
            if '"' in line:
                video_id = line.split('"')[1]
                comment = line.split('#')[1].strip() if '#' in line else "No description"
                print(f"  • {video_id:<15} - {comment}")
    
    print("\n🚫 Blacklisted Title Patterns:")
    for line in content.split("\n"):
        if "BLACKLISTED_PATTERNS = [" in line:
            in_patterns = True
            continue
        if in_patterns:
            if "]" in line and "BLACKLISTED_PATTERNS" not in line:
                in_patterns = False
                continue
            if '"' in line:
                pattern = line.split('"')[1]
                comment = line.split('#')[1].strip() if '#' in line else ""
                print(f"  • '{pattern}' {f'- {comment}' if comment else ''}")
    
    print("\n" + "=" * 60)


def add_video_id(video_id: str, reason: str = ""):
    """Add a video ID to the blacklist."""
    segmenter_path = Path(__file__).parent / "src" / "vo2viz" / "ai" / "smart_segmenter.py"
    
    if not segmenter_path.exists():
        print("❌ Could not find smart_segmenter.py")
        return
    
    content = segmenter_path.read_text()
    
    # Check if already blacklisted
    if f'"{video_id}"' in content:
        print(f"⚠️  Video ID {video_id} is already blacklisted")
        return
    
    # Find BLACKLISTED_VIDEO_IDS section and add
    lines = content.split("\n")
    new_lines = []
    
    for i, line in enumerate(lines):
        new_lines.append(line)
        if "BLACKLISTED_VIDEO_IDS = {" in line:
            # Add the new video ID on next line
            indent = "        "
            comment = f"  # {reason}" if reason else ""
            new_lines.append(f'{indent}"{video_id}",{comment}')
    
    segmenter_path.write_text("\n".join(new_lines))
    print(f"✅ Added {video_id} to blacklist")
    print("⚠️  Remember to clear cache: vo2viz clear-cache --all")


def add_pattern(pattern: str, reason: str = ""):
    """Add a title pattern to the blacklist."""
    segmenter_path = Path(__file__).parent / "src" / "vo2viz" / "ai" / "smart_segmenter.py"
    
    if not segmenter_path.exists():
        print("❌ Could not find smart_segmenter.py")
        return
    
    content = segmenter_path.read_text()
    
    # Check if already blacklisted
    if f'"{pattern}"' in content:
        print(f"⚠️  Pattern '{pattern}' is already blacklisted")
        return
    
    # Find BLACKLISTED_PATTERNS section and add
    lines = content.split("\n")
    new_lines = []
    
    for i, line in enumerate(lines):
        new_lines.append(line)
        if "BLACKLISTED_PATTERNS = [" in line:
            # Add the new pattern on next line
            indent = "        "
            comment = f"  # {reason}" if reason else ""
            new_lines.append(f'{indent}"{pattern}",{comment}')
    
    segmenter_path.write_text("\n".join(new_lines))
    print(f"✅ Added pattern '{pattern}' to blacklist")
    print("⚠️  Remember to clear cache: vo2viz clear-cache --all")


def main():
    """CLI entry point."""
    if len(sys.argv) < 2:
        print("🚫 Video Blacklist Manager")
        print("\nUsage:")
        print("  python blacklist_manager.py show")
        print("  python blacklist_manager.py add-id <video_id> [reason]")
        print("  python blacklist_manager.py add-pattern <pattern> [reason]")
        print("\nExamples:")
        print("  python blacklist_manager.py show")
        print("  python blacklist_manager.py add-id pviYWzu0dzk 'Oprah car - wrong timing'")
        print("  python blacklist_manager.py add-pattern 'charlie bit my finger' 'overused'")
        return
    
    command = sys.argv[1]
    
    if command == "show":
        show_blacklist()
    
    elif command == "add-id":
        if len(sys.argv) < 3:
            print("❌ Please provide a video ID")
            return
        video_id = sys.argv[2]
        reason = " ".join(sys.argv[3:]) if len(sys.argv) > 3 else ""
        add_video_id(video_id, reason)
    
    elif command == "add-pattern":
        if len(sys.argv) < 3:
            print("❌ Please provide a title pattern")
            return
        pattern = sys.argv[2]
        reason = " ".join(sys.argv[3:]) if len(sys.argv) > 3 else ""
        add_pattern(pattern, reason)
    
    else:
        print(f"❌ Unknown command: {command}")
        print("Available commands: show, add-id, add-pattern")


if __name__ == "__main__":
    main()
