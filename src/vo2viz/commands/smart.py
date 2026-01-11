"""
CLI command for intelligent video creation.
Uses AI for smart segmentation and meme-aware clip selection.
"""

import os
from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console

console = Console()


def smart_command(
    audio_file: Annotated[Path, typer.Argument(help="Path to voiceover audio file")],
    out: Annotated[Path, typer.Option("--out", "-o", help="Output directory")] = Path("./output"),
    topic: Annotated[str, typer.Option("--topic", "-t", help="Topic of the video")] = "internet commentary",
    style: Annotated[str, typer.Option("--style", "-s", help="Visual style description")] = "degenerocity-style with memes, reactions, and internet culture clips",
    whisper_model: Annotated[str, typer.Option("--whisper-model", help="Whisper model size")] = "medium",
    openai_api_key: Annotated[Optional[str], typer.Option("--openai-api-key", envvar="OPENAI_API_KEY", help="OpenAI API key")] = None,
    youtube_api_key: Annotated[Optional[str], typer.Option("--youtube-api-key", envvar="YOUTUBE_API_KEY", help="YouTube API key")] = None,
):
    """
    Create a video using intelligent AI-powered clip selection.
    
    This uses GPT-4 to:
    - Intelligently segment your voiceover based on comedic timing
    - Suggest specific meme clips, reactions, and internet culture references
    - Pick the exact right moment from each video
    
    Example:
        vo2viz smart audio.mp3 --topic "crypto scams" --out ./output
    """
    
    # Check for API keys
    openai_key = openai_api_key or os.environ.get("OPENAI_API_KEY")
    if not openai_key:
        console.print("[red]Error: OpenAI API key required![/red]")
        console.print("Set OPENAI_API_KEY environment variable or use --openai-api-key")
        raise typer.Abort()
    
    youtube_key = youtube_api_key or os.environ.get("YOUTUBE_API_KEY")
    if not youtube_key:
        console.print("[yellow]Warning: No YouTube API key. Search may be limited.[/yellow]")
    
    console.print("\n[bold cyan]═══ Intelligent Video Creator ═══[/bold cyan]\n")
    console.print(f"[bold]Audio:[/bold] {audio_file}")
    console.print(f"[bold]Topic:[/bold] {topic}")
    console.print(f"[bold]Style:[/bold] {style}")
    console.print(f"[bold]Output:[/bold] {out}\n")
    
    from vo2viz.ai.pipeline import IntelligentVideoPipeline
    
    pipeline = IntelligentVideoPipeline(
        openai_api_key=openai_key,
        youtube_api_key=youtube_key,
        cache_dir=out / "cache",
    )
    
    try:
        final_video = pipeline.process_audio(
            audio_path=audio_file,
            output_dir=out,
            topic=topic,
            style=style,
            whisper_model=whisper_model,
        )
        
        console.print(f"\n[bold green]✓ Video created successfully![/bold green]")
        console.print(f"[bold]Output:[/bold] {final_video}")
        
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        raise typer.Abort()
