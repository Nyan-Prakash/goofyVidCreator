/**
 * Clip Editor Component
 * Handles the trim slider, in/out points, and keyboard shortcuts
 */

class ClipEditor {
    constructor(options) {
        this.player = options.player;
        this.onSave = options.onSave || (() => {});
        this.onNext = options.onNext || (() => {});
        this.onPrev = options.onPrev || (() => {});

        // Current clip state
        this.clipStart = 0;
        this.clipEnd = 10;
        this.videoDuration = 0;
        this.currentBeatIndex = 0;
        this.clip = null;
        this.beatDuration = 0;  // Required beat duration

        // DOM elements
        this.inTimeEl = document.getElementById('in-time');
        this.outTimeEl = document.getElementById('out-time');
        this.durationEl = document.getElementById('clip-duration');
        this.sliderEl = document.getElementById('trim-slider');
        this.rangeEl = document.getElementById('trim-range');
        this.inHandleEl = document.getElementById('in-handle');
        this.outHandleEl = document.getElementById('out-handle');
        this.playheadEl = document.getElementById('playhead');
        this.beatDurationEl = document.getElementById('beat-duration');
        this.clipDurationDisplayEl = document.getElementById('clip-duration-display');
        this.durationStatusEl = document.getElementById('duration-status');

        this._setupSlider();
        this._setupKeyboard();
    }

    /**
     * Load a clip for editing
     */
    loadClip(clip, beatIndex, beatStart, beatEnd) {
        this.clip = clip;
        this.currentBeatIndex = beatIndex;
        this.clipStart = clip.clip_start;
        this.clipEnd = clip.clip_end;

        // Calculate required beat duration
        this.beatDuration = beatEnd - beatStart;

        // Load video
        const videoId = clip.video_id;
        this.player.loadVideo(videoId, this.clipStart);

        // Wait for video to load to get duration
        setTimeout(() => {
            this.videoDuration = this.player.getDuration() || 60;
            this._updateUI();
        }, 1000);

        this._updateUI();
    }

    /**
     * Get current clip state
     */
    getClipState() {
        return {
            clipStart: this.clipStart,
            clipEnd: this.clipEnd,
            videoId: this.clip?.video_id
        };
    }

    /**
     * Set in point to current playback time
     */
    setInPoint() {
        const time = this.player.getCurrentTime();
        if (time < this.clipEnd) {
            this.clipStart = Math.max(0, time);
            this._updateUI();
        }
    }

    /**
     * Set out point to current playback time
     */
    setOutPoint() {
        const time = this.player.getCurrentTime();
        if (time > this.clipStart) {
            this.clipEnd = time;
            this._updateUI();
        }
    }

    /**
     * Nudge in point by delta seconds
     */
    nudgeIn(delta) {
        const newIn = Math.max(0, this.clipStart + delta);
        if (newIn < this.clipEnd) {
            this.clipStart = newIn;
            this._updateUI();
            this.player.seekTo(this.clipStart);
        }
    }

    /**
     * Nudge out point by delta seconds
     */
    nudgeOut(delta) {
        const newOut = Math.max(this.clipStart + 0.1, this.clipEnd + delta);
        if (newOut <= this.videoDuration) {
            this.clipEnd = newOut;
            this._updateUI();
        }
    }

    /**
     * Save current changes and move to next
     */
    saveAndNext() {
        this.onSave({
            beatIndex: this.currentBeatIndex,
            clipStart: this.clipStart,
            clipEnd: this.clipEnd
        });
        this.onNext();
    }

    /**
     * Preview the clip from in point
     */
    previewClip() {
        this.player.seekTo(this.clipStart);
        this.player.play();
    }

    _updateUI() {
        const clipDuration = this.clipEnd - this.clipStart;

        // Update time displays
        this.inTimeEl.textContent = this._formatTime(this.clipStart);
        this.outTimeEl.textContent = this._formatTime(this.clipEnd);
        this.durationEl.textContent = this._formatTime(clipDuration);

        // Update beat duration display
        if (this.beatDurationEl) {
            this.beatDurationEl.textContent = this._formatTime(this.beatDuration);
        }
        if (this.clipDurationDisplayEl) {
            this.clipDurationDisplayEl.textContent = this._formatTime(clipDuration);
        }

        // Validate clip duration against beat duration
        this._updateDurationStatus(clipDuration);

        // Update slider
        if (this.videoDuration > 0) {
            const inPercent = (this.clipStart / this.videoDuration) * 100;
            const outPercent = (this.clipEnd / this.videoDuration) * 100;

            this.inHandleEl.style.left = `${inPercent}%`;
            this.outHandleEl.style.left = `${outPercent}%`;
            this.rangeEl.style.left = `${inPercent}%`;
            this.rangeEl.style.width = `${outPercent - inPercent}%`;
        }
    }

