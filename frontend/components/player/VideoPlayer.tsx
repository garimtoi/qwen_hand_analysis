'use client';

import { useRef, useEffect, useState, useCallback, forwardRef, useImperativeHandle } from 'react';
import videojs from 'video.js';
import Player from 'video.js/dist/types/player';
import 'video.js/dist/video-js.css';
import './video-player.css';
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
  const [isMounted, setIsMounted] = useState(false);

  // Ensure component is mounted on client side
  useEffect(() => {
    setIsMounted(true);
  }, []);

  // Jump to specific time
  const jumpTo = useCallback((seconds: number) => {
    if (playerRef.current && isReady) {
      playerRef.current.currentTime(seconds);
      if (playerRef.current.paused()) {
        // Handle autoplay policy - play() returns a promise
        const playPromise = playerRef.current.play();
        if (playPromise !== undefined) {
          playPromise.catch(() => {
            // Autoplay was prevented - user needs to click play
            console.info('Playback requires user interaction. Click play to start.');
          });
        }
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
    // Wait until mounted and video element is available
    if (!isMounted || !videoRef.current) {
      return;
    }

    console.log('VideoPlayer: Initializing Video.js with URL:', hlsUrl);

    // Determine video type from URL
    const isHLS = hlsUrl.includes('.m3u8') || hlsUrl.includes('x-mpegURL');
    const videoType = isHLS ? 'application/x-mpegURL' : 'video/mp4';

    console.log('VideoPlayer: Video type:', videoType, 'isHLS:', isHLS);

    // Initialize Video.js player with Netflix-style theme
    const player = videojs(videoRef.current, {
      sources: [
        {
          src: hlsUrl,
          type: videoType,
        },
      ],
      controls: true,
      responsive: true,
      fluid: true,
      preload: 'auto',
      autoplay: autoplay ? 'muted' : false,  // Allow autoplay only when muted (browser policy)
      muted: autoplay,  // Start muted if autoplay requested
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
          overrideNative: false,  // Use native HLS on Safari, VHS on others
        },
        nativeAudioTracks: false,
        nativeVideoTracks: false,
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
  }, [hlsUrl, autoplay, isMounted]);

  // Don't render video element until mounted on client
  if (!isMounted) {
    return (
      <div className={`video-player-container ${className}`}>
        <div className="w-full aspect-video bg-black flex items-center justify-center">
          <span className="text-white">Initializing player...</span>
        </div>
      </div>
    );
  }

  return (
    <div className={`video-player-container ${className}`}>
      <div data-vjs-player className="w-full">
        <video
          ref={videoRef}
          className="video-js vjs-big-play-centered vjs-16-9"
          playsInline
        />
      </div>
    </div>
  );
});

VideoPlayer.displayName = 'VideoPlayer';

export default VideoPlayer;
