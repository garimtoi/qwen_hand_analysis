'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Play, Clock, Users, TrendingUp } from 'lucide-react';

interface VideoCardProps {
  id: string;
  title: string;
  subtitle?: string;
  thumbnail?: string;
  duration?: number;
  handsCount?: number;
  viewCount?: number;
  highlightScore?: number;
  playUrl: string;
  isAllIn?: boolean;
  isShowdown?: boolean;
}

/**
 * Netflix-style video card with hover zoom effect
 *
 * Features:
 * - Scale transform on hover (1.0 -> 1.05)
 * - Smooth transitions (300ms)
 * - Overlay with play button
 * - Duration badge
 * - Metadata display (hands, views, score)
 * - Accessibility (ARIA labels)
 *
 * @example
 * <VideoCard
 *   id="123"
 *   title="WSOP 2024 Main Event"
 *   playUrl="/watch/123"
 *   handsCount={42}
 * />
 */
export function VideoCard({
  id,
  title,
  subtitle,
  thumbnail,
  duration,
  handsCount,
  viewCount,
  highlightScore,
  playUrl,
  isAllIn,
  isShowdown,
}: VideoCardProps) {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <Link
      href={playUrl}
      className="flex-none w-full sm:w-80 group"
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      aria-label={`Play ${title}`}
    >
      <div
        className={`transition-transform duration-300 ${
          isHovered ? 'scale-105' : 'scale-100'
        }`}
      >
        {/* Thumbnail container */}
        <div className="relative aspect-video bg-gray-800 rounded-lg overflow-hidden shadow-lg">
          {thumbnail ? (
            <img
              src={thumbnail}
              alt={title}
              className="w-full h-full object-cover"
              loading="lazy"
            />
          ) : (
            <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-gray-800 via-gray-850 to-gray-900">
              <Play className="w-16 h-16 text-gray-600" />
            </div>
          )}

          {/* Overlay on hover */}
          <div
            className={`absolute inset-0 bg-black/60 transition-opacity duration-300 flex items-center justify-center ${
              isHovered ? 'opacity-100' : 'opacity-0'
            }`}
          >
            <div className="bg-white/90 rounded-full p-4 transform transition-transform duration-300 hover:scale-110">
              <Play className="w-8 h-8 text-black fill-current" />
            </div>
          </div>

          {/* Duration badge */}
          {duration && (
            <div className="absolute bottom-2 right-2 bg-black/90 text-white text-xs px-2 py-1 rounded backdrop-blur-sm">
              <Clock className="w-3 h-3 inline mr-1" />
              {formatDuration(duration)}
            </div>
          )}

          {/* Highlight score badge */}
          {highlightScore !== undefined && highlightScore > 0.7 && (
            <div className="absolute top-2 left-2 bg-yellow-500/90 text-black text-xs font-bold px-2 py-1 rounded backdrop-blur-sm">
              ⭐ {highlightScore.toFixed(2)}
            </div>
          )}

          {/* Tags */}
          {(isAllIn || isShowdown) && (
            <div className="absolute top-2 right-2 flex gap-1">
              {isAllIn && (
                <span className="bg-red-600/90 text-white text-xs px-2 py-1 rounded font-medium">
                  All-In
                </span>
              )}
              {isShowdown && (
                <span className="bg-blue-600/90 text-white text-xs px-2 py-1 rounded font-medium">
                  Showdown
                </span>
              )}
            </div>
          )}
        </div>

        {/* Card info - slides up on hover */}
        <div
          className={`mt-3 transition-all duration-300 ${
            isHovered ? '-translate-y-1' : 'translate-y-0'
          }`}
        >
          <h3
            className={`text-white font-semibold truncate transition-colors ${
              isHovered ? 'text-blue-400' : ''
            }`}
          >
            {title}
          </h3>

          {subtitle && (
            <p className="text-sm text-gray-400 truncate mt-1">{subtitle}</p>
          )}

          {/* Metadata row */}
          <div className="flex items-center gap-3 mt-2 text-xs text-gray-500">
            {handsCount !== undefined && (
              <span className="flex items-center gap-1">
                <Users className="w-3 h-3" />
                {handsCount} hands
              </span>
            )}
            {viewCount !== undefined && viewCount > 0 && (
              <span className="flex items-center gap-1">
                <TrendingUp className="w-3 h-3" />
                {formatViewCount(viewCount)}
              </span>
            )}
          </div>

          {/* Hover detail expansion */}
          {isHovered && (
            <div className="mt-2 text-xs text-gray-400 animate-in fade-in duration-300">
              Click to watch full video
            </div>
          )}
        </div>
      </div>
    </Link>
  );
}

/**
 * Format duration in seconds to human-readable string
 */
function formatDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);

  if (hours > 0) {
    return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }
  return `${minutes}:${secs.toString().padStart(2, '0')}`;
}

/**
 * Format view count for display (1234 -> 1.2K)
 */
function formatViewCount(count: number): string {
  if (count >= 1000000) {
    return `${(count / 1000000).toFixed(1)}M`;
  }
  if (count >= 1000) {
    return `${(count / 1000).toFixed(1)}K`;
  }
  return count.toString();
}

export default VideoCard;
