/**
 * GoofyVidCreator - Main Application
 * Ties together all components and manages application state
 */

class App {
    constructor() {
        this.projectId = null;
        this.clips = [];
        this.beats = [];
        this.currentBeatIndex = 0;

        this.player = null;
        this.clipEditor = null;
        this.beatTimeline = null;
        this.alternativesPanel = null;

        this.init();
    }

    async init() {
        // Initialize player
        this.player = new VideoPlayer('youtube-player');
        await this.player.init();

        // Initialize beat timeline
        this.beatTimeline = new BeatTimeline({
            containerId: 'beat-list',
            onBeatSelect: (index) => this.goToBeat(index)
        });

        // Initialize clip editor
        this.clipEditor = new ClipEditor({
            player: this.player,
            onSave: (data) => this.saveClip(data),
            onNext: () => this.nextBeat(),
            onPrev: () => this.prevBeat()
        });

        // Initialize alternatives panel
        this.alternativesPanel = new AlternativesPanel({
            projectId: () => this.projectId,
            onClipSelect: (clipData) => this.switchClip(clipData)
        });

        // Setup UI events
        this.setupUploadUI();
        this.setupEditorUI();

        // Load recent projects
        await this.loadRecentProjects();

        // Check for project in URL
        const urlParams = new URLSearchParams(window.location.search);
        const projectId = urlParams.get('project');
        if (projectId) {
            await this.loadProject(projectId);
        }
    }

    // ==================== View Management ====================

    showView(viewName) {
        document.querySelectorAll('.view').forEach(el => {
            el.classList.add('hidden');
        });
        const view = document.getElementById(`view-${viewName}`);
        if (view) view.classList.remove('hidden');
    }

    // ==================== Upload UI ====================

