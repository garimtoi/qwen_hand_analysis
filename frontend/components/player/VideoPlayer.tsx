'use client';

import { useRef, useEffect, useState, useCallback, forwardRef, useImperativeHandle } from 'react';
import videojs from 'video.js';
import Player from 'video.js/dist/types/player';
import 'video.js/dist/video-js.css';
import type { HandTimecode } from '@/lib/types/ott';

interface VideoPlayerProps {
  hlsUrl: string;
  hands?: HandTimecode[];
  onTimeUpdate?: (currentTime: number) => void;
  onHandChange?: (hand: HandTimecode | null) => void;
  autoplay?: boolean;
  className?: string;
}

export interface VideoPlayerHandle {
  jumpTo: (seconds: number) => void;
  jumpToHand: (hand: HandTimecode) => void;
}

export const VideoPlayer = forwardRef<VideoPlayerHandle, VideoPlayerProps>(({
  hlsUrl,
  hands = [],
  onTimeUpdate,
  onHandChange,
  autoplay = false,
  className = '',
}, ref) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const playerRef = useRef<Player | null>(null);
  const [currentHand, setCurrentHand] = useState<HandTimecode | null>(null);
  const [isReady, setIsReady] = useState(false);

  // Jump to specific time
  const jumpTo = useCallback((seconds: number) => {
    if (playerRef.current && isReady) {
      playerRef.current.currentTime(seconds);
      if (playerRef.current.paused()) {
        playerRef.current.play();
      }
    }
  }, [isReady]);

  // Jump to specific hand
  const jumpToHand = useCallback((hand: HandTimecode) => {
    jumpTo(hand.start_sec);
  }, [jumpTo]);

  // Expose methods via ref
  useImperativeHandle(ref, () => ({
    jumpTo,
    jumpToHand,
  }), [jumpTo, jumpToHand]);

  useEffect(() => {
    if (!videoRef.current) return;

    // Initialize Video.js player with Netflix-style theme
    const player = videojs(videoRef.current, {
      sources: [
        {
          src: hlsUrl,
          type: 'application/x-mpegURL',
        },
      ],
      controls: true,
      responsive: true,
      fluid: true,
      preload: 'auto',
      autoplay,
      playbackRates: [0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2],
      controlBar: {
        children: [
          'playToggle',
          'volumePanel',
          'currentTimeDisplay',
          'timeDivider',
          'durationDisplay',
          'progressControl',
          'remainingTimeDisplay',
          'playbackRateMenuButton',
          'qualitySelector',
          'fullscreenToggle',
        ],
      },
      html5: {
        vhs: {
          enableLowInitialPlaylist: true,
          smoothQualityChange: true,
          overrideNative: true,
        },
      },
    });

    playerRef.current = player;

    // Apply Netflix dark theme styles
    player.addClass('vjs-matrix');

    player.ready(() => {
      setIsReady(true);
      console.log('Video.js player ready');
    });

    // Time update listener
    player.on('timeupdate', () => {
      const time = player.currentTime();
      if (time !== undefined) {
        onTimeUpdate?.(time);

        // Find current hand
        const hand = hands.find(
          (h) => time >= h.start_sec && time <= h.end_sec
        );

        if (hand?.id !== currentHand?.id) {
          setCurrentHand(hand || null);
          onHandChange?.(hand || null);
        }
      }
    });

    // Keyboard shortcuts
    const handleKeyPress = (e: KeyboardEvent) => {
      if (!player || !isReady) return;

      // Don't trigger if user is typing in an input
      if ((e.target as HTMLElement).tagName === 'INPUT' ||
          (e.target as HTMLElement).tagName === 'TEXTAREA') {
        return;
      }

      switch (e.key) {
        case ' ':
        case 'k':
          e.preventDefault();
          if (player.paused()) {
            player.play();
          } else {
            player.pause();
          }
          break;
        case 'ArrowLeft':
          e.preventDefault();
          {
            const currentTime = player.currentTime();
            if (currentTime !== undefined) {
              player.currentTime(Math.max(0, currentTime - 5));
            }
          }
          break;
        case 'ArrowRight':
          e.preventDefault();
          {
            const duration = player.duration();
            const currentTime = player.currentTime();
            if (duration !== undefined && currentTime !== undefined) {
              player.currentTime(Math.min(duration, currentTime + 5));
            }
          }
          break;
        case 'ArrowUp':
          e.preventDefault();
          {
            const volume = player.volume();
            if (volume !== undefined) {
              player.volume(Math.min(1, volume + 0.1));
            }
          }
          break;
        case 'ArrowDown':
          e.preventDefault();
          {
            const volume = player.volume();
            if (volume !== undefined) {
              player.volume(Math.max(0, volume - 0.1));
            }
          }
          break;
        case 'f':
          e.preventDefault();
          if (player.isFullscreen()) {
            player.exitFullscreen();
          } else {
            player.requestFullscreen();
          }
          break;
        case 'm':
          e.preventDefault();
          player.muted(!player.muted());
          break;
        case 'j':
          e.preventDefault();
          {
            const currentTime = player.currentTime();
            if (currentTime !== undefined) {
              player.currentTime(Math.max(0, currentTime - 10));
            }
          }
          break;
        case 'l':
          e.preventDefault();
          {
            const duration = player.duration();
            const currentTime = player.currentTime();
            if (duration !== undefined && currentTime !== undefined) {
              player.currentTime(Math.min(duration, currentTime + 10));
            }
          }
          break;
        case ',':
          e.preventDefault();
          if (player.paused()) {
            const currentTime = player.currentTime();
            if (currentTime !== undefined) {
              player.currentTime(Math.max(0, currentTime - 1/30)); // Frame back
            }
          }
          break;
        case '.':
          e.preventDefault();
          if (player.paused()) {
            const duration = player.duration();
            const currentTime = player.currentTime();
            if (duration !== undefined && currentTime !== undefined) {
              player.currentTime(Math.min(duration, currentTime + 1/30)); // Frame forward
            }
          }
          break;
        case '0':
        case 'Home':
          e.preventDefault();
          player.currentTime(0);
          break;
        case 'End':
          e.preventDefault();
          {
            const duration = player.duration();
            if (duration !== undefined) {
              player.currentTime(duration);
            }
          }
          break;
      }
    };

    window.addEventListener('keydown', handleKeyPress);

    // Error handling
    player.on('error', () => {
      const error = player.error();
      console.error('Video.js error:', error);
    });

    // Cleanup
    return () => {
      window.removeEventListener('keydown', handleKeyPress);
      if (playerRef.current) {
        playerRef.current.dispose();
        playerRef.current = null;
      }
    };
  }, [hlsUrl, autoplay]);

  return (
    <div className={`video-player-container ${className}`}>
      <div data-vjs-player className="w-full">
        <video
          ref={videoRef}
          className="video-js vjs-big-play-centered vjs-16-9"
          playsInline
        />
      </div>

      {/* Keyboard shortcuts overlay (hidden by default) */}
      <style jsx global>{`
        /* Netflix-style dark theme for Video.js */
        .video-js.vjs-matrix {
          background-color: #000;
        }

        .video-js.vjs-matrix .vjs-control-bar {
          background: linear-gradient(to top, rgba(0,0,0,0.9) 0%, rgba(0,0,0,0.7) 50%, transparent 100%);
          height: 4em;
        }

        .video-js.vjs-matrix .vjs-big-play-button {
          background-color: rgba(229, 9, 20, 0.9);
          border: none;
          border-radius: 50%;
          width: 4em;
          height: 4em;
          line-height: 4em;
          transition: all 0.2s;
        }

        .video-js.vjs-matrix .vjs-big-play-button:hover {
          background-color: rgba(229, 9, 20, 1);
          transform: scale(1.1);
        }

        .video-js.vjs-matrix .vjs-progress-control .vjs-progress-holder {
          height: 4px;
          margin: 0;
        }

        .video-js.vjs-matrix .vjs-progress-control:hover .vjs-progress-holder {
          height: 8px;
        }

        .video-js.vjs-matrix .vjs-play-progress {
          background-color: #e50914;
        }

        .video-js.vjs-matrix .vjs-load-progress {
          background: rgba(255, 255, 255, 0.2);
        }

        .video-js.vjs-matrix .vjs-slider {
          background-color: rgba(255, 255, 255, 0.3);
        }

        .video-js.vjs-matrix .vjs-volume-level {
          background-color: #e50914;
        }

        .video-js.vjs-matrix .vjs-control:focus,
        .video-js.vjs-matrix .vjs-control:hover {
          color: #fff;
          text-shadow: 0 0 1em rgba(255, 255, 255, 1);
        }

        .video-js.vjs-matrix .vjs-menu-button-popup .vjs-menu {
          background-color: rgba(0, 0, 0, 0.95);
          border: 1px solid rgba(255, 255, 255, 0.1);
        }

        .video-js.vjs-matrix .vjs-menu-button-popup .vjs-menu .vjs-menu-content {
          background-color: transparent;
        }

        .video-js.vjs-matrix .vjs-menu li.vjs-selected {
          background-color: rgba(229, 9, 20, 0.8);
        }

        .video-js.vjs-matrix .vjs-menu li:focus,
        .video-js.vjs-matrix .vjs-menu li:hover {
          background-color: rgba(229, 9, 20, 0.5);
        }

        /* Loading spinner */
        .video-js.vjs-matrix .vjs-loading-spinner {
          border-color: rgba(229, 9, 20, 0.8);
        }

        /* Error display */
        .video-js.vjs-matrix .vjs-error-display {
          background: linear-gradient(135deg, rgba(20, 20, 20, 0.95) 0%, rgba(40, 40, 40, 0.95) 100%);
        }

        /* Time tooltip */
        .video-js.vjs-matrix .vjs-time-tooltip {
          background-color: rgba(0, 0, 0, 0.9);
          color: #fff;
          border: 1px solid rgba(255, 255, 255, 0.2);
        }

        /* Responsive adjustments */
        @media (max-width: 768px) {
          .video-js.vjs-matrix .vjs-control-bar {
            font-size: 100%;
          }

          .video-js.vjs-matrix .vjs-big-play-button {
            width: 3em;
            height: 3em;
            line-height: 3em;
          }
        }
      `}</style>
    </div>
  );
});

VideoPlayer.displayName = 'VideoPlayer';

export default VideoPlayer;
