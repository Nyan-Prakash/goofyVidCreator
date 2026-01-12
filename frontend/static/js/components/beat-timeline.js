/**
 * Beat Timeline Component
 * Displays the list of beats with visual indicators and navigation
 */

class BeatTimeline {
    constructor(options) {
        this.containerId = options.containerId;
        this.onBeatSelect = options.onBeatSelect || (() => {});

        this.beats = [];
        this.clips = [];
        this.currentIndex = 0;
        this.reviewedBeats = new Set();

        this.container = document.getElementById(this.containerId);
    }

    /**
     * Load beats and clips data
     */
    loadData(beats, clips) {
        this.beats = beats;
        this.clips = clips;
        this.render();
        this.updateCounts();
    }

    /**
     * Set the current beat index
     */
    setCurrentIndex(index) {
        this.currentIndex = index;
        this.render();
    }

    /**
     * Mark a beat as reviewed
     */
    markReviewed(index) {
        this.reviewedBeats.add(index);
        this.render();
        this.updateCounts();
    }

    /**
     * Get confidence color class
     */
    getConfidenceColor(confidence) {
        if (confidence >= 0.8) return 'bg-green-600';
        if (confidence >= 0.5) return 'bg-yellow-600';
        return 'bg-red-600';
    }

    /**
     * Update count displays
     */
    updateCounts() {
        const reviewedEl = document.getElementById('reviewed-count');
        const totalEl = document.getElementById('total-count');

        if (reviewedEl) reviewedEl.textContent = this.reviewedBeats.size;
        if (totalEl) totalEl.textContent = this.clips.length;
    }

    /**
     * Render the beat list
     */
    render() {
        if (!this.container) return;

        this.container.innerHTML = '';

        this.clips.forEach((clip, index) => {
            const isActive = index === this.currentIndex;
            const isReviewed = this.reviewedBeats.has(index);
            const confidence = clip.confidence || 0;

            const beatEl = document.createElement('div');
            beatEl.className = `p-3 rounded cursor-pointer transition-colors ${
                isActive
                    ? 'bg-purple-600'
                    : isReviewed
                    ? 'bg-gray-700'
                    : 'bg-gray-800 hover:bg-gray-700'
            }`;

            beatEl.innerHTML = `
                <div class="flex items-center justify-between mb-1">
                    <span class="text-xs text-gray-400">${index + 1}</span>
                    <div class="flex items-center gap-2">
                        ${isReviewed ? '<span class="text-green-400 text-xs">&#10003;</span>' : ''}
                        <span class="w-2 h-2 rounded-full ${this.getConfidenceColor(confidence)}"></span>
                    </div>
                </div>
                <p class="text-sm truncate">${clip.beat_text}</p>
                <p class="text-xs text-gray-400 mt-1">${clip.beat_start.toFixed(1)}s - ${clip.beat_end.toFixed(1)}s</p>
            `;

            beatEl.addEventListener('click', () => {
                this.onBeatSelect(index);
            });

            this.container.appendChild(beatEl);
        });

        // Scroll active beat into view
        const activeEl = this.container.children[this.currentIndex];
        if (activeEl) {
            activeEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }
    }
}
