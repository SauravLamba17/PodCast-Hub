/**
 * Podcast Hub - Global Persistent Audio Player
 */
(function () {
  const STORAGE_KEY = 'podcasthub_player_state';

  class AudioPlayer {
    constructor() {
      this.audio = new Audio();
      this.currentTrack = null;
      this.queue = [];
      this.isPlaying = false;

      // DOM Elements
      this.playerEl = document.getElementById('global-player');
      this.thumbEl = document.getElementById('player-thumb');
      this.titleEl = document.getElementById('player-track-title');
      this.podcastEl = document.getElementById('player-podcast-title');
      this.playPauseBtn = document.getElementById('player-play-pause');
      this.playPauseIcon = document.getElementById('player-play-pause-icon');
      this.prevBtn = document.getElementById('player-prev');
      this.nextBtn = document.getElementById('player-next');
      this.seekBackBtn = document.getElementById('player-seek-back');
      this.seekForwardBtn = document.getElementById('player-seek-forward');
      this.progressBar = document.getElementById('player-progress');
      this.currentTimeEl = document.getElementById('player-current-time');
      this.durationEl = document.getElementById('player-duration');
      this.speedSelect = document.getElementById('player-speed');
      this.volumeSlider = document.getElementById('player-volume');

      this.initEvents();
      this.restoreState();
    }

    initEvents() {
      // Audio element listeners
      this.audio.addEventListener('timeupdate', () => this.onTimeUpdate());
      this.audio.addEventListener('loadedmetadata', () => this.onMetadataLoaded());
      this.audio.addEventListener('ended', () => this.onEnded());
      this.audio.addEventListener('play', () => this.setPlayState(true));
      this.audio.addEventListener('pause', () => this.setPlayState(false));

      // Controls listeners
      if (this.playPauseBtn) {
        this.playPauseBtn.addEventListener('click', () => this.togglePlay());
      }

      if (this.seekBackBtn) {
        this.seekBackBtn.addEventListener('click', () => this.seekBy(-15));
      }

      if (this.seekForwardBtn) {
        this.seekForwardBtn.addEventListener('click', () => this.seekBy(15));
      }

      if (this.progressBar) {
        this.progressBar.addEventListener('input', (e) => {
          if (this.audio.duration) {
            this.audio.currentTime = (e.target.value / 100) * this.audio.duration;
          }
        });
      }

      if (this.speedSelect) {
        this.speedSelect.addEventListener('change', (e) => {
          this.audio.playbackRate = parseFloat(e.target.value);
          this.saveState();
        });
      }

      if (this.volumeSlider) {
        this.volumeSlider.addEventListener('input', (e) => {
          this.audio.volume = parseFloat(e.target.value);
          this.saveState();
        });
      }

      // Intercept clicks on play trigger buttons across pages
      document.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-play-audio]');
        if (btn) {
          e.preventDefault();
          const trackData = {
            id: btn.dataset.episodeId,
            title: btn.dataset.episodeTitle,
            audioUrl: btn.dataset.playAudio,
            podcastTitle: btn.dataset.podcastTitle || '',
            image: btn.dataset.podcastImage || '/static/images/default-podcast.png',
          };
          this.playTrack(trackData);
        }
      });
    }

    playTrack(track, startFrom = 0) {
      if (!track || !track.audioUrl) return;

      const isSameTrack = this.currentTrack && this.currentTrack.audioUrl === track.audioUrl;
      this.currentTrack = track;

      if (!isSameTrack) {
        this.audio.src = track.audioUrl;
        if (startFrom > 0) {
          this.audio.currentTime = startFrom;
        }
      }

      this.titleEl.textContent = track.title || 'Untitled Episode';
      this.podcastEl.textContent = track.podcastTitle || '';
      if (track.image) {
        this.thumbEl.src = track.image;
      }
      this.playerEl.classList.remove('hidden');

      this.audio.play().catch((err) => {
        console.warn('Playback autoplay prevented:', err);
      });

      this.saveState();
      this.updateCardButtons();
    }

    togglePlay() {
      if (!this.currentTrack && !this.audio.src) return;
      if (this.audio.paused) {
        this.audio.play();
      } else {
        this.audio.pause();
      }
    }

    seekBy(seconds) {
      if (!this.audio.duration) return;
      this.audio.currentTime = Math.max(0, Math.min(this.audio.duration, this.audio.currentTime + seconds));
    }

    setPlayState(playing) {
      this.isPlaying = playing;
      if (this.playPauseIcon) {
        this.playPauseIcon.textContent = playing ? '⏸' : '▶';
      }
      this.updateCardButtons();
    }

    updateCardButtons() {
      document.querySelectorAll('[data-play-audio]').forEach((btn) => {
        const url = btn.dataset.playAudio;
        if (this.currentTrack && url === this.currentTrack.audioUrl && this.isPlaying) {
          btn.innerHTML = '<span>⏸</span>';
        } else {
          btn.innerHTML = '<span>▶</span>';
        }
      });
    }

    onMetadataLoaded() {
      if (this.durationEl) {
        this.durationEl.textContent = this.formatTime(this.audio.duration);
      }
    }

    onTimeUpdate() {
      if (!this.audio.duration) return;
      const progress = (this.audio.currentTime / this.audio.duration) * 100;
      if (this.progressBar) {
        this.progressBar.value = progress;
      }
      if (this.currentTimeEl) {
        this.currentTimeEl.textContent = this.formatTime(this.audio.currentTime);
      }
      this.saveState();
    }

    onEnded() {
      this.setPlayState(false);
      if (this.progressBar) this.progressBar.value = 0;
      this.saveState();
    }

    formatTime(seconds) {
      if (isNaN(seconds) || seconds === null) return '0:00';
      const mins = Math.floor(seconds / 60);
      const secs = Math.floor(seconds % 60);
      return `${mins}:${secs < 10 ? '0' : ''}${secs}`;
    }

    saveState() {
      if (!this.currentTrack) return;
      const state = {
        track: this.currentTrack,
        currentTime: this.audio.currentTime,
        playbackRate: this.audio.playbackRate,
        volume: this.audio.volume,
      };
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
      } catch (e) {}
    }

    restoreState() {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return;
        const state = JSON.parse(raw);
        if (state && state.track) {
          this.currentTrack = state.track;
          this.titleEl.textContent = state.track.title || 'Untitled Episode';
          this.podcastEl.textContent = state.track.podcastTitle || '';
          if (state.track.image) {
            this.thumbEl.src = state.track.image;
          }
          this.playerEl.classList.remove('hidden');
          this.audio.src = state.track.audioUrl;
          if (state.currentTime) {
            this.audio.currentTime = state.currentTime;
          }
          if (state.playbackRate && this.speedSelect) {
            this.audio.playbackRate = state.playbackRate;
            this.speedSelect.value = state.playbackRate;
          }
          if (state.volume !== undefined && this.volumeSlider) {
            this.audio.volume = state.volume;
            this.volumeSlider.value = state.volume;
          }
        }
      } catch (e) {}
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    window.podcastPlayer = new AudioPlayer();
  });
})();
