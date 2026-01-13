/**
 * API client for GoofyVidCreator backend
 */

const API_BASE = '/api';

const api = {
    /**
     * Upload audio and create a new project
     */
    async createProject(audioFile) {
        const formData = new FormData();
        formData.append('audio', audioFile);

        const response = await fetch(`${API_BASE}/projects`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to create project');
        }

        return response.json();
    },

    /**
     * List all projects
     */
    async listProjects() {
        const response = await fetch(`${API_BASE}/projects`);
        if (!response.ok) throw new Error('Failed to list projects');
        return response.json();
    },

    /**
     * Get project details
     */
    async getProject(projectId) {
        const response = await fetch(`${API_BASE}/projects/${projectId}`);
        if (!response.ok) throw new Error('Project not found');
        return response.json();
    },

    /**
     * Delete a project
     */
    async deleteProject(projectId) {
        const response = await fetch(`${API_BASE}/projects/${projectId}`, {
            method: 'DELETE'
        });
        if (!response.ok) throw new Error('Failed to delete project');
        return response.json();
    },

    /**
     * Start processing a project
     */
    async processProject(projectId, { topic, style, whisperModel }) {
        const response = await fetch(`${API_BASE}/projects/${projectId}/process`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                topic,
                style,
                whisper_model: whisperModel
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to start processing');
        }

        return response.json();
    },

    /**
     * Get processing status
     */
    async getStatus(projectId) {
        const response = await fetch(`${API_BASE}/projects/${projectId}/status`);
        if (!response.ok) throw new Error('Failed to get status');
        return response.json();
    },

    /**
     * Get beats data
     */
    async getBeats(projectId) {
        const response = await fetch(`${API_BASE}/projects/${projectId}/beats`);
        if (!response.ok) throw new Error('Beats not found');
        return response.json();
    },

    /**
     * Get clip selections
     */
    async getClips(projectId) {
        const response = await fetch(`${API_BASE}/projects/${projectId}/clips`);
        if (!response.ok) throw new Error('Clips not found');
        return response.json();
    },

    /**
     * Update a single clip
     */
    async updateClip(projectId, beatIndex, { clipStart, clipEnd, videoId, videoUrl, videoTitle }) {
        const response = await fetch(`${API_BASE}/projects/${projectId}/clips/${beatIndex}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                clip_start: clipStart,
                clip_end: clipEnd,
                video_id: videoId,
                video_url: videoUrl,
                video_title: videoTitle
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to update clip');
        }

        return response.json();
    },

    /**
     * Search for alternative clips for a beat
     */
    async searchAlternativeClips(projectId, beatIndex, customQuery = null) {
        const response = await fetch(
            `${API_BASE}/projects/${projectId}/clips/${beatIndex}/search-alternatives`,
            {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    search_query: customQuery
                })
            }
        );

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to search alternatives');
        }

        return response.json();
    },

    /**
     * Bulk update all clips
     */
    async updateAllClips(projectId, clips) {
        const response = await fetch(`${API_BASE}/projects/${projectId}/clips`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ clips })
        });

        if (!response.ok) throw new Error('Failed to update clips');
        return response.json();
    },

    /**
     * Start rendering
     */
    async startRender(projectId) {
        const response = await fetch(`${API_BASE}/projects/${projectId}/render`, {
            method: 'POST'
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to start render');
        }

        return response.json();
    },

    /**
     * Get download URL
     */
    getDownloadUrl(projectId) {
        return `${API_BASE}/projects/${projectId}/download`;
    },

    /**
     * Get audio URL
     */
    getAudioUrl(projectId) {
        return `${API_BASE}/projects/${projectId}/audio`;
    },

    /**
     * Poll status until condition is met
     */
    async pollStatus(projectId, checkFn, interval = 1000) {
        return new Promise((resolve, reject) => {
            const poll = async () => {
                try {
                    const status = await this.getStatus(projectId);
                    if (status.status === 'error') {
                        reject(new Error(status.error_message || 'Processing failed'));
                        return;
                    }
                    if (checkFn(status)) {
                        resolve(status);
                    } else {
                        setTimeout(poll, interval);
                    }
                } catch (err) {
                    reject(err);
                }
            };
            poll();
        });
    }
};
