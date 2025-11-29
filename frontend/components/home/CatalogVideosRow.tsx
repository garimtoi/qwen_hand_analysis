'use client';

import { useRef } from 'react';
import { useQuery } from '@tanstack/react-query';
import Link from 'next/link';
import { ChevronLeft, ChevronRight, Play } from 'lucide-react';
import { fetchCatalogFiles } from '@/lib/api/ott';
import { HoverThumbnail } from './HoverThumbnail';

interface CatalogVideosRowProps {
  catalogId: string;
  catalogName: string;
  limit?: number;
}

/**
 * Netflix-style flat video row for a catalog.
 * Directly shows videos without tree navigation (Catalog -> Video).
 */
export function CatalogVideosRow({ catalogId, catalogName, limit = 12 }: CatalogVideosRowProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  const { data, isLoading } = useQuery({
    queryKey: ['catalogFiles', catalogId, limit],
    queryFn: () => fetchCatalogFiles(catalogId, limit),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  const scroll = (direction: 'left' | 'right') => {
    if (scrollRef.current) {
      const scrollAmount = 400;
      scrollRef.current.scrollBy({
        left: direction === 'left' ? -scrollAmount : scrollAmount,
        behavior: 'smooth',
      });
    }
  };

  // Don't render if no files or loading
  if (isLoading || !data || data.files.length === 0) {
    return null;
  }

  return (
    <div className="mb-8 px-8 md:px-16">
      {/* Title */}
      <h2 className="text-xl md:text-2xl font-bold text-white mb-4">{catalogName}</h2>

      {/* Carousel */}
      <div className="relative group">
        {/* Left scroll button */}
        <button
          onClick={() => scroll('left')}
          className="absolute left-0 top-1/2 -translate-y-1/2 z-10 bg-black/60 hover:bg-black/80 text-white p-2 rounded-r opacity-0 group-hover:opacity-100 transition-opacity"
          aria-label="Scroll left"
        >
          <ChevronLeft className="w-6 h-6" />
        </button>

        {/* Videos container */}
        <div
          ref={scrollRef}
          className="flex gap-3 overflow-x-auto scrollbar-hide scroll-smooth pb-2"
          style={{ scrollbarWidth: 'none', msOverflowStyle: 'none' }}
        >
          {data.files.map((file) => (
            <Link
              key={file.id}
              href={`/watch/${file.id}`}
              className="flex-none w-56 md:w-64 group/card"
            >
              <div className="relative aspect-video bg-gray-800 rounded-lg overflow-hidden border border-transparent hover:border-white/30 transition-all">
                {/* Netflix-style auto-cycling thumbnail */}
                <HoverThumbnail
                  fileId={file.id}
                  alt={file.filename}
                  thumbnailCount={5}
                  cycleInterval={10000}
                  className="group-hover/card:scale-105 transition-transform duration-300"
                />

                {/* Overlay on hover */}
                <div className="absolute inset-0 bg-black/50 opacity-0 group-hover/card:opacity-100 transition-opacity flex items-center justify-center">
                  <div className="w-12 h-12 rounded-full bg-white/90 flex items-center justify-center">
                    <Play className="w-6 h-6 text-black fill-current ml-1" />
                  </div>
                </div>

                {/* Duration badge */}
                {file.duration_sec && (
                  <div className="absolute bottom-2 right-2 bg-black/80 text-white text-xs px-2 py-0.5 rounded">
                    {formatDuration(file.duration_sec)}
                  </div>
                )}

                {/* Hands count badge */}
                {file.hands_count > 0 && (
                  <div className="absolute top-2 left-2 bg-red-600/90 text-white text-xs px-2 py-0.5 rounded font-medium">
                    {file.hands_count} hands
                  </div>
                )}
              </div>

              {/* Card info */}
              <div className="mt-2">
                <h3 className="text-white text-sm font-medium truncate group-hover/card:text-gray-200">
                  {file.filename}
                </h3>
                {file.view_count > 0 && (
                  <p className="text-xs text-gray-500 mt-0.5">
                    {file.view_count} views
                  </p>
                )}
              </div>
            </Link>
          ))}
        </div>

        {/* Right scroll button */}
        <button
          onClick={() => scroll('right')}
          className="absolute right-0 top-1/2 -translate-y-1/2 z-10 bg-black/60 hover:bg-black/80 text-white p-2 rounded-l opacity-0 group-hover:opacity-100 transition-opacity"
          aria-label="Scroll right"
        >
          <ChevronRight className="w-6 h-6" />
        </button>
      </div>
    </div>
  );
}

function formatDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);

  if (hours > 0) {
    return `${hours}h ${minutes}m`;
  }
  return `${minutes}m`;
}

export default CatalogVideosRow;
