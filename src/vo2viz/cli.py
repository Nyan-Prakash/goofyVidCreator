"""Command-line interface for vo2viz."""

import logging
import os
import sys
from pathlib import Path
from typing import Annotated, Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from vo2viz import __version__
from vo2viz.clients.youtube_client import YouTubeClient, YouTubeQuotaExceededError
from vo2viz.core.beats import segment_into_beats
from vo2viz.core.intent import analyze_beats
from vo2viz.core.queries import generate_all_queries
from vo2viz.core.scoring import penalize_adjacent_channel_repetition, score_and_rank_candidates
from vo2viz.core.timestamps import add_timestamp_hints_to_candidates
from vo2viz.core.transcribe import transcribe_audio
from vo2viz.exporters.csv_export import export_candidates_csv, export_storyboard_csv
from vo2viz.exporters.json_export import export_storyboard_json
from vo2viz.exporters.markdown_export import export_storyboard_markdown
from vo2viz.models.candidate import BeatCandidates, VideoCandidate
from vo2viz.models.config import (
    BeatConfig,
    CutawayLevel,
    PipelineConfig,
    PipelineMode,
    ScoringConfig,
    YouTubeConfig,
)
from vo2viz.niche_packs.base import get_niche_pack
from vo2viz.utils.logging import setup_logging
from vo2viz.commands.render import render_command
from vo2viz.commands.smart import smart_command

# Load environment variables
load_dotenv()

app = typer.Typer(
    name="vo2viz",
    help="VoiceOver to Visuals - Transform audio narration into visual storyboards",
    add_completion=False,
)
console = Console()

# Type aliases for CLI arguments
AudioPath = Annotated[Path, typer.Argument(help="Path to audio file (mp3, wav, m4a)")]
OutputDir = Annotated[Path, typer.Option("--out", "-o", help="Output directory")]
Mode = Annotated[PipelineMode, typer.Option("--mode", "-m", help="Pipeline mode")]
Niche = Annotated[str, typer.Option("--niche", "-n", help="Niche pack (finance, tech, history, commentary, general)")]
CutawayLevelOpt = Annotated[CutawayLevel, typer.Option("--cutaway-level", help="Cutaway frequency")]
ApiKey = Annotated[str | None, typer.Option("--youtube-api-key", envvar="YOUTUBE_API_KEY", help="YouTube Data API key")]
OpenAIKey = Annotated[str | None, typer.Option("--openai-api-key", envvar="OPENAI_API_KEY", help="OpenAI API key for AI suggestions")]
UseAI = Annotated[bool, typer.Option("--use-ai", help="Use OpenAI to generate smart video suggestions")]
MaxCandidates = Annotated[int, typer.Option("--max-candidates", help="Max candidates per beat")]
WhisperModel = Annotated[str, typer.Option("--whisper-model", help="Whisper model size")]
Language = Annotated[str | None, typer.Option("--language", "-l", help="Audio language (auto-detect if not specified)")]
DryRun = Annotated[bool, typer.Option("--dry-run", help="Run transcription and analysis only, skip YouTube")]
Verbose = Annotated[bool, typer.Option("--verbose", "-v", help="Enable verbose logging")]


