'use client';

export const dynamic = 'force-dynamic';

import { useQuery } from '@tanstack/react-query';
import { fetchCatalogs, fetchHighlights } from '@/lib/api/ott';
import { HeroBanner } from '@/components/home/HeroBanner';
import { TournamentCarousel } from '@/components/home/TournamentCarousel';
import { ContinueWatchingRow } from '@/components/home/ContinueWatchingRow';
import { RecommendationsRow } from '@/components/home/RecommendationsRow';
import { CatalogVideosRow } from '@/components/home/CatalogVideosRow';
import { Loader2 } from 'lucide-react';

export default function HomePage() {
  const { data: catalogs, isLoading: catalogsLoading } = useQuery({
    queryKey: ['catalogs'],
    queryFn: fetchCatalogs,
  });

  const { data: highlights, isLoading: highlightsLoading } = useQuery({
    queryKey: ['highlights'],
    queryFn: () => fetchHighlights(20, 0.8),
  });

  if (catalogsLoading) {
    return (
      <div className="min-h-screen bg-[#141414] flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-white animate-spin" />
      </div>
    );
  }

  // Get featured content for hero banner
  const featuredHand = highlights?.[0];

  return (
    <div className="min-h-screen bg-[#141414]">
      {/* Hero Banner - Netflix-style with gradient overlay */}
      <HeroBanner featuredHand={featuredHand} />

      {/* Content Rows */}
      <div className="relative -mt-20 z-10">
        {/* Continue Watching - Personalized (shows if user has in-progress videos) */}
        <ContinueWatchingRow limit={10} />

        {/* Recommended For You - Personalized */}
        <RecommendationsRow type="collaborative" limit={12} />

        {/* Top Highlights */}
        {!highlightsLoading && highlights && highlights.length > 0 && (
          <TournamentCarousel
            title="🔥 Top Highlights"
            items={highlights.slice(0, 12)}
            showViewAll={true}
            viewAllUrl="/highlights"
          />
        )}

        {/* Trending Now - Popular content */}
        <RecommendationsRow type="popular" limit={12} />

        {/* Recently Added */}
        <RecommendationsRow type="latest" limit={12} />

        {/* Catalog-based video rows (flat - no tree navigation) */}
        {catalogs && catalogs.length > 0 && (
          <>
            {catalogs.map((catalog) => (
              <CatalogVideosRow key={catalog.id} catalogId={catalog.id} catalogName={catalog.name} />
            ))}
          </>
        )}

        {/* All-In Action */}
        {highlights && highlights.length > 0 && (
          <TournamentCarousel
            title="💥 All-In Action"
            items={highlights.filter((h) => h.is_all_in).slice(0, 12)}
            showViewAll={false}
          />
        )}

        {/* Showdown Moments */}
        {highlights && highlights.length > 0 && (
          <TournamentCarousel
            title="🃏 Epic Showdowns"
            items={highlights.filter((h) => h.is_showdown).slice(0, 12)}
            showViewAll={false}
          />
        )}

        {/* Big Pots */}
        {highlights && highlights.length > 0 && (
          <TournamentCarousel
            title="💰 Big Pots"
            items={highlights
              .filter((h) => h.pot_size_bb && h.pot_size_bb > 50)
              .sort((a, b) => (b.pot_size_bb || 0) - (a.pot_size_bb || 0))
              .slice(0, 12)}
            showViewAll={false}
          />
        )}

        {/* Empty state */}
        {catalogs && catalogs.length === 0 && (
          <div className="text-center py-32 px-8">
            <p className="text-gray-400 text-lg mb-4">아직 등록된 카탈로그가 없습니다.</p>
            <p className="text-gray-500 text-sm">
              관리자에게 문의하여 비디오 카탈로그를 추가하세요.
            </p>
          </div>
        )}

        {/* Bottom spacing */}
        <div className="h-16" />
      </div>
    </div>
  );
}
