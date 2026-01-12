"""
Intelligent video pipeline that uses AI for smart segmentation and clip selection.
This is the main orchestrator that ties everything together.
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from vo2viz.ai.smart_segmenter import SmartSegmenter, SmartClipMatcher, SmartBeat
from vo2viz.clients.youtube_client import YouTubeClient
from vo2viz.core.transcribe import transcribe_audio
from vo2viz.video_editor.downloader import VideoDownloader
from vo2viz.video_editor.editor import create_video_from_smart_clips
from vo2viz.models.config import YouTubeConfig


console = Console()


@dataclass
class ClipSelection:
    """A finalized clip selection ready for download and editing."""
    
    beat: SmartBeat
    video_id: str
    video_title: str
    video_url: str
    clip_start: float
    clip_end: float
    confidence: float
    fallback_options: list[dict]


class IntelligentVideoPipeline:
    """
    Complete pipeline for creating commentary videos with intelligent clip selection.
    
    This pipeline:
    1. Transcribes audio with Whisper
    2. Uses AI to intelligently segment the transcript into beats
    3. For each beat, generates specific clip suggestions (memes, reactions, etc.)
    4. Searches YouTube for each clip
    5. Uses AI to analyze search results and pick the BEST video and timestamp
    6. Downloads and cuts the clips
    7. Assembles the final video
    """
    
    def __init__(
        self,
        openai_api_key: Optional[str] = None,
        youtube_api_key: Optional[str] = None,
        cache_dir: Optional[Path] = None,
    ):
        self.openai_api_key = openai_api_key or os.environ.get("OPENAI_API_KEY")
        self.youtube_api_key = youtube_api_key or os.environ.get("YOUTUBE_API_KEY")
        
        if not self.openai_api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY env var or pass api_key.")
        
        self.cache_dir = cache_dir or Path("./output/cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize components
        self.segmenter = SmartSegmenter(api_key=self.openai_api_key)
        self.clip_matcher = SmartClipMatcher(api_key=self.openai_api_key)
        
        # Create YouTube config and client
        yt_config = YouTubeConfig(api_key=self.youtube_api_key or "")
        self.youtube_client = YouTubeClient(config=yt_config, cache_dir=self.cache_dir)
        self.downloader = VideoDownloader(cache_dir=self.cache_dir / "videos")
    
    def process_audio(
        self,
        audio_path: Union[str, Path],
        output_dir: Union[str, Path],
        topic: str = "internet commentary",
        style: str = "degenerocity-style with memes and reaction clips",
        whisper_model: str = "medium",
    ) -> Path:
        """
        Process an audio file and create a final video.
        
        Args:
            audio_path: Path to the voiceover audio file
            output_dir: Directory to save outputs
            topic: What the video is about (helps AI pick relevant clips)
            style: Visual style description
            whisper_model: Whisper model to use for transcription
            
        Returns:
            Path to the final video
        """
        audio_path = Path(audio_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            
            # Step 1: Transcribe
            task = progress.add_task("[cyan]Transcribing audio...", total=None)
            transcript = transcribe_audio(
                audio_path,
                model_size=whisper_model,
                cache_dir=self.cache_dir,
            )
            progress.update(task, description="[green]✓ Transcribed audio")
            
            # Save transcript - convert Transcript to dict for JSON
            transcript_path = output_dir / "transcript.json"
            transcript_dict = {
                "text": transcript.text,
                "segments": [
                    {
                        "start": seg.start,
                        "end": seg.end,
                        "text": seg.text,
                        "words": [
                            {"word": w.text, "start": w.start, "end": w.end, "confidence": w.confidence}
                            for w in (seg.words or [])
                        ],
                    }
                    for i, seg in enumerate(transcript.segments)
                ],
            }
            with open(transcript_path, "w") as f:
                json.dump(transcript_dict, f, indent=2)
            
            # Step 2: Smart segmentation
            task = progress.add_task("[cyan]AI analyzing transcript for beats...", total=None)
            beats = self.segmenter.segment_transcript(
                transcript_dict,
                topic=topic,
                style=style,
            )
            progress.update(task, description=f"[green]✓ Created {len(beats)} smart beats")
            
            # Save beats
            beats_path = output_dir / "smart_beats.json"
            self._save_beats(beats, beats_path)
            
            # Step 3: Find clips for each beat
            task = progress.add_task("[cyan]Finding perfect clips...", total=len(beats))
            clip_selections = []
            
            for i, beat in enumerate(beats):
                progress.update(task, description=f"[cyan]Finding clip for beat {i+1}/{len(beats)}: {beat.text[:50]}...")
                
                selection = self._find_clip_for_beat(beat)
                clip_selections.append(selection)
                
                progress.advance(task)
            
            progress.update(task, description=f"[green]✓ Found {len(clip_selections)} clips")
            
            # Save clip selections
            selections_path = output_dir / "clip_selections.json"
            self._save_selections(clip_selections, selections_path)
            
            # Step 4: Download videos
            task = progress.add_task("[cyan]Downloading videos...", total=len(clip_selections))
            downloaded_clips = []
            
            for i, selection in enumerate(clip_selections):
                progress.update(task, description=f"[cyan]Downloading {selection.video_title[:40]}...")
                
                try:
                    # Pass video_id, not the full URL (downloader constructs URL)
                    video_path = self.downloader.download(selection.video_id)
                    downloaded_clips.append({
                        "video_path": video_path,
                        "start_time": selection.clip_start,
                        "end_time": selection.clip_end,
                        "beat": selection.beat,
                    })
                except Exception as e:
                    console.print(f"[yellow]Warning: Failed to download {selection.video_id}: {e}")
                    # Try fallback
                    if selection.fallback_options:
                        for fallback in selection.fallback_options:
                            try:
                                video_path = self.downloader.download(fallback["video_id"])
                                downloaded_clips.append({
                                    "video_path": video_path,
                                    "start_time": fallback.get("start", 0),
                                    "end_time": fallback.get("end", selection.beat.end_time - selection.beat.start_time),
                                    "beat": selection.beat,
                                })
                                break
                            except:
                                continue
                
                progress.advance(task)
            
            progress.update(task, description=f"[green]✓ Downloaded {len(downloaded_clips)} clips")
            
            # Step 5: Create final video
            task = progress.add_task("[cyan]Assembling final video...", total=None)
            
            final_video_path = output_dir / "final_video.mp4"
            create_video_from_smart_clips(
                audio_path=str(audio_path),
                clips=downloaded_clips,
                output_path=str(final_video_path),
            )
            
            progress.update(task, description="[green]✓ Created final video")
        
        # Print summary
        self._print_summary(beats, clip_selections, final_video_path)
        
        return final_video_path
    
    def _find_clip_for_beat(self, beat: SmartBeat) -> ClipSelection:
        """Find the best clip for a beat using AI analysis."""
        
        primary_clip = beat.primary_clip
        search_query = primary_clip.get("search_query", "")
        
        # Search YouTube - returns list of VideoCandidate objects
        search_results = self.youtube_client.search(
            query=search_query,
            max_results=10,
        )
        
        if not search_results:
            # Fallback: use alternatives from beat
            if beat.alternative_clips:
                for alt_clip in beat.alternative_clips:
                    search_results = self.youtube_client.search(
                        query=alt_clip.get("search_query", ""),
                        max_results=5,
                    )
                    if search_results:
                        break
        
        # Use AI to find best match
        if search_results:
            # Filter out videos longer than 1 hour (3600 seconds)
            # Prefer videos under 10 minutes for best clip extraction
            MAX_DURATION = 3600  # 1 hour max
            PREFERRED_DURATION = 600  # 10 minutes preferred
            
            # First try: videos under 10 minutes (ideal for meme clips)
            filtered_results = [r for r in search_results if r.duration_seconds < PREFERRED_DURATION]
            
            # Second try: videos under 1 hour
            if not filtered_results:
                filtered_results = [r for r in search_results if r.duration_seconds < MAX_DURATION]
            
            # Last resort: take the shortest videos available
            if not filtered_results:
                filtered_results = sorted(search_results, key=lambda r: r.duration_seconds)[:5]
            
            # Convert VideoCandidate objects to dicts for AI analysis
            results_for_ai = [
                {
                    "video_id": r.video_id,
                    "title": r.title,
                    "channel": r.channel_name,
                    "duration": r.duration_seconds,
                    "view_count": r.view_count,
                    "description": r.description[:500] if r.description else "",
                }
                for r in filtered_results
            ]
            
            # Pass beat duration so AI can select clips with enough content
            required_duration = beat.end_time - beat.start_time
            match_result = self.clip_matcher.find_best_clip(
                beat, results_for_ai, required_duration=required_duration
            )
            best_match = match_result.get("best_match", {})
            confidence = best_match.get("confidence", 0.5)
            
            # LOW CONFIDENCE FALLBACK: If confidence is too low, try alternative clips
            MIN_CONFIDENCE_THRESHOLD = 0.35
            if confidence < MIN_CONFIDENCE_THRESHOLD and beat.alternative_clips:
                console.print(
                    f"[yellow]Low confidence ({confidence:.2f}) for '{beat.text[:40]}...', "
                    f"trying alternative queries...[/yellow]"
                )
                
                for alt_clip in beat.alternative_clips:
                    alt_query = alt_clip.get("search_query", "")
                    alt_results = self.youtube_client.search(query=alt_query, max_results=5)
                    
                    if alt_results:
                        alt_filtered = [r for r in alt_results if r.duration_seconds < PREFERRED_DURATION]
                        if not alt_filtered:
                            alt_filtered = alt_results[:3]
                        
                        alt_results_for_ai = [
                            {
                                "video_id": r.video_id,
                                "title": r.title,
                                "channel": r.channel_name,
                                "duration": r.duration_seconds,
                                "view_count": r.view_count,
                                "description": r.description[:500] if r.description else "",
                            }
                            for r in alt_filtered
                        ]
                        
                        alt_match_result = self.clip_matcher.find_best_clip(
                            beat, alt_results_for_ai, required_duration=required_duration
                        )
                        alt_best_match = alt_match_result.get("best_match", {})
                        alt_confidence = alt_best_match.get("confidence", 0.0)
                        
                        if alt_confidence > confidence:
                            console.print(
                                f"[green]Found better match with alternative query "
                                f"(confidence: {alt_confidence:.2f})[/green]"
                            )
                            best_match = alt_best_match
                            confidence = alt_confidence
                            filtered_results = alt_filtered
                            break
            
            # Determine clip timestamps
            video_id = best_match.get("video_id", filtered_results[0].video_id)
            
            # Use AI-suggested timestamps
            clip_start = best_match.get("suggested_start_time", 0)
            clip_end = best_match.get("suggested_end_time")
            
            if not clip_end:
                # Default to beat duration
                clip_end = clip_start + (beat.end_time - beat.start_time)
            
            # Get video info from original VideoCandidate
            video_info = next(
                (r for r in filtered_results if r.video_id == video_id),
                filtered_results[0]
            )
            
            # Log warnings if any
            if best_match.get("literal_match_warnings"):
                for warning in best_match["literal_match_warnings"]:
                    console.print(f"[yellow]{warning}[/yellow]")
            
            return ClipSelection(
                beat=beat,
                video_id=video_id,
                video_title=video_info.title,
                video_url=f"https://www.youtube.com/watch?v={video_id}",
                clip_start=clip_start,
                clip_end=clip_end,
                confidence=confidence,
                fallback_options=[
                    {
                        "video_id": r.video_id,
                        "url": f"https://www.youtube.com/watch?v={r.video_id}",
                        "title": r.title,
                    }
                    for r in filtered_results[1:4]
                ],
            )
        
        # Fallback: return empty selection (will need manual handling)
        return ClipSelection(
            beat=beat,
            video_id="",
            video_title="NO CLIP FOUND",
            video_url="",
            clip_start=0,
            clip_end=beat.end_time - beat.start_time,
            confidence=0,
            fallback_options=[],
        )
    
    def _save_beats(self, beats: list[SmartBeat], path: Path):
        """Save beats to JSON."""
        data = []
        for beat in beats:
            data.append({
                "start_time": beat.start_time,
                "end_time": beat.end_time,
                "text": beat.text,
                "beat_type": beat.beat_type,
                "energy_level": beat.energy_level,
                "suggested_visual_type": beat.suggested_visual_type,
                "primary_clip": beat.primary_clip,
                "alternative_clips": beat.alternative_clips,
                "needs_quick_cut": beat.needs_quick_cut,
                "hold_duration": beat.hold_duration,
                "comedic_context": beat.comedic_context,
                "transition_note": beat.transition_note,
            })
        
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
    
    def _save_selections(self, selections: list[ClipSelection], path: Path):
        """Save clip selections to JSON."""
        data = []
        for sel in selections:
            data.append({
                "beat_text": sel.beat.text,
                "beat_start": sel.beat.start_time,
                "beat_end": sel.beat.end_time,
                "video_id": sel.video_id,
                "video_title": sel.video_title,
                "video_url": sel.video_url,
                "clip_start": sel.clip_start,
                "clip_end": sel.clip_end,
                "confidence": sel.confidence,
                "primary_clip_query": sel.beat.primary_clip.get("search_query", ""),
                "clip_description": sel.beat.primary_clip.get("clip_description", ""),
                "why_it_fits": sel.beat.primary_clip.get("why_it_fits", ""),
                "words": sel.beat.words if sel.beat.words else [],
            })

        with open(path, "w") as f:
            json.dump(data, f, indent=2)
    
    def _print_summary(
        self,
        beats: list[SmartBeat],
        selections: list[ClipSelection],
        final_video_path: Path,
    ):
        """Print a summary of the pipeline results."""
        console.print("\n[bold green]═══ Pipeline Complete ═══[/bold green]\n")
        
        # Beat summary table
        table = Table(title="Beat & Clip Summary")
        table.add_column("Time", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Text", style="white", max_width=40)
        table.add_column("Clip", style="green", max_width=30)
        table.add_column("Conf", style="yellow")
        
        for beat, sel in zip(beats, selections):
            table.add_row(
                f"{beat.start_time:.1f}-{beat.end_time:.1f}s",
                beat.beat_type,
                beat.text[:40] + "..." if len(beat.text) > 40 else beat.text,
                sel.video_title[:30] + "..." if len(sel.video_title) > 30 else sel.video_title,
                f"{sel.confidence:.0%}",
            )
        
        console.print(table)
        
        console.print(f"\n[bold]Output:[/bold] {final_video_path}")
        console.print(f"[bold]Beats:[/bold] {len(beats)}")
        
        # Stats
        high_conf = sum(1 for s in selections if s.confidence > 0.7)
        console.print(f"[bold]High confidence clips:[/bold] {high_conf}/{len(selections)}")


def main():
    """CLI entry point for the intelligent video pipeline."""
    import sys
    
    if len(sys.argv) < 2:
        console.print("[red]Usage:[/red] python -m vo2viz.ai.pipeline <audio_file> [--output OUTPUT_DIR]")
        console.print("\nExample:")
        console.print("  python -m vo2viz.ai.pipeline audio.mp3 --output output_fresh")
        sys.exit(1)
    
    audio_path = Path(sys.argv[1])
    
    if not audio_path.exists():
        console.print(f"[red]Error:[/red] Audio file not found: {audio_path}")
        sys.exit(1)
    
    # Parse output directory
    output_dir = Path("output")
    if "--output" in sys.argv:
        idx = sys.argv.index("--output")
        if idx + 1 < len(sys.argv):
            output_dir = Path(sys.argv[idx + 1])
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    console.print(f"[bold cyan]🎬 Intelligent Video Pipeline[/bold cyan]")
    console.print(f"Audio: {audio_path}")
    console.print(f"Output: {output_dir}")
    console.print()
    
    # Check for API keys
    openai_key = os.environ.get("OPENAI_API_KEY")
    youtube_key = os.environ.get("YOUTUBE_API_KEY", "dummy")  # yt-dlp doesn't need real key
    
    if not openai_key:
        console.print("[red]Error:[/red] OPENAI_API_KEY environment variable not set")
        console.print("Set it with: export OPENAI_API_KEY=your_key_here")
        sys.exit(1)
    
    # Create pipeline
    youtube_config = YouTubeConfig(
        api_key=youtube_key,
        max_results_per_query=10,
    )
    
    pipeline = IntelligentVideoPipeline(
        openai_api_key=openai_key,
        youtube_config=youtube_config,
        output_dir=output_dir,
    )
    
    try:
        # Run the pipeline
        final_video = pipeline.run(audio_path)
        
        console.print()
        console.print("[bold green]✅ Pipeline complete![/bold green]")
        console.print(f"Final video: {final_video}")
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Pipeline interrupted by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"\n[red]Error:[/red] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