@app.command("plan")
def plan_command(
    audio: AudioPath,
    out: OutputDir = Path("./out"),
    mode: Mode = PipelineMode.LONGFORM,
    niche: Niche = "general",
    cutaway_level: CutawayLevelOpt = CutawayLevel.MEDIUM,
    youtube_api_key: ApiKey = None,
    openai_api_key: OpenAIKey = None,
    use_ai: UseAI = False,
    max_candidates: MaxCandidates = 10,
    whisper_model: WhisperModel = "medium",
    language: Language = None,
    dry_run: DryRun = False,
    verbose: Verbose = False,
) -> None:
    """Generate a visual storyboard from audio narration."""
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    setup_logging(log_level)
    logger = logging.getLogger("vo2viz.cli")

    # Validate inputs
    if not audio.exists():
        console.print(f"[red]Error: Audio file not found: {audio}[/red]")
        raise typer.Exit(1)

    if not dry_run and not youtube_api_key:
        console.print("[red]Error: YouTube API key required. Set YOUTUBE_API_KEY or use --youtube-api-key[/red]")
        console.print("Get your key at: https://console.cloud.google.com/apis/credentials")
        raise typer.Exit(2)

    # Create output directory
    out.mkdir(parents=True, exist_ok=True)
    cache_dir = out / "cache"

    # Build configuration
    youtube_config = None
    if youtube_api_key:
        youtube_config = YouTubeConfig(
            api_key=youtube_api_key,
            max_results_per_query=max_candidates,
            use_fallback=True,
        )

    config = PipelineConfig(
        audio_path=audio,
        output_dir=out,
        mode=mode,
        niche=niche,
        cutaway_level=cutaway_level,
        beat_config=BeatConfig.for_mode(mode),
        youtube_config=youtube_config,
        whisper_model=whisper_model,
        language=language,
        max_candidates=max_candidates,
        cache_dir=cache_dir,
        dry_run=dry_run,
    )

    # Run pipeline
    console.print(f"\n[bold]vo2viz[/bold] v{__version__}")
    console.print(f"Audio: [cyan]{audio.name}[/cyan]")
    console.print(f"Mode: [cyan]{mode.value}[/cyan] | Niche: [cyan]{niche}[/cyan] | Cutaway: [cyan]{cutaway_level.value}[/cyan]")
    if use_ai:
        console.print(f"AI: [cyan]Enabled[/cyan] (Using OpenAI for smart suggestions)")
    console.print()

    try:
        _run_pipeline(config, console, use_ai=use_ai, openai_api_key=openai_api_key)
    except YouTubeQuotaExceededError:
        console.print("[red]YouTube API quota exceeded. Try again tomorrow or use --dry-run.[/red]")
        raise typer.Exit(2)
    except Exception as e:
        logger.exception("Pipeline failed")
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


