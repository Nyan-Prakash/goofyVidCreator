MVPSpec for GoofyVidCreator
===========================

Last updated: 2026-01-12

Purpose
-------
This document is the Product Requirements Document (PRD) and technical specification for the GoofyVidCreator project. It describes the Minimum Viable Product (MVP) — what the product does, how it works end-to-end, architectural and component design, data models, developer workflows, testing, deployment, and a prioritized roadmap.

Audience
--------
- Project maintainers and contributors
- Engineers building or extending the system
- Product managers and stakeholders evaluating scope
- QA and DevOps teams

Goals & Success Metrics
-----------------------
Primary goal: Produce short, entertaining videos automatically from an audio narration that uses editing heuristics and automated media selection to create comedic, paced social videos.

Success metrics:
- End-to-end automation: Given an audio file (and optional transcript), automatically produce a final video without manual intervention.
- Time-to-first-video: <= 10 minutes to render a 1–2 minute video on a developer machine (with adequate media assets and ffmpeg).
- Quality indicators: 70% of generated videos judged "watchable/entertaining" in internal user testing.
- Throughput: Ability to process 30+ videos/day in batch on a modest cloud worker pool.

High-level Product Overview
---------------------------
GoofyVidCreator converts spoken audio (podcast segments, monologues, scripts) into short, shareable videos with comedic timing by:
1. Ingesting audio and transcribing (or accepting transcript input).
2. Segmenting the transcript into timed beats/segments.
3. Running intent and tone analysis to classify beats (explainer, example, punchline, transition, etc.).
4. Generating media search queries for topic b-roll and comedic cutaways per beat.
5. Selecting media (local cache, online stock/video APIs, or creator-supplied assets).
6. Assembling the timeline: primary footage (talking head / waveform / text overlays), b-roll, cutaways, and sound mixing.
7. Rendering final video (ffmpeg pipeline) and producing metadata (clips, beat timings, smart beats, transcript).

Core User Personas
------------------
- Solo creators wanting quick social-video versions of long-form audio.
- Small studios automating video repurposing.
- Engineers and hobbyists experimenting with automated editing.

Key Features (MVP)
------------------
- Audio ingestion: Accept local audio files (mp3, wav) or existing videos.
- Speech-to-text: Integrate with an on-prem or cloud speech API (configurable) or accept user-supplied transcript.
- Beat segmentation: Break transcript into beats with start/end times (Word/Beat models).
- Intent & tone analysis: Classify beats into BeatType and score punchlines.
- Cutaway and topic queries: Generate search queries and cutaway styles.
- Media selection: Search and fetch media from local cache or stock APIs; simple matching heuristics.
- Timeline generation: Output a final timeline and intermediate metadata (clip selections, smart_beats.json, transcript.json).
- Rendering: Render video using ffmpeg (templates & composition rules).
- Web UI / CLI: A minimal frontend for launching jobs and previewing outputs (static HTML + small Flask server included in repo).

Non-MVP but important features to plan
- Fine-grained scene transitions and animated text overlays.
- Integration with multiple stock APIs (Pexels, Shutterstock, Storyblocks) and caching.
- Advanced ML models for humor detection, summarization, and novelty detection.
- Collaborative editing interface and manual overrides.

Architecture & Components
-------------------------
This section describes the modular architecture of the system and responsibilities of each component.

1) Coordinator / Orchestrator
- Entrypoints: CLI scripts in repo root (e.g., demo_render.py, test_render.sh), and web entrypoint at `frontend/app.py` and `frontend/server.py`.
- Responsibilities: Accept user input, coordinate transcription, segmentation, query generation, media lookup, timeline assembly, and invoke renderer.

2) Transcription Layer
- Integrations: pluggable adapter for local models (whisper/open-source) or cloud STT.
- Outputs: `transcript.json` that includes list of `Word` objects with start/end timestamps and text.
- Files in repo: several helpers and tests reference `transcript` models under `src/vo2viz/models`.

3) Segmentation & Beat Analysis
- Purpose: Convert continuous transcript into beats (Beat model) which are the primary unit for visual selection.
- Key algorithms:
  - Silence detection and punctuation-aware segmentation.
  - Heuristic rules to join or split beats for comedic pacing.
- Models: `src/vo2viz/models/beat.py` defines `Beat`, `BeatType`, `CutawayStyle`, and `CutawayQuery`.
- Analysis results stored in `smart_beats.json` and used downstream in query generation and rendering.

4) Intent & Tone Analysis
- Responsibilities: Use lightweight ML or rules to determine beat_type, tone, keywords, entities, sentiment, and punchline_score.
- Implementation: `intent.py` (referenced by Beat model comment) populates `Beat` analysis fields.
- Typical outputs: For each Beat, fields like `beat_type`, `tone`, `keywords`, `entities`, `sentiment`, and `punchline_score`.