    _updateDurationStatus(clipDuration) {
        if (!this.durationStatusEl || !this.clipDurationDisplayEl) return;

        const diff = clipDuration - this.beatDuration;
        const diffPercent = Math.abs((diff / this.beatDuration) * 100);

        // Clear previous status
        this.durationStatusEl.className = 'mt-2 text-sm px-2 py-1 rounded';
        this.clipDurationDisplayEl.className = 'text-xl font-bold';

        if (Math.abs(diff) < 0.1) {
            // Perfect match (within 0.1s)
            this.durationStatusEl.className += ' bg-green-900/50 text-green-400 border border-green-600';
            this.durationStatusEl.textContent = '✓ Perfect! Matches beat duration';
            this.clipDurationDisplayEl.className += ' text-green-400';
        } else if (clipDuration < this.beatDuration) {
            // Too short - CRITICAL ERROR
            const shortage = this.beatDuration - clipDuration;
            this.durationStatusEl.className += ' bg-red-900/50 text-red-400 border border-red-600';
            this.durationStatusEl.textContent = `⚠️ TOO SHORT by ${this._formatTime(shortage)}! Will cause issues.`;
            this.clipDurationDisplayEl.className += ' text-red-400';
        } else if (diff < 2.0) {
            // Slightly too long (< 2s over) - OK, will be trimmed
            this.durationStatusEl.className += ' bg-yellow-900/50 text-yellow-400 border border-yellow-600';
            this.durationStatusEl.textContent = `✓ OK - Will be trimmed to ${this._formatTime(this.beatDuration)}`;
            this.clipDurationDisplayEl.className += ' text-yellow-400';
        } else {
            // Way too long (> 2s over) - Warning
            const excess = diff;
            this.durationStatusEl.className += ' bg-orange-900/50 text-orange-400 border border-orange-600';
            this.durationStatusEl.textContent = `! ${this._formatTime(excess)} too long - first ${this._formatTime(this.beatDuration)} will be used`;
            this.clipDurationDisplayEl.className += ' text-orange-400';
        }
    }

    _formatTime(seconds) {
        return seconds.toFixed(1) + 's';
    }

    _setupSlider() {
        let dragging = null;

        const getTimeFromEvent = (e) => {
            const rect = this.sliderEl.getBoundingClientRect();
            const x = e.clientX - rect.left;
            const percent = Math.max(0, Math.min(1, x / rect.width));
            return percent * this.videoDuration;
        };

        // Click on slider to seek
        this.sliderEl.addEventListener('click', (e) => {
            if (dragging) return;
            const time = getTimeFromEvent(e);
            this.player.seekTo(time);
        });

        // In handle drag
        this.inHandleEl.addEventListener('mousedown', (e) => {
            e.stopPropagation();
            dragging = 'in';
        });

        // Out handle drag
        this.outHandleEl.addEventListener('mousedown', (e) => {
            e.stopPropagation();
            dragging = 'out';
        });

        document.addEventListener('mousemove', (e) => {
            if (!dragging) return;

            const time = getTimeFromEvent(e);

            if (dragging === 'in' && time < this.clipEnd - 0.1) {
                this.clipStart = Math.max(0, time);
            } else if (dragging === 'out' && time > this.clipStart + 0.1) {
                this.clipEnd = Math.min(this.videoDuration, time);
            }

            this._updateUI();
        });

        document.addEventListener('mouseup', () => {
            if (dragging) {
                // Seek to new position after drag
                if (dragging === 'in') {
                    this.player.seekTo(this.clipStart);
                }
                dragging = null;
            }
        });

        // Update playhead during playback
        this.player.onTimeUpdate((time) => {
            if (this.videoDuration > 0) {
                const percent = (time / this.videoDuration) * 100;
                this.playheadEl.style.left = `${percent}%`;
            }
        });
    }

    _setupKeyboard() {
        document.addEventListener('keydown', (e) => {
            // Don't handle if typing in an input
            if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
                return;
            }

            switch (e.key.toLowerCase()) {
                case ' ':
                    e.preventDefault();
                    this.player.togglePlay();
                    break;
                case 'i':
                    e.preventDefault();
                    this.setInPoint();
                    break;
                case 'o':
                    e.preventDefault();
                    this.setOutPoint();
                    break;
                case ',':
                    e.preventDefault();
                    this.nudgeIn(e.shiftKey ? -1 : -0.1);
                    break;
                case '.':
                    e.preventDefault();
                    this.nudgeOut(e.shiftKey ? 1 : 0.1);
                    break;
                case '<':
                    e.preventDefault();
                    this.nudgeIn(-1);
                    break;
                case '>':
                    e.preventDefault();
                    this.nudgeOut(1);
                    break;
                case 'enter':
                    e.preventDefault();
                    this.saveAndNext();
                    break;
                case 'j':
                    e.preventDefault();
                    this.onPrev();
                    break;
                case 'k':
                    e.preventDefault();
                    this.onNext();
                    break;
                case 'arrowleft':
                    e.preventDefault();
                    this.player.seekTo(this.player.getCurrentTime() - 5);
                    break;
                case 'arrowright':
                    e.preventDefault();
                    this.player.seekTo(this.player.getCurrentTime() + 5);
                    break;
                case 'p':
                    e.preventDefault();
                    this.previewClip();
                    break;
            }
        });
    }
}