def _run_pipeline(
    config: PipelineConfig, 
    console: Console,
    use_ai: bool = False,
    openai_api_key: Optional[str] = None,
) -> None:
    """Run the full vo2viz pipeline."""
    logger = logging.getLogger("vo2viz.pipeline")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        # Step 1: Transcription
        task = progress.add_task("Transcribing audio...", total=None)
        transcript = transcribe_audio(
            config.audio_path,
            model_size=config.whisper_model,
            language=config.language,
            cache_dir=config.cache_dir,
        )
        progress.update(task, description="[green]Transcribed audio")
        console.print(f"  [dim]{len(transcript.segments)} segments, {transcript.word_count} words[/dim]")

        # Step 2: Beat segmentation
        task = progress.add_task("Segmenting into beats...", total=None)
        beats = segment_into_beats(transcript, config.beat_config)
        progress.update(task, description="[green]Segmented into beats")
        console.print(f"  [dim]{len(beats)} beats (avg {transcript.duration / len(beats):.1f}s)[/dim]")

        # Step 3: NLP analysis
        task = progress.add_task("Analyzing beats...", total=None)
        beats = analyze_beats(beats)
        punchlines = sum(1 for b in beats if b.punchline_score >= 0.5)
        progress.update(task, description="[green]Analyzed beats")
        console.print(f"  [dim]{punchlines} potential punchlines detected[/dim]")

        # Step 4: Query generation
        task = progress.add_task("Generating search queries...", total=None)
        
        # Use AI if enabled
        if use_ai and openai_api_key:
            console.print("  [cyan]Using AI to generate contextual video suggestions...[/cyan]")
            from vo2viz.ai.suggestions import generate_search_queries_with_ai
            
            # Convert beats to dictionaries for AI processing
            beats_dict = [
                {
                    "beat_id": b.beat_id,
                    "text": b.text,
                    "tone": b.tone,
                    "punchline_score": b.punchline_score,
                    "keywords": b.keywords,
                }
                for b in beats
            ]
            
            enhanced_beats_dict = generate_search_queries_with_ai(
                beats_dict,
                openai_api_key,
            )
            
            # Update beats with AI suggestions
            for beat, enhanced in zip(beats, enhanced_beats_dict):
                beat.topic_queries = enhanced.get("topic_queries", beat.topic_queries)
                beat.cutaway_queries = enhanced.get("cutaway_queries", beat.cutaway_queries)
            
            progress.update(task, description="[green]Generated AI-powered queries")
        else:
            niche_pack = get_niche_pack(config.niche)
            beats = generate_all_queries(
                beats,
                cutaway_level=config.cutaway_level,
                niche_pack=niche_pack,
                min_cutaway_spacing=config.beat_config.min_cutaway_spacing,
            )
            progress.update(task, description="[green]Generated queries")
        
        cutaway_beats = sum(1 for b in beats if b.cutaway_queries)
        console.print(f"  [dim]{cutaway_beats} beats with cutaway queries[/dim]")

        # Step 5: YouTube search (if not dry run)
        candidates_by_beat: dict[str, BeatCandidates] = {}

        if not config.dry_run and config.youtube_config:
            task = progress.add_task("Searching YouTube...", total=len(beats))

            youtube_client = YouTubeClient(config.youtube_config, config.cache_dir)
            scoring_config = config.scoring_config

            prev_top_candidate: Optional[VideoCandidate] = None

            for i, beat in enumerate(beats):
                progress.update(task, advance=1, description=f"Searching YouTube ({i + 1}/{len(beats)})...")

                # Search topic queries
                topic_candidates: list[VideoCandidate] = []
                for query in beat.topic_queries:
                    results = youtube_client.search(query, config.max_candidates)
                    topic_candidates.extend(results)

                # Search cutaway queries
                cutaway_candidates: list[VideoCandidate] = []
                for cq in beat.cutaway_queries:
                    results = youtube_client.search(cq.query, config.max_candidates)
                    for result in results:
                        result.cutaway_style = cq.style
                    cutaway_candidates.extend(results)

                # Add timestamp hints
                all_candidates = topic_candidates + cutaway_candidates
                add_timestamp_hints_to_candidates(all_candidates, beat.keywords)

                # Score and rank
                ranked_topic = score_and_rank_candidates(topic_candidates, beat, scoring_config)
                ranked_cutaway = score_and_rank_candidates(cutaway_candidates, beat, scoring_config)

                # Apply adjacent channel penalty
                ranked_topic = penalize_adjacent_channel_repetition(
                    ranked_topic, prev_top_candidate, scoring_config.adjacent_channel_penalty
                )

                # Store results
                candidates_by_beat[beat.beat_id] = BeatCandidates(
                    beat_id=beat.beat_id,
                    topic_candidates=ranked_topic[:config.max_candidates],
                    cutaway_candidates=ranked_cutaway[:config.max_candidates],
                )

                # Update previous top candidate
                if ranked_topic:
                    prev_top_candidate = ranked_topic[0]

            progress.update(task, description="[green]Searched YouTube")
            total_candidates = sum(len(bc.all_candidates) for bc in candidates_by_beat.values())
            console.print(f"  [dim]{total_candidates} total candidates found[/dim]")

        else:
            console.print("  [yellow]Skipping YouTube search (dry run)[/yellow]")

        # Step 6: Export
        task = progress.add_task("Exporting storyboard...", total=None)

        # JSON export
        json_path = config.output_dir / "storyboard.json"
        export_storyboard_json(beats, candidates_by_beat, config, transcript, json_path)

        # Markdown export
        md_path = config.output_dir / "storyboard.md"
        export_storyboard_markdown(beats, candidates_by_beat, config, transcript, md_path)

        # CSV export
        csv_path = config.output_dir / "storyboard.csv"
        export_storyboard_csv(beats, candidates_by_beat, config, csv_path)

        # Detailed candidates CSV
        if candidates_by_beat:
            candidates_csv_path = config.output_dir / "candidates.csv"
            export_candidates_csv(beats, candidates_by_beat, candidates_csv_path)

        progress.update(task, description="[green]Exported storyboard")

    # Summary
    console.print()
    console.print("[bold green]Done![/bold green]")
    console.print()
    console.print("Output files:")
    console.print(f"  [cyan]{config.output_dir / 'storyboard.json'}[/cyan] - Full structured data")
    console.print(f"  [cyan]{config.output_dir / 'storyboard.md'}[/cyan] - Human-readable summary")
    console.print(f"  [cyan]{config.output_dir / 'storyboard.csv'}[/cyan] - Spreadsheet format")
    if candidates_by_beat:
        console.print(f"  [cyan]{config.output_dir / 'candidates.csv'}[/cyan] - Detailed candidates")
    console.print()


