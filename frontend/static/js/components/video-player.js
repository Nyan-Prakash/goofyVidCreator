/**
 * YouTube Video Player Wrapper
 * Provides a clean interface for the YouTube IFrame API
 */

class VideoPlayer {
    constructor(containerId) {
        this.containerId = containerId;
        this.player = null;
        this.ready = false;
        this.currentVideoId = null;
        this.onReadyCallback = null;
        this.onTimeUpdateCallback = null;
        this.updateInterval = null;
    }

    /**
     * Initialize the YouTube player
     */
    init() {
        return new Promise((resolve) => {
            // Check if YouTube API is ready
            if (window.YT && window.YT.Player) {
                this._createPlayer(resolve);
            } else {
                // Wait for API to load
                window.onYouTubeIframeAPIReady = () => {
                    this._createPlayer(resolve);
                };
            }
        });
    }

    _createPlayer(resolve) {
        this.player = new YT.Player(this.containerId, {
            height: '100%',
            width: '100%',
            playerVars: {
                autoplay: 0,
                controls: 1,
                modestbranding: 1,
                rel: 0,
                enablejsapi: 1,
                origin: window.location.origin
            },
            events: {
                onReady: () => {
                    this.ready = true;
                    if (this.onReadyCallback) this.onReadyCallback();
                    resolve();
                },
                onStateChange: (event) => this._onStateChange(event)
            }
        });
    }

    _onStateChange(event) {
        // Start/stop time update polling based on playback state
        if (event.data === YT.PlayerState.PLAYING) {
            this._startTimeUpdates();
        } else {
            this._stopTimeUpdates();
        }
    }

    _startTimeUpdates() {
        this._stopTimeUpdates();
        this.updateInterval = setInterval(() => {
            if (this.onTimeUpdateCallback && this.player) {
                const time = this.player.getCurrentTime();
                this.onTimeUpdateCallback(time);
            }
        }, 100);
    }

    _stopTimeUpdates() {
        if (this.updateInterval) {
            clearInterval(this.updateInterval);
            this.updateInterval = null;
        }
    }

    /**
     * Load a video by ID and optionally seek to a start time
     */
    loadVideo(videoId, startTime = 0) {
        if (!this.ready) {
            console.warn('Player not ready');
            return;
        }

        this.currentVideoId = videoId;
        this.player.loadVideoById({
            videoId: videoId,
            startSeconds: startTime
        });
    }

    /**
     * Seek to a specific time
     */
    seekTo(seconds) {
        if (!this.ready) return;
        this.player.seekTo(seconds, true);
    }

    /**
     * Play the video
     */
    play() {
        if (!this.ready) return;
        this.player.playVideo();
    }

    /**
     * Pause the video
     */
    pause() {
        if (!this.ready) return;
        this.player.pauseVideo();
    }

    /**
     * Toggle play/pause
     */
    togglePlay() {
        if (!this.ready) return;
        const state = this.player.getPlayerState();
        if (state === YT.PlayerState.PLAYING) {
            this.pause();
        } else {
            this.play();
        }
    }

    /**
     * Get current playback time
     */
    getCurrentTime() {
        if (!this.ready) return 0;
        return this.player.getCurrentTime();
    }

    /**
     * Get video duration
     */
    getDuration() {
        if (!this.ready) return 0;
        return this.player.getDuration();
    }

    /**
     * Check if playing
     */
    isPlaying() {
        if (!this.ready) return false;
        return this.player.getPlayerState() === YT.PlayerState.PLAYING;
    }

    /**
     * Set callback for ready event
     */
    onReady(callback) {
        this.onReadyCallback = callback;
        if (this.ready) callback();
    }

    /**
     * Set callback for time updates
     */
    onTimeUpdate(callback) {
        this.onTimeUpdateCallback = callback;
    }

    /**
     * Destroy the player
     */
    destroy() {
        this._stopTimeUpdates();
        if (this.player) {
            this.player.destroy();
            this.player = null;
        }
        this.ready = false;
    }
}
