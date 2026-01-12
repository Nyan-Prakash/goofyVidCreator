#!/usr/bin/env python3
"""
Test script to demonstrate word-level timing synchronization.

This script shows how the system detects silence gaps and creates
timing segments for precise video synchronization.

USAGE:
    PYTHONPATH=src python3 test_word_timing.py

REQUIREMENTS:
    Python 3.10+ (for union type syntax)
"""

from vo2viz.models.beat import Beat
from vo2viz.models.transcript import Word
from vo2viz.video_editor.word_timing import split_beat_by_silence, detect_silence_gaps


def test_basic_silence_detection():
    """Test basic silence gap detection between words."""
    print("=" * 70)
    print("TEST 1: Basic Silence Detection")
    print("=" * 70)

    # Simulate: "Hello world" [PAUSE 2s] "this is a test"
    words = [
        Word(text="Hello", start=0.0, end=0.5),
        Word(text="world", start=0.6, end=1.0),
        # 2-second pause here
        Word(text="this", start=3.0, end=3.3),
        Word(text="is", start=3.4, end=3.5),
        Word(text="a", start=3.6, end=3.7),
        Word(text="test", start=3.8, end=4.2),
    ]

    gaps = detect_silence_gaps(words, silence_threshold=0.5)

    print(f"\nWords: {' '.join(w.text for w in words)}")
    print(f"Total timeline: 0.0s - 4.2s")
    print(f"\nDetected {len(gaps)} silence gap(s):")
    for i, (start, end) in enumerate(gaps):
        print(f"  Gap {i + 1}: {start:.2f}s - {end:.2f}s (duration: {end - start:.2f}s)")

    print("\n" + "-" * 70)


def test_beat_splitting():
    """Test splitting a beat into timing segments."""
    print("\n" + "=" * 70)
    print("TEST 2: Beat Splitting into Timing Segments")
    print("=" * 70)

    # Simulate: "The quick brown fox" [PAUSE 1.5s] "jumps over the lazy dog"
    words = [
        Word(text="The", start=0.0, end=0.2),
        Word(text="quick", start=0.3, end=0.7),
        Word(text="brown", start=0.8, end=1.2),
        Word(text="fox", start=1.3, end=1.6),
        # 1.5-second pause here
        Word(text="jumps", start=3.1, end=3.5),
        Word(text="over", start=3.6, end=3.9),
        Word(text="the", start=4.0, end=4.2),
        Word(text="lazy", start=4.3, end=4.7),
        Word(text="dog", start=4.8, end=5.2),
    ]

    beat = Beat(
        beat_id="test_beat",
        start=words[0].start,
        end=words[-1].end,
        text=" ".join(w.text for w in words),
        words=words,
    )

    print(f"\nOriginal Beat:")
    print(f"  ID: {beat.beat_id}")
    print(f"  Time: {beat.start:.2f}s - {beat.end:.2f}s")
    print(f"  Duration: {beat.duration:.2f}s")
    print(f"  Text: {beat.text}")

    segments = split_beat_by_silence(beat, silence_threshold=0.5)

    print(f"\nSplit into {len(segments)} timing segments:")
    for i, segment in enumerate(segments):
        print(f"\n  Segment {i + 1}:")
        print(f"    Time: {segment.start:.2f}s - {segment.end:.2f}s")
        print(f"    Duration: {segment.duration:.2f}s")
        print(f"    Text: {segment.text}")
        print(f"    Words: {len(segment.words)}")

    print("\n" + "-" * 70)


def test_no_pauses():
    """Test that continuous speech without pauses creates one segment."""
    print("\n" + "=" * 70)
    print("TEST 3: Continuous Speech (No Pauses)")
    print("=" * 70)

    # Simulate continuous speech with small gaps
    words = [
        Word(text="Hello", start=0.0, end=0.4),
        Word(text="this", start=0.5, end=0.7),
        Word(text="is", start=0.8, end=0.9),
        Word(text="continuous", start=1.0, end=1.6),
        Word(text="speech", start=1.7, end=2.1),
    ]

    beat = Beat(
        beat_id="continuous_beat",
        start=words[0].start,
        end=words[-1].end,
        text=" ".join(w.text for w in words),
        words=words,
    )

    print(f"\nOriginal Beat:")
    print(f"  Text: {beat.text}")
    print(f"  Duration: {beat.duration:.2f}s")

    segments = split_beat_by_silence(beat, silence_threshold=0.5)

    print(f"\nResult: {len(segments)} segment(s)")
    print("  (Expected: 1 segment, since all gaps are < 0.5s)")

    if len(segments) == 1:
        print("  ✓ PASS: Continuous speech correctly kept as single segment")
    else:
        print(f"  ✗ FAIL: Expected 1 segment, got {len(segments)}")

    print("\n" + "-" * 70)


def test_comparison():
    """Compare beat-level vs word-level timing."""
    print("\n" + "=" * 70)
    print("TEST 4: Beat-Level vs Word-Level Timing Comparison")
    print("=" * 70)

    # Simulate: "Hello" [PAUSE 3s] "world"
    words = [
        Word(text="Hello", start=0.0, end=0.8),
        # 3-second pause
        Word(text="world", start=3.8, end=4.5),
    ]

    beat = Beat(
        beat_id="comparison_beat",
        start=words[0].start,
        end=words[-1].end,
        text=" ".join(w.text for w in words),
        words=words,
    )

    print("\nScenario: 'Hello' [3s pause] 'world'")
    print("\n--- BEAT-LEVEL TIMING (OLD) ---")
    print(f"  Single clip: {beat.start:.2f}s - {beat.end:.2f}s")
    print(f"  Duration: {beat.duration:.2f}s")
    print("  Problem: Clip is stretched to 4.5s even though only 1.3s of speech")
    print("           The 3s pause causes sync drift")

    segments = split_beat_by_silence(beat, silence_threshold=0.5)

    print("\n--- WORD-LEVEL TIMING (NEW) ---")
    for i, segment in enumerate(segments):
        print(f"  Clip {i + 1}: {segment.start:.2f}s - {segment.end:.2f}s (duration: {segment.duration:.2f}s)")
        print(f"          Text: '{segment.text}'")

    total_speech = sum(s.duration for s in segments)
    print(f"\n  Total speech duration: {total_speech:.2f}s")
    print("  Solution: Clips only cover actual speech")
    print("            Pause is handled by gap-filling, no forced stretching")

    print("\n" + "-" * 70)


def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("WORD-LEVEL TIMING SYNCHRONIZATION TESTS")
    print("=" * 70)

    test_basic_silence_detection()
    test_beat_splitting()
    test_no_pauses()
    test_comparison()

    print("\n" + "=" * 70)
    print("ALL TESTS COMPLETE")
    print("=" * 70)
    print("\nKey Takeaways:")
    print("  1. Silence gaps >= 0.5s trigger segment splits")
    print("  2. Each segment has precise start/end based on words")
    print("  3. Continuous speech stays as single segment")
    print("  4. Word-level timing eliminates sync drift from pauses")
    print()


if __name__ == "__main__":
    main()
