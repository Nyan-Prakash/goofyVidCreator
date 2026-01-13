"""
FastAPI backend for the video clip review and trim tool.
Wraps the existing IntelligentVideoPipeline and provides REST endpoints.
"""

import json
import os
import sys
import uuid
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, asdict
from types import SimpleNamespace

# Load environment variables from .env file
from dotenv import load_dotenv
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from vo2viz.ai.pipeline import IntelligentVideoPipeline
from vo2viz.video_editor.editor import create_video_from_smart_clips
from vo2viz.video_editor.downloader import VideoDownloader

app = FastAPI(title="GoofyVidCreator", description="AI-powered video clip review and trim tool")

# CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
PROJECTS_DIR = Path(__file__).parent.parent / "projects"
PROJECTS_DIR.mkdir(exist_ok=True)

# In-memory project status tracking
project_statuses = {}


@dataclass
class ProjectStatus:
    status: str  # pending, transcribing, segmenting, selecting_clips, ready, rendering, complete, error
    progress: int  # 0-100
    current_step: str
    error_message: Optional[str] = None
    created_at: str = ""

    def to_dict(self):
        return asdict(self)


class ProcessRequest(BaseModel):
    topic: str = "internet commentary"
    style: str = "degenerocity-style with memes and reaction clips"
    whisper_model: str = "medium"


class ClipUpdate(BaseModel):
    clip_start: float
    clip_end: float
    video_id: Optional[str] = None
    video_url: Optional[str] = None
    video_title: Optional[str] = None


class BulkClipUpdate(BaseModel):
    clips: list[dict]


class AlternativeSearchRequest(BaseModel):
    search_query: Optional[str] = None  # Custom query, or use beat's query if None


# Mount static files
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/")
async def index():
    """Serve the main SPA."""
    template_path = Path(__file__).parent / "templates" / "index.html"
    if template_path.exists():
        return FileResponse(template_path)
    return {"message": "GoofyVidCreator API", "docs": "/docs"}


# ============== Project Management ==============

