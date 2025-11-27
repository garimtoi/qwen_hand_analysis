'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { Play, Info, Volume2, VolumeX } from 'lucide-react';
import type { VideoFile, HandTimecode } from '@/lib/types/ott';

interface HeroBannerProps {
  featuredVideo?: VideoFile;
  featuredHand?: HandTimecode;
}

/**
 * Netflix-style hero banner with auto-play preview and gradient overlay
 *
 * Features:
 * - Background video preview (muted autoplay)
 * - Gradient overlay for readability
 * - Play/Info action buttons
 * - Mute toggle
 * - Fade-in animation
 *
 * @example
 * <HeroBanner featuredVideo={video} featuredHand={hand} />
 */
export function HeroBanner({ featuredVideo, featuredHand }: HeroBannerProps) {
  const [isMuted, setIsMuted] = useState(true);
  const [isLoaded, setIsLoaded] = useState(false);

  useEffect(() => {
    // Trigger fade-in animation
    setIsLoaded(true);
  }, []);

  // Fallback to default hero if no featured content
  if (!featuredVideo && !featuredHand) {
    return <DefaultHero />;
  }

  const title = featuredHand?.winner
    ? `${featuredHand.winner} - Epic Showdown`
    : featuredVideo?.filename || 'Featured Match';

  const description = featuredHand
    ? `${Math.round(featuredHand.pot_size_bb || 0)} BB pot • ${featuredHand.players.join(', ')}`
    : 'Watch the most exciting poker hands';

  const playUrl = featuredHand
    ? `/watch/${featuredHand.file_id}?hand=${featuredHand.hand_number}`
    : `/watch/${featuredVideo?.id}`;

  return (
    <section className="relative h-[80vh] min-h-[600px] overflow-hidden">
      {/* Background gradient (fallback) */}
      <div className="absolute inset-0 bg-gradient-to-b from-gray-900 via-gray-900/95 to-gray-900" />

      {/* Video background (if available) */}
      {featuredVideo && (
        <div className="absolute inset-0">
          {/* Placeholder for video preview - would need actual video stream */}
          <div className="w-full h-full bg-gradient-to-br from-purple-900/30 via-gray-900 to-blue-900/30" />
        </div>
      )}

      {/* Gradient overlays for text readability */}
      <div className="absolute inset-0 bg-gradient-to-r from-gray-900 via-gray-900/80 to-transparent" />
      <div className="absolute bottom-0 left-0 right-0 h-32 bg-gradient-to-t from-gray-900 to-transparent" />

      {/* Content */}
      <div
        className={`relative h-full flex flex-col justify-end px-8 md:px-16 pb-24 max-w-7xl transition-opacity duration-1000 ${
          isLoaded ? 'opacity-100' : 'opacity-0'
        }`}
      >
        {/* Highlight badge */}
        {featuredHand && featuredHand.highlight_score > 0.8 && (
          <div className="mb-4">
            <span className="inline-flex items-center gap-2 bg-yellow-500/20 text-yellow-400 px-4 py-2 rounded-full text-sm font-semibold border border-yellow-500/30">
              ⭐ Top Highlight - {featuredHand.highlight_score.toFixed(2)}
            </span>
          </div>
        )}

        {/* Title */}
        <h1 className="text-4xl md:text-6xl lg:text-7xl font-bold text-white mb-4 max-w-3xl leading-tight">
          {title}
        </h1>

        {/* Description */}
        <p className="text-lg md:text-xl text-gray-300 mb-6 max-w-2xl">
          {description}
        </p>

        {/* Tags */}
        {featuredHand && (
          <div className="flex flex-wrap gap-2 mb-8">
            {featuredHand.is_all_in && (
              <span className="bg-red-600/80 text-white px-3 py-1 rounded text-sm font-medium">
                All-In
              </span>
            )}
            {featuredHand.is_showdown && (
              <span className="bg-blue-600/80 text-white px-3 py-1 rounded text-sm font-medium">
                Showdown
              </span>
            )}
            {featuredHand.cards_shown && featuredHand.cards_shown.length > 0 && (
              <span className="bg-purple-600/80 text-white px-3 py-1 rounded text-sm font-medium">
                {featuredHand.cards_shown.join(' ')}
              </span>
            )}
          </div>
        )}

        {/* Action buttons */}
        <div className="flex flex-wrap gap-4">
          <Link
            href={playUrl}
            className="flex items-center gap-3 bg-white text-black px-8 py-3 rounded-md font-semibold hover:bg-gray-200 transition-all hover:scale-105 shadow-lg"
          >
            <Play className="w-6 h-6 fill-current" />
            Play
          </Link>

          <Link
            href={`/watch/${featuredVideo?.id || featuredHand?.file_id}`}
            className="flex items-center gap-3 bg-gray-700/80 text-white px-8 py-3 rounded-md font-semibold hover:bg-gray-600 transition-all backdrop-blur-sm"
          >
            <Info className="w-6 h-6" />
            More Info
          </Link>

          {/* Mute toggle (for video preview) */}
          <button
            onClick={() => setIsMuted(!isMuted)}
            className="ml-auto p-3 rounded-full border-2 border-white/50 text-white hover:bg-white/10 transition"
            aria-label={isMuted ? 'Unmute' : 'Mute'}
          >
            {isMuted ? <VolumeX className="w-5 h-5" /> : <Volume2 className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {/* Age rating badge (optional) */}
      <div className="absolute bottom-24 right-8 md:right-16 text-gray-400 text-sm border border-gray-600 px-3 py-1 rounded">
        13+
      </div>
    </section>
  );
}

/**
 * Default hero banner when no featured content is available
 */
function DefaultHero() {
  return (
    <section className="relative h-[70vh] min-h-[500px] bg-gradient-to-b from-gray-900 via-gray-900 to-gray-900">
      <div className="absolute inset-0 bg-gradient-to-r from-black/80 via-black/40 to-transparent" />
      <div className="absolute inset-0 bg-gradient-to-br from-purple-900/20 to-blue-900/20" />

      <div className="relative h-full flex flex-col justify-center px-8 md:px-16 max-w-7xl">
        <h1 className="text-5xl md:text-7xl font-bold text-white mb-4">
          PokerVOD
        </h1>
        <p className="text-xl md:text-2xl text-gray-300 mb-2">
          포커 영상 아카이브 플랫폼
        </p>
        <p className="text-lg text-gray-400 mb-8 max-w-2xl">
          WSOP, 유럽 시리즈 등 주요 토너먼트 영상을 핸드 단위로 탐색하세요
        </p>

        <div className="flex gap-4">
          <Link
            href="/catalogs"
            className="flex items-center gap-2 bg-white text-black px-8 py-3 rounded-md font-semibold hover:bg-gray-200 transition"
          >
            <Play className="w-5 h-5" />
            지금 탐색하기
          </Link>
          <Link
            href="/highlights"
            className="flex items-center gap-2 bg-gray-800/80 text-white px-8 py-3 rounded-md font-semibold hover:bg-gray-700 transition"
          >
            하이라이트
          </Link>
        </div>
      </div>
    </section>
  );
}

export default HeroBanner;
