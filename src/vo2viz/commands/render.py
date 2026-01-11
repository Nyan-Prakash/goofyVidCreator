"""CLI command for rendering the final video."""

import json
import logging
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from vo2viz.video_editor.downloader import download_videos_for_storyboard
from vo2viz.video_editor.editor import create_final_video

logger = logging.getLogger(__name__)
console = Console()


def render_command(
    storyboard_json: Annotated[Path, typer.Argument(help="Path to storyboard.json file")],
    audio: Annotated[Path, typer.Argument(help="Path to audio file")],
    output: Annotated[Path, typer.Option("--output", "-o", help="Output video path")] = Path("final_video.mp4"),
    cache_dir: Annotated[Path, typer.Option("--cache-dir", help="Video cache directory")] = Path("./data/cache"),
    resolution: Annotated[str, typer.Option("--resolution", "-r", help="Resolution (WxH)")] = "1920x1080",
    fps: Annotated[int, typer.Option("--fps", help="Frames per second")] = 30,
    max_downloads: Annotated[int | None, typer.Option("--max-downloads", help="Max videos to download")] = None,
) -> None:
    """Render the final video from a storyboard."""
    from vo2viz.utils.logging import setup_logging

    setup_logging("INFO")

    # Validate inputs
    if not storyboard_json.exists():
        console.print(f"[red]Error: Storyboard file not found: {storyboard_json}[/red]")
        raise typer.Exit(1)

    if not audio.exists():
        console.print(f"[red]Error: Audio file not found: {audio}[/red]")
        raise typer.Exit(1)

    # Parse resolution
    try:
        width, height = map(int, resolution.split("x"))
        target_resolution = (width, height)
    except ValueError:
        console.print(f"[red]Error: Invalid resolution format. Use WxH (e.g., 1920x1080)[/red]")
        raise typer.Exit(1)

    # Load storyboard
    console.print(f"\n[bold]Loading storyboard from {storyboard_json.name}[/bold]")
    with open(storyboard_json) as f:
        storyboard_data = json.load(f)

    beats = storyboard_data.get("beats", [])
    console.print(f"Found {len(beats)} beats")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        # Step 1: Download videos
        task = progress.add_task("Downloading videos from YouTube...", total=None)
        downloaded_videos = download_videos_for_storyboard(
            storyboard_data,
            cache_dir,
            max_downloads=max_downloads,
        )
        progress.update(task, description=f"[green]Downloaded {len(downloaded_videos)} videos")

        if not downloaded_videos:
            console.print("[red]Error: No videos were downloaded[/red]")
            raise typer.Exit(1)

        # Step 2: Create final video
        task = progress.add_task("Creating final video composition...", total=None)
        try:
            final_path = create_final_video(
                audio,
                storyboard_data,
                downloaded_videos,
                output,
                target_resolution=target_resolution,
                fps=fps,
            )
            progress.update(task, description="[green]Created final video")
        except Exception as e:
            progress.update(task, description="[red]Failed to create video")
            console.print(f"[red]Error: {e}[/red]")
            logger.exception("Failed to create video")
            raise typer.Exit(1)

    # Summary
    console.print()
    console.print("[bold green]Done![/bold green]")
    console.print()
    console.print(f"Final video: [cyan]{final_path}[/cyan]")
    console.print(f"Resolution: [cyan]{resolution}[/cyan] @ {fps} fps")
    console.print(f"Duration: [cyan]{storyboard_data.get('audio', {}).get('duration', 0):.2f}s[/cyan]")
    console.print()
