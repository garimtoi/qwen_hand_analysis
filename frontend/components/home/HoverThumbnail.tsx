'use client';

import { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { Play } from 'lucide-react';

interface HoverThumbnailProps {
  fileId: string;
  alt: string;
  thumbnailCount?: number;
  cycleInterval?: number;
  className?: string;
  fallbackUrl?: string;
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5001';

/**
 * Netflix-style auto-cycling thumbnail with fade transitions.
 *
 * Features:
 * - Auto-cycles through ALL thumbnails in random order
 * - 10-second interval between transitions
 * - Smooth cross-fade transition effect (500ms)
 * - Falls back to placeholder if no thumbnails available
 * - Shows indicator dots on hover
 *
 * @example
 * <HoverThumbnail
 *   fileId="1422"
 *   alt="WSOP 2024 Main Event"
 *   thumbnailCount={5}
 *   cycleInterval={10000}
 * />
 */
export function HoverThumbnail({
  fileId,
  alt,
  thumbnailCount = 5,
  cycleInterval = 10000, // 10 seconds default
  className = '',
  fallbackUrl,
}: HoverThumbnailProps) {
  const [isHovered, setIsHovered] = useState(false);
  const [currentOrderIndex, setCurrentOrderIndex] = useState(0);
  const [hasError, setHasError] = useState(false);
  const [isTransitioning, setIsTransitioning] = useState(false);
  const [loadedImages, setLoadedImages] = useState<Set<number>>(new Set());
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const transitionTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  // Generate shuffled random order (consistent per fileId)
  const shuffledOrder = useMemo(() => {
    const order = Array.from({ length: thumbnailCount }, (_, i) => i);
    // Fisher-Yates shuffle with seeded random
    const seed = Math.abs(hashCode(fileId));
    let currentSeed = seed;

    const seededRandom = () => {
      currentSeed = (currentSeed * 1103515245 + 12345) & 0x7fffffff;
      return currentSeed / 0x7fffffff;
    };

    for (let i = order.length - 1; i > 0; i--) {
      const j = Math.floor(seededRandom() * (i + 1));
      [order[i], order[j]] = [order[j], order[i]];
    }

    return order;
  }, [fileId, thumbnailCount]);

  // Get actual thumbnail index from shuffled order
  const currentIndex = shuffledOrder[currentOrderIndex];
  const nextOrderIndex = (currentOrderIndex + 1) % thumbnailCount;
  const nextIndex = shuffledOrder[nextOrderIndex];

  // Thumbnail URL generator
  const getThumbnailUrl = useCallback(
    (index: number) => `${API_BASE_URL}/api/thumbnails/${fileId}/${index}`,
    [fileId]
  );

  // Preload image
  const preloadImage = useCallback(
    (index: number) => {
      if (loadedImages.has(index)) return;

      const img = new Image();
      img.src = getThumbnailUrl(index);
      img.onload = () => {
        setLoadedImages((prev) => new Set(prev).add(index));
      };
    },
    [getThumbnailUrl, loadedImages]
  );

  // Start auto-cycling on mount
  useEffect(() => {
    // Preload all thumbnails
    for (let i = 0; i < thumbnailCount; i++) {
      preloadImage(i);
    }

    // Start auto-cycling
    intervalRef.current = setInterval(() => {
      // Start fade transition
      setIsTransitioning(true);

      // After fade out completes, change image
      transitionTimeoutRef.current = setTimeout(() => {
        setCurrentOrderIndex((prev) => (prev + 1) % thumbnailCount);
        setIsTransitioning(false);
      }, 500); // Match CSS transition duration
    }, cycleInterval);

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
      if (transitionTimeoutRef.current) {
        clearTimeout(transitionTimeoutRef.current);
      }
    };
  }, [thumbnailCount, cycleInterval, preloadImage]);

  // Handle image error
  const handleError = () => {
    setHasError(true);
  };

  // Fallback placeholder
  if (hasError && !fallbackUrl) {
    return (
      <div
        className={`w-full h-full flex items-center justify-center bg-gradient-to-br from-gray-800 via-gray-850 to-gray-900 ${className}`}
      >
        <Play className="w-16 h-16 text-gray-600" />
      </div>
    );
  }

  return (
    <div
      className={`relative w-full h-full overflow-hidden ${className}`}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Current thumbnail with fade effect */}
      <img
        src={hasError && fallbackUrl ? fallbackUrl : getThumbnailUrl(currentIndex)}
        alt={alt}
        className={`absolute inset-0 w-full h-full object-cover transition-opacity duration-500 ${
          isTransitioning ? 'opacity-0' : 'opacity-100'
        }`}
        loading="lazy"
        onError={handleError}
      />

      {/* Next thumbnail (preloaded underneath) */}
      <img
        src={getThumbnailUrl(nextIndex)}
        alt={alt}
        className="absolute inset-0 w-full h-full object-cover -z-10"
        loading="lazy"
      />

      {/* Thumbnail index indicator (only on hover) */}
      {isHovered && !hasError && (
        <div className="absolute bottom-2 left-1/2 transform -translate-x-1/2 flex gap-1.5 bg-black/40 px-2 py-1 rounded-full backdrop-blur-sm">
          {shuffledOrder.map((originalIndex, i) => (
            <div
              key={originalIndex}
              className={`w-2 h-2 rounded-full transition-all duration-300 ${
                i === currentOrderIndex
                  ? 'bg-white scale-125 shadow-glow'
                  : 'bg-white/50 hover:bg-white/70'
              }`}
            />
          ))}
        </div>
      )}
    </div>
  );
}

/**
 * Simple string hash function for consistent random index
 */
function hashCode(str: string): number {
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    const char = str.charCodeAt(i);
    hash = (hash << 5) - hash + char;
    hash = hash & hash; // Convert to 32bit integer
  }
  return hash;
}

export default HoverThumbnail;
