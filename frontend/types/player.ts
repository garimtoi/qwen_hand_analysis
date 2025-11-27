// Player-specific types for Video.js components

import type { HandTimecode } from '@/lib/types/ott';

export interface VideoPlayerOptions {
  autoplay?: boolean;
  muted?: boolean;
  controls?: boolean;
  responsive?: boolean;
  fluid?: boolean;
  playbackRates?: number[];
  preload?: 'auto' | 'metadata' | 'none';
}

export interface HandMarkerStyle {
  color: string;
  label?: string;
  priority: 'high' | 'medium' | 'low';
}

export interface TimelineMarker {
  time: number;
  duration: number;
  style: HandMarkerStyle;
  hand: HandTimecode;
}

export interface PlayerState {
  currentTime: number;
  duration: number;
  isPlaying: boolean;
  volume: number;
  playbackRate: number;
  isFullscreen: boolean;
}

export interface HandAction {
  player: string;
  action: string;
  amount?: number;
  timestamp?: number;
}

export interface HandDetailInfo extends HandTimecode {
  actions?: HandAction[];
  potProgression?: number[];
  street?: string;
}
