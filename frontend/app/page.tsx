'use client';

export const dynamic = 'force-dynamic';

import { useQuery } from '@tanstack/react-query';
import { fetchCatalogs, fetchHighlights, fetchTournaments } from '@/lib/api/ott';
import { HeroBanner } from '@/components/home/HeroBanner';
import { TournamentCarousel } from '@/components/home/TournamentCarousel';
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

  // Fetch featured tournament data (e.g., first catalog's tournaments)
  const featuredCatalogId = catalogs?.[0]?.id;
  const { data: featuredTournaments } = useQuery({
    queryKey: ['tournaments', featuredCatalogId],
    queryFn: () => fetchTournaments(featuredCatalogId!),
    enabled: !!featuredCatalogId,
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
      <div className="relative -mt-32 z-10">
        {/* Top Highlights */}
        {!highlightsLoading && highlights && highlights.length > 0 && (
          <TournamentCarousel
            title="🔥 Top Highlights"
            items={highlights.slice(0, 12)}
            showViewAll={true}
            viewAllUrl="/highlights"
          />
        )}

        {/* Tournament-based carousels */}
        {catalogs && catalogs.length > 0 && (
          <>
            {catalogs.map((catalog) => (
              <CatalogSection key={catalog.id} catalogId={catalog.id} catalogName={catalog.name} />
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

/**
 * Catalog section component - fetches and displays catalog's videos
 */
function CatalogSection({ catalogId, catalogName }: { catalogId: string; catalogName: string }) {
  const { data: tournaments } = useQuery({
    queryKey: ['tournaments', catalogId],
    queryFn: () => fetchTournaments(catalogId),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  // For now, we'll show tournaments as placeholder
  // In production, you'd fetch files for each tournament
  if (!tournaments || tournaments.length === 0) return null;

  return (
    <div className="mb-8">
      <div className="px-8 md:px-16 mb-4">
        <h2 className="text-2xl md:text-3xl font-bold text-white mb-2">{catalogName}</h2>
        <p className="text-sm text-gray-400">{tournaments.length} tournaments available</p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4 px-8 md:px-16">
        {tournaments.slice(0, 6).map((tournament) => (
          <a
            key={tournament.id}
            href={`/catalogs/${catalogId}?tournament=${tournament.id}`}
            className="group"
          >
            <div className="aspect-video bg-gradient-to-br from-gray-800 to-gray-900 rounded-lg overflow-hidden border border-gray-700 hover:border-gray-500 transition-all hover:scale-105">
              <div className="w-full h-full flex flex-col items-center justify-center p-4 text-center">
                <p className="text-white font-semibold text-sm mb-1 line-clamp-2">
                  {tournament.name}
                </p>
                {tournament.year && (
                  <p className="text-gray-400 text-xs">{tournament.year}</p>
                )}
                {tournament.event_count > 0 && (
                  <p className="text-gray-500 text-xs mt-2">{tournament.event_count} events</p>
                )}
              </div>
            </div>
          </a>
        ))}
      </div>
    </div>
  );
}