5) Query Generation
- Purpose: For each beat, generate `topic_queries` (b-roll) and `cutaway_queries` (with style) which drive media lookup.
- Implementation file: `queries.py` (expected). Query rules prioritize keywords, named entities, and contrasting terms for ironic cutaways.

6) Media Lookup & Asset Management
- Responsibilities:
  - Local cache management under `data/cache/` and many `output_*` folders in repo.
  - API adapters to fetch images/videos from stock services.
  - Deduplication, scoring, and metadata tagging.
- Outputs: Selected media per beat and file references stored in `clip_selections.json`.

7) Timeline & Composition Engine
- Responsibilities: Convert beats and selected media into a timeline compatible with ffmpeg.
- Elements: layer ordering (voice, b-roll, cutaway overlay, text overlays), timing alignment, crossfade rules, sound ducking, and punchline emphasis (quick cuts / jump-cuts on punchlines).

8) Renderer
- Uses ffmpeg via commandline to compose final video track and do audio mixing.
- Example scripts: `demo_render.py`, `test_render.sh`.

9) Frontend (Minimal Web UI)
- Files: `frontend/index.html`, `frontend/app.py`, `frontend/server.py` provide a quick UI to submit jobs and view generated `final_video.mp4`.

Data Models
-----------
The system stores and passes a few canonical data artifacts. These should be honored for compatibility across modules.

- Word (transcript)
  - Fields: text, start, end, confidence, maybe speaker.
  - Stored in `transcript.json`.

- Beat (`src/vo2viz/models/beat.py`)
  - Fields (summary):
    - beat_id: unique string
    - start, end: floats (sec)
    - text: transcript segment
    - words: list[Word]
    - beat_type: EXPLAIN|EXAMPLE|EMPHASIS|PUNCHLINE|TRANSITION
    - tone: freeform (serious/ironic)
    - keywords: list[str]
    - entities: list[str]
    - sentiment: float (-1..1)
    - punchline_score: float (0..1)
    - topic_queries: list[str]
    - cutaway_queries: list[CutawayQuery]
  - Properties:
    - duration, is_punchline, needs_cutaway — helpers used in assembly logic.

- Clip Selection
  - `clip_selections.json`: mapping of beat_id to chosen assets, chosen trim times, and score.

- Smart Beats
  - `smart_beats.json`: annotated beats with extra heuristics (e.g., beat importance, weight for editing).

End-to-End Pipeline (Detailed)
------------------------------
1) Input
- Accepts: audio file, video file, or transcript.json.
- CLI: demo_render.py --audio audio.mp3 [--transcript transcript.json] [--config config.yaml]

2) Transcription
- If no transcript supplied, run STT to generate transcript.json with Word-level timestamps.

3) Preliminary segmentation
- Use silence detection, punctuation, and duration heuristics to create initial Beat objects.
- Export initial beats for review (optional) into `smart_beats.json`.

4) Analysis
- Intent/Tone: For each beat, run `intent.py` to classify beat_type, tone, keywords, entities, and sentiment.
- Compute punchline_score via heuristic (e.g., presence of incongruity words, high sentiment shift, comedic markers).

5) Query generation
- For each beat, run `queries.py` to produce:
  - topic_queries: prioritized list for b-roll
  - cutaway_queries: list of CutawayQuery(query, style) for comedic cutaways

6) Asset selection
- Query local cache first using query strings. If no sufficient assets, fall back to configured stock API.
- Score assets by relevance + novelty + duration match.
- Store selection in `clip_selections.json`.

7) Assembly
- Build a timeline file (JSON) with layered tracks and instructions for ffmpeg.
- Rules:
  - Primary: waveform or talking head footage aligned to entire audio.
  - B-roll: placed to cover beats classified as EXPLAIN/EXAMPLE.
  - Cutaway: short 1–2s clips with jump-cuts around PUNCHLINE beats.
  - Text overlays: when words are short or particularly witty.
  - Audio ducking: lower background music during punchlines by a configurable dB.

8) Render
- Use ffmpeg to render the assembled timeline into `final_video.mp4`.
- Output artifacts: `final_video.mp4`, `clip_selections.json`, `smart_beats.json`, `transcript.json`, render logs.

CLI & Web UX
-------------
CLI (examples):
- Render from audio: python demo_render.py --audio audio.mp3 --out output/final.mp4
- Render from video: python demo_render.py --video my_video.mp4
- Dry-run & preview metadata: python demo_render.py --audio audio.mp3 --dry-run --out metadata/

Web UI:
- Minimal single-page UI that allows uploading audio, starting render jobs, and viewing rendered output. The `frontend` folder contains a simple Flask server and static HTML used for demo scans.

Configuration
-------------
- `config.yaml` (or environment variables) control:
  - STT provider & credentials
  - Stock API credentials and fallback order
  - ffmpeg options (bitrate, codecs, resolution)
  - Cutaway & punchline thresholds (punchline_score thresholds, cutaway length)
  - Cache locations (data/cache/)
  - Logging and debug levels