    setupUploadUI() {
        const uploadZone = document.getElementById('upload-zone');
        const audioInput = document.getElementById('audio-input');
        const uploadForm = document.getElementById('upload-form');
        const selectedFile = document.getElementById('selected-file');
        const startBtn = document.getElementById('start-processing');

        let selectedAudioFile = null;

        // Click to browse
        uploadZone.addEventListener('click', () => audioInput.click());

        // Drag and drop
        uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadZone.classList.add('border-purple-500');
        });

        uploadZone.addEventListener('dragleave', () => {
            uploadZone.classList.remove('border-purple-500');
        });

        uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadZone.classList.remove('border-purple-500');
            const file = e.dataTransfer.files[0];
            if (file && file.type.startsWith('audio/')) {
                handleFileSelect(file);
            }
        });

        // File input change
        audioInput.addEventListener('change', (e) => {
            if (e.target.files[0]) {
                handleFileSelect(e.target.files[0]);
            }
        });

        const handleFileSelect = (file) => {
            selectedAudioFile = file;
            selectedFile.textContent = `Selected: ${file.name}`;
            uploadForm.classList.remove('hidden');
        };

        // Start processing
        startBtn.addEventListener('click', async () => {
            if (!selectedAudioFile) return;

            try {
                startBtn.disabled = true;
                startBtn.textContent = 'Uploading...';

                // Create project
                const result = await api.createProject(selectedAudioFile);
                this.projectId = result.project_id;

                // Update URL
                window.history.pushState({}, '', `?project=${this.projectId}`);

                // Start processing
                const topic = document.getElementById('topic-input').value;
                const style = document.getElementById('style-input').value;
                const whisperModel = document.getElementById('whisper-model').value;

                await api.processProject(this.projectId, { topic, style, whisperModel });

                // Switch to processing view
                this.showView('processing');
                this.pollProcessingStatus();

            } catch (err) {
                alert('Error: ' + err.message);
                startBtn.disabled = false;
                startBtn.textContent = 'Start AI Processing';
            }
        });
    }

    async loadRecentProjects() {
        try {
            const { projects } = await api.listProjects();
            const container = document.getElementById('projects-list');

            if (projects.length === 0) {
                container.innerHTML = '<p class="text-gray-500">No recent projects</p>';
                return;
            }

            container.innerHTML = projects.map(p => `
                <div class="bg-gray-800 p-3 rounded flex justify-between items-center">
                    <div>
                        <p class="font-medium">${p.audio_filename}</p>
                        <p class="text-sm text-gray-400">${p.status} - ${new Date(p.created_at).toLocaleString()}</p>
                    </div>
                    <div class="flex gap-2">
                        <button onclick="app.loadProject('${p.id}')" class="bg-purple-600 hover:bg-purple-700 px-3 py-1 rounded text-sm">
                            Open
                        </button>
                        <button onclick="app.deleteProject('${p.id}')" class="bg-red-600 hover:bg-red-700 px-3 py-1 rounded text-sm">
                            Delete
                        </button>
                    </div>
                </div>
            `).join('');
        } catch (err) {
            console.error('Failed to load projects:', err);
        }
    }

    async deleteProject(projectId) {
        if (!confirm('Delete this project?')) return;
        try {
            await api.deleteProject(projectId);
            await this.loadRecentProjects();
        } catch (err) {
            alert('Error: ' + err.message);
        }
    }

    // ==================== Processing ====================

    async pollProcessingStatus() {
        const stepEl = document.getElementById('processing-step');
        const progressEl = document.getElementById('processing-progress');
        const statusEl = document.getElementById('processing-status');

        try {
            const status = await api.pollStatus(this.projectId, (s) => {
                stepEl.textContent = s.current_step;
                progressEl.style.width = `${s.progress}%`;
                statusEl.textContent = `${s.progress}% complete`;

                return s.status === 'ready' || s.status === 'complete' || s.status === 'error';
            });

            if (status.status === 'ready') {
                await this.loadProject(this.projectId);
            } else if (status.status === 'error') {
                alert('Processing failed: ' + status.error_message);
                this.showView('upload');
            }
        } catch (err) {
            alert('Error: ' + err.message);
            this.showView('upload');
        }
    }

    // ==================== Project Loading ====================

    async loadProject(projectId) {
        this.projectId = projectId;
        window.history.pushState({}, '', `?project=${projectId}`);

        try {
            const project = await api.getProject(projectId);

            if (project.has_video) {
                // Video already rendered
                this.showComplete();
                return;
            }

            if (!project.has_clips) {
                // Not processed yet, check status
                const status = await api.getStatus(projectId);

                if (status.status === 'pending') {
                    // Need to process
                    this.showView('upload');
                    return;
                } else if (status.status !== 'ready') {
                    // Still processing
                    this.showView('processing');
                    this.pollProcessingStatus();
                    return;
                }
            }

            // Load clips and show editor
            const { clips } = await api.getClips(projectId);
            this.clips = clips;

            // Try to load beats too
            try {
                const { beats } = await api.getBeats(projectId);
                this.beats = beats;
            } catch (e) {
                console.warn('Could not load beats:', e);
            }

            this.beatTimeline.loadData(this.beats, this.clips);
            this.showView('editor');
            this.goToBeat(0);

        } catch (err) {
            alert('Error loading project: ' + err.message);
            this.showView('upload');
        }
    }

    // ==================== Editor UI ====================

    setupEditorUI() {
        // Navigation buttons
        document.getElementById('btn-prev').addEventListener('click', () => this.prevBeat());
        document.getElementById('btn-next').addEventListener('click', () => this.nextBeat());
        document.getElementById('btn-approve').addEventListener('click', () => this.clipEditor.saveAndNext());

        // Render button
        document.getElementById('btn-render').addEventListener('click', () => this.startRender());

        // New project button
        document.getElementById('btn-new-project').addEventListener('click', () => {
            this.projectId = null;
            window.history.pushState({}, '', '/');
            this.showView('upload');
            this.loadRecentProjects();
        });
    }

    goToBeat(index) {
        if (index < 0 || index >= this.clips.length) return;

        this.currentBeatIndex = index;
        const clip = this.clips[index];

        // Update UI
        document.getElementById('current-beat-num').textContent = index + 1;
        document.getElementById('total-beats').textContent = this.clips.length;
        document.getElementById('beat-text').textContent = clip.beat_text;
        document.getElementById('beat-timing').textContent = `${clip.beat_start.toFixed(1)}s - ${clip.beat_end.toFixed(1)}s`;

        // Confidence badge
        const badge = document.getElementById('confidence-badge');
        badge.textContent = `${Math.round(clip.confidence * 100)}%`;
        badge.className = 'px-2 py-1 rounded text-sm ' + (
            clip.confidence >= 0.8 ? 'bg-green-600' :
            clip.confidence >= 0.5 ? 'bg-yellow-600' : 'bg-red-600'
        );

        // Clip info
        document.getElementById('video-title').textContent = clip.video_title;
        document.getElementById('why-it-fits').textContent = clip.why_it_fits || '';
        document.getElementById('search-query').textContent = clip.primary_clip_query || '';

        // Get beat start/end times (with fallback for old data)
        const beatStart = clip.beat_start ?? 0;
        const beatEnd = clip.beat_end ?? (clip.clip_end - clip.clip_start);

        // Load into editor with beat timing info
        this.clipEditor.loadClip(clip, index, beatStart, beatEnd);
        this.beatTimeline.setCurrentIndex(index);

        // Load into alternatives panel
        this.alternativesPanel.loadBeat(index, clip);
    }

    nextBeat() {
        if (this.currentBeatIndex < this.clips.length - 1) {
            this.goToBeat(this.currentBeatIndex + 1);
        }
    }

    prevBeat() {
        if (this.currentBeatIndex > 0) {
            this.goToBeat(this.currentBeatIndex - 1);
        }
    }

    async saveClip(data) {
        try {
            // Update local state
            this.clips[data.beatIndex].clip_start = data.clipStart;
            this.clips[data.beatIndex].clip_end = data.clipEnd;

            // Save to server
            await api.updateClip(this.projectId, data.beatIndex, {
                clipStart: data.clipStart,
                clipEnd: data.clipEnd
            });

            // Mark as reviewed
            this.beatTimeline.markReviewed(data.beatIndex);

        } catch (err) {
            console.error('Failed to save clip:', err);
        }
    }

    async switchClip(clipData) {
        try {
            const beatIndex = this.currentBeatIndex;

            // Update local state
            this.clips[beatIndex].video_id = clipData.videoId;
            this.clips[beatIndex].video_url = clipData.videoUrl;
            this.clips[beatIndex].video_title = clipData.videoTitle;
            this.clips[beatIndex].clip_start = clipData.clipStart;
            this.clips[beatIndex].clip_end = clipData.clipEnd;
            this.clips[beatIndex].confidence = clipData.confidence;
            this.clips[beatIndex].why_it_fits = clipData.whyItFits;

            // Save to server
            await api.updateClip(this.projectId, beatIndex, {
                clipStart: clipData.clipStart,
                clipEnd: clipData.clipEnd,
                videoId: clipData.videoId,
                videoUrl: clipData.videoUrl,
                videoTitle: clipData.videoTitle
            });

            // Reload current beat to show new clip
            this.goToBeat(beatIndex);

            // Update timeline to reflect new confidence
            this.beatTimeline.markReviewed(beatIndex);

        } catch (err) {
            console.error('Failed to switch clip:', err);
            alert('Error switching clip: ' + err.message);
        }
    }

    // ==================== Rendering ====================

    async startRender() {
        try {
            await api.startRender(this.projectId);
            this.showView('rendering');
            this.pollRenderStatus();
        } catch (err) {
            alert('Error: ' + err.message);
        }
    }

    async pollRenderStatus() {
        const progressEl = document.getElementById('render-progress');
        const statusEl = document.getElementById('render-status');

        try {
            const status = await api.pollStatus(this.projectId, (s) => {
                progressEl.style.width = `${s.progress}%`;
                statusEl.textContent = s.current_step;

                return s.status === 'complete' || s.status === 'error';
            });

            if (status.status === 'complete') {
                this.showComplete();
            } else if (status.status === 'error') {
                alert('Rendering failed: ' + status.error_message);
                this.showView('editor');
            }
        } catch (err) {
            alert('Error: ' + err.message);
            this.showView('editor');
        }
    }

    showComplete() {
        this.showView('complete');
        document.getElementById('download-link').href = api.getDownloadUrl(this.projectId);
    }
}

// Initialize app when DOM is ready
let app;
document.addEventListener('DOMContentLoaded', () => {
    app = new App();
});