@app.post("/api/projects")
async def create_project(audio: UploadFile = File(...)):
    """Upload audio and create a new project."""
    project_id = str(uuid.uuid4())[:8]
    project_dir = PROJECTS_DIR / project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    # Save uploaded audio
    audio_ext = Path(audio.filename).suffix or ".mp3"
    audio_path = project_dir / f"audio{audio_ext}"

    with open(audio_path, "wb") as f:
        content = await audio.read()
        f.write(content)

    # Initialize project status
    project_statuses[project_id] = ProjectStatus(
        status="pending",
        progress=0,
        current_step="Audio uploaded, ready to process",
        created_at=datetime.now().isoformat()
    )

    # Save project metadata
    metadata = {
        "id": project_id,
        "audio_filename": audio.filename,
        "audio_path": str(audio_path),
        "created_at": datetime.now().isoformat(),
    }
    with open(project_dir / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    return {
        "project_id": project_id,
        "message": "Project created successfully",
        "audio_filename": audio.filename,
    }


@app.get("/api/projects")
async def list_projects():
    """List all projects."""
    projects = []
    for project_dir in PROJECTS_DIR.iterdir():
        if project_dir.is_dir():
            metadata_path = project_dir / "metadata.json"
            if metadata_path.exists():
                with open(metadata_path) as f:
                    metadata = json.load(f)
                    status = project_statuses.get(project_dir.name, ProjectStatus(
                        status="unknown", progress=0, current_step=""
                    ))
                    metadata["status"] = status.status
                    projects.append(metadata)
    return {"projects": projects}


@app.get("/api/projects/{project_id}")
async def get_project(project_id: str):
    """Get project details."""
    project_dir = PROJECTS_DIR / project_id
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project not found")

    metadata_path = project_dir / "metadata.json"
    if not metadata_path.exists():
        raise HTTPException(status_code=404, detail="Project metadata not found")

    with open(metadata_path) as f:
        metadata = json.load(f)

    status = project_statuses.get(project_id, ProjectStatus(
        status="unknown", progress=0, current_step=""
    ))

    # Check for generated files
    metadata["has_transcript"] = (project_dir / "transcript.json").exists()
    metadata["has_beats"] = (project_dir / "smart_beats.json").exists()
    metadata["has_clips"] = (project_dir / "clip_selections.json").exists()
    metadata["has_video"] = (project_dir / "final_video.mp4").exists()
    metadata["status_info"] = status.to_dict()

    return metadata


@app.delete("/api/projects/{project_id}")
async def delete_project(project_id: str):
    """Delete a project."""
    project_dir = PROJECTS_DIR / project_id
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project not found")

    shutil.rmtree(project_dir)
    if project_id in project_statuses:
        del project_statuses[project_id]

    return {"message": "Project deleted"}


# ============== Pipeline Processing ==============

async def run_pipeline(project_id: str, topic: str, style: str, whisper_model: str):
    """Background task to run the AI pipeline."""
    project_dir = PROJECTS_DIR / project_id

    try:
        # Load metadata
        with open(project_dir / "metadata.json") as f:
            metadata = json.load(f)

        audio_path = Path(metadata["audio_path"])

        # Update status
        project_statuses[project_id] = ProjectStatus(
            status="transcribing",
            progress=10,
            current_step="Transcribing audio with Whisper..."
        )

        # Initialize pipeline
        openai_key = os.environ.get("OPENAI_API_KEY")
        youtube_key = os.environ.get("YOUTUBE_API_KEY", "")

        if not openai_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")

        pipeline = IntelligentVideoPipeline(
            openai_api_key=openai_key,
            youtube_api_key=youtube_key,
            cache_dir=project_dir / "cache",
        )

        # Run the pipeline (this is synchronous, but we're in a background task)
        project_statuses[project_id] = ProjectStatus(
            status="processing",
            progress=20,
            current_step="Running AI pipeline..."
        )

        # Step 1: Transcribe
        from vo2viz.core.transcribe import transcribe_audio

        project_statuses[project_id].current_step = "Transcribing audio..."
        project_statuses[project_id].progress = 15

        transcript = transcribe_audio(
            audio_path,
            model_size=whisper_model,
            cache_dir=project_dir / "cache",
        )

        # Save transcript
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
                for seg in transcript.segments
            ],
        }
        with open(project_dir / "transcript.json", "w") as f:
            json.dump(transcript_dict, f, indent=2)

        # Step 2: Smart segmentation
        project_statuses[project_id].current_step = "AI analyzing transcript for beats..."
        project_statuses[project_id].progress = 35

        beats = pipeline.segmenter.segment_transcript(
            transcript_dict,
            topic=topic,
            style=style,
        )

        # Save beats
        pipeline._save_beats(beats, project_dir / "smart_beats.json")

        # Step 3: Find clips for each beat
        project_statuses[project_id].current_step = "Finding clips for each beat..."
        project_statuses[project_id].progress = 50

        clip_selections = []
        for i, beat in enumerate(beats):
            project_statuses[project_id].current_step = f"Finding clip {i+1}/{len(beats)}: {beat.text[:40]}..."
            project_statuses[project_id].progress = 50 + int((i / len(beats)) * 40)

            selection = pipeline._find_clip_for_beat(beat)
            clip_selections.append(selection)

        # Save clip selections
        pipeline._save_selections(clip_selections, project_dir / "clip_selections.json")

        # Done! Ready for review
        project_statuses[project_id] = ProjectStatus(
            status="ready",
            progress=100,
            current_step="Ready for review! Edit clip timestamps and render."
        )

    except Exception as e:
        project_statuses[project_id] = ProjectStatus(
            status="error",
            progress=0,
            current_step="",
            error_message=str(e)
        )
        raise


