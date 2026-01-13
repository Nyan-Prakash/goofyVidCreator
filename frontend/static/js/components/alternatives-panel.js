/**
 * Alternatives Panel Component
 * Manages the alternatives search UI and interaction
 */
class AlternativesPanel {
    constructor(options) {
        this.projectId = options.projectId;
        this.onClipSelect = options.onClipSelect;

        this.currentBeatIndex = null;
        this.currentClip = null;
        this.alternatives = [];
        this.isLoading = false;

        // DOM elements
        this.searchInput = document.getElementById('alt-search-input');
        this.searchBtn = document.getElementById('btn-search-alternatives');
        this.resultsList = document.getElementById('alternatives-list');

        this._setupEventListeners();
    }

    /**
     * Load a beat into the alternatives panel
     */
    loadBeat(beatIndex, clip) {
        this.currentBeatIndex = beatIndex;
        this.currentClip = clip;

        // Pre-fill search input with current clip's query
        const defaultQuery = clip.primary_clip_query || clip.beat_text;
        this.searchInput.value = defaultQuery;

        // Clear previous results
        this.resultsList.innerHTML = '';
        this.alternatives = [];
    }

    /**
     * Search for alternative clips
     */
    async searchAlternatives(customQuery = null) {
        if (this.isLoading) return;

        const query = customQuery || this.searchInput.value.trim();
        if (!query) {
            this._renderError('Please enter a search query');
            return;
        }

        try {
            this.isLoading = true;
            this._renderLoadingState();
            this.searchBtn.disabled = true;

            // Get project ID (could be a function)
            const projectId = typeof this.projectId === 'function' ? this.projectId() : this.projectId;

            // Call API
            const response = await api.searchAlternativeClips(projectId, this.currentBeatIndex, query);

            this.alternatives = response.alternatives || [];

            if (this.alternatives.length === 0) {
                this._renderEmptyState();
            } else {
                this._renderResults(this.alternatives);
            }

        } catch (err) {
            console.error('Failed to search alternatives:', err);
            this._renderError(err.message || 'Failed to search alternatives');
        } finally {
            this.isLoading = false;
            this.searchBtn.disabled = false;
        }
    }

    /**
     * Render search results
     */
    _renderResults(alternatives) {
        this.resultsList.innerHTML = '';

        alternatives.forEach((alt, index) => {
            const card = document.createElement('div');
            card.className = 'bg-gray-700 rounded-lg p-3 hover:bg-gray-650 transition-colors';

            // Confidence badge color
            let confidenceClass = 'bg-red-600';
            if (alt.confidence >= 0.8) {
                confidenceClass = 'bg-green-600';
            } else if (alt.confidence >= 0.5) {
                confidenceClass = 'bg-yellow-600';
            }

            // Format view count
            let viewCountText = '';
            if (alt.view_count > 1000000) {
                viewCountText = (alt.view_count / 1000000).toFixed(1) + 'M views';
            } else if (alt.view_count > 1000) {
                viewCountText = (alt.view_count / 1000).toFixed(0) + 'K views';
            } else {
                viewCountText = alt.view_count + ' views';
            }

            card.innerHTML = `
                <div class="flex items-start gap-2 mb-2">
                    <img
                        src="${alt.thumbnail_url}"
                        class="w-16 h-12 rounded object-cover"
                        alt="Video thumbnail"
                        onerror="this.style.display='none'"
                    />
                    <div class="flex-1 min-w-0">
                        <p class="text-sm font-medium truncate" title="${alt.video_title}">${alt.video_title}</p>
                        <div class="flex items-center gap-2 mt-1">
                            <span class="text-xs px-2 py-0.5 rounded ${confidenceClass}">
                                ${Math.round(alt.confidence * 100)}%
                            </span>
                            <span class="text-xs text-gray-400">
                                ${viewCountText}
                            </span>
                        </div>
                    </div>
                </div>
                <p class="text-xs text-gray-400 mb-2">${alt.why_it_fits || 'No description available'}</p>
                <p class="text-xs text-gray-500 mb-2">
                    Clip: ${alt.clip_start.toFixed(1)}s - ${alt.clip_end.toFixed(1)}s
                </p>
                <button
                    class="use-clip-btn w-full bg-green-600 hover:bg-green-700 py-1.5 px-3 rounded text-sm font-medium transition-colors"
                    data-index="${index}"
                >
                    Use This Clip
                </button>
            `;

            // Add click handler for "Use This Clip" button
            const useBtn = card.querySelector('.use-clip-btn');
            useBtn.addEventListener('click', () => {
                this.onClipSelect({
                    videoId: alt.video_id,
                    videoUrl: alt.video_url,
                    videoTitle: alt.video_title,
                    clipStart: alt.clip_start,
                    clipEnd: alt.clip_end,
                    confidence: alt.confidence,
                    whyItFits: alt.why_it_fits
                });
            });

            this.resultsList.appendChild(card);
        });
    }

    /**
     * Render loading state
     */
    _renderLoadingState() {
        this.resultsList.innerHTML = `
            <div class="text-center py-8">
                <div class="animate-spin w-8 h-8 border-4 border-purple-500 border-t-transparent rounded-full mx-auto mb-2"></div>
                <p class="text-gray-400 text-sm">Searching for alternatives...</p>
            </div>
        `;
    }

    /**
     * Render empty state (no results)
     */
    _renderEmptyState() {
        this.resultsList.innerHTML = `
            <div class="text-center text-gray-400 py-8">
                <p class="mb-2">No alternatives found for this query.</p>
                <p class="text-sm">Try a different search term.</p>
            </div>
        `;
    }

    /**
     * Render error state
     */
    _renderError(message) {
        this.resultsList.innerHTML = `
            <div class="text-center text-red-400 py-8">
                <p class="mb-2">Error: ${message}</p>
                <p class="text-sm">Please try again.</p>
            </div>
        `;
    }

    /**
     * Setup event listeners
     */
    _setupEventListeners() {
        // Search button click
        this.searchBtn.addEventListener('click', () => {
            this.searchAlternatives();
        });

        // Enter key in search input
        this.searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.searchAlternatives();
            }
        });
    }
}