@app.command("version")
def version_command() -> None:
    """Show version information."""
    console.print(f"vo2viz v{__version__}")


@app.command("clear-cache")
def clear_cache_command(
    all: Annotated[bool, typer.Option("--all", help="Clear all caches (videos, searches, transcripts, meme db)")] = False,
    videos: Annotated[bool, typer.Option("--videos", help="Clear downloaded video cache")] = False,
    searches: Annotated[bool, typer.Option("--searches", help="Clear YouTube search cache")] = False,
    transcripts: Annotated[bool, typer.Option("--transcripts", help="Clear transcript cache")] = False,
    meme_db: Annotated[bool, typer.Option("--meme-db", help="Clear meme database")] = False,
) -> None:
    """Clear cached data (videos, searches, transcripts, meme database).
    
    Examples:
        vo2viz clear-cache --all              # Clear everything
        vo2viz clear-cache --videos           # Clear only downloaded videos
        vo2viz clear-cache --searches --videos # Clear searches and videos
    """
    import shutil
    
    # If no specific flags, show help
    if not any([all, videos, searches, transcripts, meme_db]):
        console.print("❌ Please specify what to clear. Use --all to clear everything.")
        console.print("   Examples:")
        console.print("     vo2viz clear-cache --all")
        console.print("     vo2viz clear-cache --videos --searches")
        return
    
    stats = {"deleted": 0, "mb_freed": 0.0}
    
    def clear_pattern(pattern: str, description: str) -> None:
        """Clear files matching a glob pattern."""
        base_dir = Path.cwd()
        for path in base_dir.glob(pattern):
            try:
                if path.is_file():
                    size_mb = path.stat().st_size / (1024 * 1024)
                    stats["mb_freed"] += size_mb
                    path.unlink()
                    stats["deleted"] += 1
                elif path.is_dir():
                    file_count = len(list(path.glob("*")))
                    for file in path.glob("*"):
                        if file.is_file():
                            stats["mb_freed"] += file.stat().st_size / (1024 * 1024)
                    shutil.rmtree(path)
                    stats["deleted"] += file_count
            except Exception as e:
                console.print(f"  ⚠️  Error clearing {path}: {e}")
    
    console.print("🗑️  Clearing caches...")
    console.print()
    
    # Clear YouTube searches
    if all or searches:
        console.print("  Clearing YouTube search cache...")
        clear_pattern("output*/cache/yt_search_*.json", "YouTube searches")
        clear_pattern("data/cache/yt_search_*.json", "YouTube searches")
        console.print("    ✓ YouTube search cache cleared")
    
    # Clear downloaded videos
    if all or videos:
        console.print("  Clearing downloaded videos...")
        clear_pattern("output*/cache/videos/", "Videos")
        clear_pattern("data/cache/*.mp4", "Videos")
        console.print("    ✓ Video cache cleared")
    
    # Clear transcripts
    if all or transcripts:
        console.print("  Clearing transcripts...")
        clear_pattern("output*/cache/transcript_*.json", "Transcripts")
        clear_pattern("data/cache/transcript_*.json", "Transcripts")
        console.print("    ✓ Transcript cache cleared")
    
    # Clear meme database
    if all or meme_db:
        console.print("  Clearing meme database...")
        meme_db_path = Path.home() / ".cache" / "vo2viz" / "extended_meme_database.json"
        if meme_db_path.exists():
            try:
                size_mb = meme_db_path.stat().st_size / (1024 * 1024)
                stats["mb_freed"] += size_mb
                meme_db_path.unlink()
                stats["deleted"] += 1
            except Exception as e:
                console.print(f"  ⚠️  Error clearing meme database: {e}")
        console.print("    ✓ Meme database cleared")
    
    console.print()
    console.print(f"✅ Cleared {stats['deleted']} items ({stats['mb_freed']:.2f} MB freed)")
    console.print("   Next run will fetch fresh data from YouTube!")


# Register the render command
app.command("render")(render_command)

# Register the smart command (AI-powered video creation)
app.command("smart")(smart_command)


if __name__ == "__main__":
    app()
