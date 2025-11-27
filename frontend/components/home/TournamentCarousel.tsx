'use client';

import { useRef, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { VideoCard } from './VideoCard';
import type { VideoFile, HandTimecode } from '@/lib/types/ott';

interface TournamentCarouselProps {
  title: string;
  items: VideoFile[] | HandTimecode[];
  showViewAll?: boolean;
  viewAllUrl?: string;
}

/**
 * Netflix-style horizontal carousel for tournament videos
 *
 * Features:
 * - Smooth horizontal scrolling
 * - Arrow navigation (visible on hover)
 * - Responsive card width
 * - Hide scrollbar (custom CSS)
 * - View all link
 *
 * @example
 * <TournamentCarousel
 *   title="WSOP 2024"
 *   items={videos}
 *   viewAllUrl="/catalogs/wsop-2024"
 * />
 */
export function TournamentCarousel({
  title,
  items,
  showViewAll = true,
  viewAllUrl,
}: TournamentCarouselProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const [canScrollLeft, setCanScrollLeft] = useState(false);
  const [canScrollRight, setCanScrollRight] = useState(true);

  const scroll = (direction: 'left' | 'right') => {
    if (!scrollRef.current) return;

    const scrollAmount = 400; // Scroll by ~1.5 cards
    const newScrollLeft =
      direction === 'left'
        ? scrollRef.current.scrollLeft - scrollAmount
        : scrollRef.current.scrollLeft + scrollAmount;

    scrollRef.current.scrollTo({
      left: newScrollLeft,
      behavior: 'smooth',
    });
  };

  const handleScroll = () => {
    if (!scrollRef.current) return;

    const { scrollLeft, scrollWidth, clientWidth } = scrollRef.current;
    setCanScrollLeft(scrollLeft > 0);
    setCanScrollRight(scrollLeft < scrollWidth - clientWidth - 10);
  };

  if (!items || items.length === 0) return null;

  return (
    <div className="mb-12">
      {/* Header */}
      <div className="flex items-center justify-between mb-4 px-8 md:px-16">
        <h2 className="text-2xl md:text-3xl font-bold text-white">{title}</h2>
        {showViewAll && viewAllUrl && (
          <a
            href={viewAllUrl}
            className="text-sm md:text-base text-gray-400 hover:text-white transition-colors"
          >
            전체 보기 →
          </a>
        )}
      </div>

      {/* Carousel */}
      <div className="relative group">
        {/* Left scroll button */}
        {canScrollLeft && (
          <button
            onClick={() => scroll('left')}
            className="absolute left-0 top-1/2 -translate-y-1/2 z-20 bg-black/80 hover:bg-black text-white p-3 rounded-r-lg opacity-0 group-hover:opacity-100 transition-opacity shadow-xl ml-2"
            aria-label="Scroll left"
          >
            <ChevronLeft className="w-6 h-6" />
          </button>
        )}

        {/* Cards container */}
        <div
          ref={scrollRef}
          onScroll={handleScroll}
          className="flex gap-4 overflow-x-auto scrollbar-hide scroll-smooth px-8 md:px-16"
          style={{
            scrollbarWidth: 'none',
            msOverflowStyle: 'none',
          }}
        >
          {items.map((item) => {
            // Type guard: check if it's a VideoFile or HandTimecode
            if ('nas_path' in item) {
              // VideoFile
              return (
                <VideoCard
                  key={item.id}
                  id={item.id}
                  title={item.filename}
                  subtitle={`${item.hands_count} hands`}
                  duration={item.duration_sec}
                  handsCount={item.hands_count}
                  viewCount={item.view_count}
                  playUrl={`/watch/${item.id}`}
                />
              );
            } else {
              // HandTimecode
              return (
                <VideoCard
                  key={item.id}
                  id={item.id.toString()}
                  title={item.winner ? `${item.winner} wins` : `Hand #${item.hand_number}`}
                  subtitle={`${Math.round(item.pot_size_bb || 0)} BB pot`}
                  duration={item.end_sec - item.start_sec}
                  highlightScore={item.highlight_score}
                  playUrl={`/watch/${item.file_id}?hand=${item.hand_number}`}
                  isAllIn={item.is_all_in}
                  isShowdown={item.is_showdown}
                />
              );
            }
          })}
        </div>

        {/* Right scroll button */}
        {canScrollRight && (
          <button
            onClick={() => scroll('right')}
            className="absolute right-0 top-1/2 -translate-y-1/2 z-20 bg-black/80 hover:bg-black text-white p-3 rounded-l-lg opacity-0 group-hover:opacity-100 transition-opacity shadow-xl mr-2"
            aria-label="Scroll right"
          >
            <ChevronRight className="w-6 h-6" />
          </button>
        )}
      </div>

      {/* Custom scrollbar hide CSS */}
      <style jsx>{`
        .scrollbar-hide::-webkit-scrollbar {
          display: none;
        }
      `}</style>
    </div>
  );
}

export default TournamentCarousel;