File & Folder Conventions
-------------------------
- `src/` — core python code and models
- `frontend/` — minimal web UI
- `data/` — persistent caches and assets
- `output/` — generated outputs
- `tests/` — test-suite
- `demo_render.py`, `test_render.sh` — helper scripts for running the pipeline locally

Data Contracts (JSON Schemas)
-----------------------------
The MVP expects and emits several JSON artifacts. Example skeletons:
- transcript.json: list of Word objects: {text, start, end, confidence}
- smart_beats.json: list of Beat objects (as defined in `beat.py`)
- clip_selections.json: {beat_id: {asset_path, start, end, score, reason}}

Integrations & Third-party Services
-----------------------------------
- STT: Whisper/OpenAI or other configurable provider.
- Stock media search: Pexels, Unsplash (images only), or paid services via API adapters.
- Optional: YouTube or TikTok APIs for publishing (future).

Testing & QA
------------
- Unit tests: for models, query generation, selection heuristics (under `tests/`).
- Integration tests: run the pipeline on short sample audio to produce `final_video.mp4` and validate existence of artifacts.
- Visual regression: store sample outputs for human review; add simple heuristics (length, presence of cutaways) to auto-check.

Performance & Scaling
---------------------
- For MVP, single-machine ffmpeg-based rendering is acceptable. For higher throughput:
  - Use worker queue (Redis/RQ, Celery) to scale transcription and rendering tasks.
  - Use cloud build workers with GPU/CPU tuned instances for STT or heavy processing.
- Caching strategy: aggressively cache downloaded stock assets and transcriptions.

Security & Privacy
------------------
- Credentials for third-party services must be provided through environment variables and not committed to repo.
- Optional: support for private on-prem transcription to avoid sending audio to external vendors.
- Sanitize and validate user-uploaded files to avoid code execution risks.

Deployment
----------
- Local dev: Run `pip install -r frontend/requirements.txt` and `pip install -e .` then `python demo_render.py --audio sample.mp3`.
- Production (minimal): containerize with Docker, provide env vars for broadcast credentials, and mount persistent volumes for cache and outputs.

Observability & Logging
-----------------------
- Emit structured logs for each run with a run_id and beat-level events (analysis, queries generated, assets selected).
- Store render logs near outputs for troubleshooting.

Maintenance & Extensibility Notes
---------------------------------
- Keep analysis and query generation pluggable so new ML models can be swapped in.
- Centralize thresholds and heuristics in a single `config` module to make tuning predictable.
- Keep media backends behind an adapter layer so adding new stock providers is straightforward.

Roadmap (Prioritized)
----------------------
1. Stabilize MVP pipeline: ensure reproducible runs, document config, and add more tests.
2. Improve humor/punchline detection using small fine-tuned models or pattern sets.
3. Add richer transitions, animated text templates, and a templating engine for compositions.
4. Add web-based preview with timeline trimming and manual overrides.
5. Add direct publishing to social platforms.

Appendix: How Beat model is used in pipeline
--------------------------------------------
- Beats are the central unit. See `src/vo2viz/models/beat.py` for full definition.
- Typical usage:
  - create Beat objects from transcript segmentation
  - populate `words` from transcript Word items
  - run `intent.py` to fill `beat_type`, `tone`, `keywords`, `entities`, `sentiment`, `punchline_score`
  - run `queries.py` to fill `topic_queries` and `cutaway_queries` (CutawayQuery has `query` + `style`)
  - use `duration`, `is_punchline`, and `needs_cutaway` properties to assign media and timing decisions

Appendix: Example JSON (Beat)
-----------------------------
{
  "beat_id": "b0001",
  "start": 12.4,
  "end": 15.0,
  "text": "And then I discovered the secret sauce.",
  "beat_type": "PUNCHLINE",
  "punchline_score": 0.92,
  "topic_queries": ["cooking secret sauce", "kitchen montage"],
  "cutaway_queries": [{"query":"chef facepalm meme","style":"REACTION"}]
}

Contacts & Ownership
--------------------
- Repo owner: Nyan-Prakash (GitHub: Nyan-Prakash)
- Primary maintainers: listed in README.md

Open Questions & Decisions Needed
---------------------------------
- Which STT provider will be the default for shipped MVP? (Whisper local vs cloud)
- Which stock media providers are allowed/affordable for initial deployment?
- Acceptable defaults for punchline thresholds and cutaway lengths.

How to get started (developer checklist)
----------------------------------------
1. Clone repository and create virtual environment (Python 3.10+ recommended).
2. Install dependencies: pip install -r frontend/requirements.txt and any extras listed in pyproject.toml.
3. Place sample audio in repo root and run: python demo_render.py --audio sample/audio.mp3 --out output/
4. Inspect artifacts in `output/` and `ooutput_asdf/` style folders created by prior runs.

Revision History
----------------
- 2026-01-12: Initial MVPSpec.md created (detailed PRD and technical spec)


End of MVPSpec