@app.post("/api/projects/{project_id}/process")
async def process_project(project_id: str, request: ProcessRequest, background_tasks: BackgroundTasks):
    """Start processing the audio through the AI pipeline."""
    project_dir = PROJECTS_DIR / project_id
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project not found")

    # Check if already processing
    current_status = project_statuses.get(project_id)
    if current_status and current_status.status in ["transcribing", "processing", "rendering"]:
        raise HTTPException(status_code=400, detail="Project is already being processed")

    # Start background processing
    background_tasks.add_task(
        run_pipeline,
        project_id,
        request.topic,
        request.style,
        request.whisper_model
    )

    return {"message": "Processing started", "project_id": project_id}


@app.get("/api/projects/{project_id}/status")
async def get_project_status(project_id: str):
    """Get processing status."""
    status = project_statuses.get(project_id)
    if not status:
        # Check if project exists and has files
        project_dir = PROJECTS_DIR / project_id
        if not project_dir.exists():
            raise HTTPException(status_code=404, detail="Project not found")

        # Infer status from files
        if (project_dir / "clip_selections.json").exists():
            return {"status": "ready", "progress": 100, "current_step": "Ready for review"}
        elif (project_dir / "metadata.json").exists():
            return {"status": "pending", "progress": 0, "current_step": "Waiting to process"}
        else:
            raise HTTPException(status_code=404, detail="Project not found")

    return status.to_dict()


# ============== Clip Data ==============

@app.get("/api/projects/{project_id}/beats")
async def get_beats(project_id: str):
    """Get smart beats data."""
    beats_path = PROJECTS_DIR / project_id / "smart_beats.json"
    if not beats_path.exists():
        raise HTTPException(status_code=404, detail="Beats not found. Run processing first.")

    with open(beats_path) as f:
        beats = json.load(f)

    return {"beats": beats}


@app.get("/api/projects/{project_id}/clips")
async def get_clips(project_id: str):
    """Get clip selections data."""
    clips_path = PROJECTS_DIR / project_id / "clip_selections.json"
    if not clips_path.exists():
        raise HTTPException(status_code=404, detail="Clips not found. Run processing first.")

    with open(clips_path) as f:
        clips = json.load(f)

    return {"clips": clips}


@app.put("/api/projects/{project_id}/clips/{beat_index}")
async def update_clip(project_id: str, beat_index: int, update: ClipUpdate):
    """Update a single clip's timestamps."""
    clips_path = PROJECTS_DIR / project_id / "clip_selections.json"
    if not clips_path.exists():
        raise HTTPException(status_code=404, detail="Clips not found")

    with open(clips_path) as f:
        clips = json.load(f)

    if beat_index < 0 or beat_index >= len(clips):
        raise HTTPException(status_code=400, detail="Invalid beat index")

    # Update the clip
    clips[beat_index]["clip_start"] = update.clip_start
    clips[beat_index]["clip_end"] = update.clip_end

    # If switching video (new video_id provided different from current)
    if update.video_id and update.video_id != clips[beat_index].get("video_id"):
        clips[beat_index]["video_id"] = update.video_id
        clips[beat_index]["video_url"] = update.video_url
        clips[beat_index]["video_title"] = update.video_title
        clips[beat_index]["confidence"] = 1.0  # User override = 100% confidence
        clips[beat_index]["why_it_fits"] = "User selected alternative"
    elif update.video_id:
        # Same video, just update metadata if provided
        if update.video_url:
            clips[beat_index]["video_url"] = update.video_url
        if update.video_title:
            clips[beat_index]["video_title"] = update.video_title

    # Save back
    with open(clips_path, "w") as f:
        json.dump(clips, f, indent=2)

    return {"message": "Clip updated", "clip": clips[beat_index]}


@app.put("/api/projects/{project_id}/clips")
async def update_all_clips(project_id: str, update: BulkClipUpdate):
    """Bulk update all clips."""
    clips_path = PROJECTS_DIR / project_id / "clip_selections.json"

    with open(clips_path, "w") as f:
        json.dump(update.clips, f, indent=2)

    return {"message": "All clips updated"}


@app.post("/api/projects/{project_id}/clips/{beat_index}/search-alternatives")
async def search_alternative_clips(
    project_id: str,
    beat_index: int,
    request: AlternativeSearchRequest
):
    """Search for alternative clips for a specific beat using AI analysis."""
    project_dir = PROJECTS_DIR / project_id
    clips_path = project_dir / "clip_selections.json"

    if not clips_path.exists():
        raise HTTPException(status_code=404, detail="Clips not found. Run processing first.")

    # Load clip selections to get beat info
    with open(clips_path) as f:
        clips = json.load(f)

    if beat_index < 0 or beat_index >= len(clips):
        raise HTTPException(status_code=404, detail="Invalid beat index")

    clip = clips[beat_index]

    try:
        # Extract beat duration
        required_duration = clip['beat_end'] - clip['beat_start']

        # Determine search query
        search_query = request.search_query or clip.get('primary_clip_query', clip['beat_text'])

        # Initialize YouTube client and SmartClipMatcher
        openai_key = os.environ.get("OPENAI_API_KEY")
        youtube_key = os.environ.get("YOUTUBE_API_KEY", "")

        if not openai_key:
            raise HTTPException(status_code=500, detail="OPENAI_API_KEY not configured")

        from vo2viz.clients.youtube_client import YouTubeClient
        from vo2viz.ai.smart_segmenter import SmartClipMatcher, SmartBeat

        youtube_client = YouTubeClient(api_key=youtube_key)
        clip_matcher = SmartClipMatcher(api_key=openai_key)

        # Search YouTube
        search_results = youtube_client.search(search_query, max_results=10)

        if not search_results:
            return {"alternatives": [], "search_query": search_query}

        # Create temporary SmartBeat object for AI analysis
        beat = SmartBeat(
            text=clip['beat_text'],
            start=clip['beat_start'],
            end=clip['beat_end'],
            words=clip.get('words', []),
            beat_type=clip.get('beat_type', 'statement'),
            energy_level=clip.get('energy_level', 'medium'),
            primary_clip=clip.get('primary_clip', {}),
            alternative_clips=clip.get('alternative_clips', [])
        )

        # Analyze each search result with AI
        alternatives = []
        for result in search_results[:10]:  # Analyze top 10 results
            try:
                # Call AI to find best timestamp in this video
                analysis = clip_matcher.find_best_clip(beat, [result], required_duration)

                # Format response
                alternatives.append({
                    "video_id": analysis.get("video_id", result.get("video_id")),
                    "video_title": result.get("title", "Unknown"),
                    "video_url": f"https://www.youtube.com/watch?v={result.get('video_id')}",
                    "thumbnail_url": f"https://i.ytimg.com/vi/{result.get('video_id')}/mqdefault.jpg",
                    "clip_start": analysis.get("clip_start", 0),
                    "clip_end": analysis.get("clip_end", required_duration),
                    "confidence": analysis.get("confidence", 0.5),
                    "why_it_fits": analysis.get("why_it_fits", ""),
                    "view_count": result.get("view_count", 0),
                    "duration": result.get("duration", 0)
                })
            except Exception as e:
                # If AI analysis fails for this video, include it with default values
                print(f"Failed to analyze video {result.get('video_id')}: {e}")
                alternatives.append({
                    "video_id": result.get("video_id"),
                    "video_title": result.get("title", "Unknown"),
                    "video_url": f"https://www.youtube.com/watch?v={result.get('video_id')}",
                    "thumbnail_url": f"https://i.ytimg.com/vi/{result.get('video_id')}/mqdefault.jpg",
                    "clip_start": 0,
                    "clip_end": required_duration,
                    "confidence": 0.3,
                    "why_it_fits": "Unable to analyze (AI error)",
                    "view_count": result.get("view_count", 0),
                    "duration": result.get("duration", 0)
                })

        # Sort by confidence (descending) and return top 5
        alternatives.sort(key=lambda x: x["confidence"], reverse=True)

        return {
            "alternatives": alternatives[:5],
            "search_query": search_query
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error searching alternatives: {e}")
        raise HTTPException(status_code=500, detail=f"Error searching alternatives: {str(e)}")


# ============== Rendering ==============

async def render_video(project_id: str):
    """Background task to render the final video."""
    project_dir = PROJECTS_DIR / project_id

    try:
        project_statuses[project_id] = ProjectStatus(
            status="rendering",
            progress=10,
            current_step="Downloading videos..."
        )

        # Load metadata and clips
        with open(project_dir / "metadata.json") as f:
            metadata = json.load(f)

        with open(project_dir / "clip_selections.json") as f:
            clip_selections = json.load(f)

        audio_path = Path(metadata["audio_path"])

        # Initialize downloader
        downloader = VideoDownloader(cache_dir=project_dir / "cache" / "videos")

        # Download all videos
        clips = []
        for i, sel in enumerate(clip_selections):
            project_statuses[project_id].current_step = f"Downloading {i+1}/{len(clip_selections)}: {sel['video_title'][:30]}..."
            project_statuses[project_id].progress = 10 + int((i / len(clip_selections)) * 40)

            try:
                video_path = downloader.download(sel["video_id"])

                # Create a beat-like object for the editor
                beat = SimpleNamespace(
                    start_time=sel["beat_start"],
                    end_time=sel["beat_end"],
                    text=sel.get("beat_text", ""),
                    words=sel.get("words"),
                )

                clips.append({
                    "video_path": video_path,
                    "start_time": sel["clip_start"],
                    "end_time": sel["clip_end"],
                    "beat": beat,
                })
            except Exception as e:
                print(f"Failed to download {sel['video_id']}: {e}")
                continue

        if not clips:
            raise ValueError("No clips could be downloaded")

        # Render video
        project_statuses[project_id].current_step = "Rendering final video..."
        project_statuses[project_id].progress = 60

        output_path = project_dir / "final_video.mp4"

        create_video_from_smart_clips(
            audio_path=str(audio_path),
            clips=clips,
            output_path=str(output_path),
        )

        project_statuses[project_id] = ProjectStatus(
            status="complete",
            progress=100,
            current_step="Video ready for download!"
        )

    except Exception as e:
        project_statuses[project_id] = ProjectStatus(
            status="error",
            progress=0,
            current_step="",
            error_message=str(e)
        )
        raise


@app.post("/api/projects/{project_id}/render")
async def start_render(project_id: str, background_tasks: BackgroundTasks):
    """Start rendering the final video."""
    project_dir = PROJECTS_DIR / project_id
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project not found")

    clips_path = project_dir / "clip_selections.json"
    if not clips_path.exists():
        raise HTTPException(status_code=400, detail="No clips to render. Run processing first.")

    # Check if already rendering
    current_status = project_statuses.get(project_id)
    if current_status and current_status.status == "rendering":
        raise HTTPException(status_code=400, detail="Already rendering")

    background_tasks.add_task(render_video, project_id)

    return {"message": "Rendering started"}


@app.get("/api/projects/{project_id}/download")
async def download_video(project_id: str):
    """Download the rendered video."""
    video_path = PROJECTS_DIR / project_id / "final_video.mp4"
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Video not found. Render first.")

    return FileResponse(
        video_path,
        media_type="video/mp4",
        filename=f"goofyvid_{project_id}.mp4"
    )


@app.get("/api/projects/{project_id}/audio")
async def get_audio(project_id: str):
    """Get the project audio file."""
    project_dir = PROJECTS_DIR / project_id
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project not found")

    # Find audio file
    for ext in [".mp3", ".wav", ".m4a", ".ogg", ".flac"]:
        audio_path = project_dir / f"audio{ext}"
        if audio_path.exists():
            return FileResponse(audio_path, media_type=f"audio/{ext[1:]}")

    raise HTTPException(status_code=404, detail="Audio not found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
