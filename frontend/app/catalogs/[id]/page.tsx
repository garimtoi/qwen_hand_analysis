'use client';

export const dynamic = 'force-dynamic';

import { useParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { fetchCatalog, fetchTournaments } from '@/lib/api/ott';
import Link from 'next/link';
import { ChevronLeft, Calendar, MapPin } from 'lucide-react';

export default function CatalogPage() {
  const params = useParams();
  const catalogId = params.id as string;

  const { data: catalog, isLoading: catalogLoading } = useQuery({
    queryKey: ['catalog', catalogId],
    queryFn: () => fetchCatalog(catalogId),
  });

  const { data: tournaments, isLoading: tournamentsLoading } = useQuery({
    queryKey: ['tournaments', catalogId],
    queryFn: () => fetchTournaments(catalogId),
  });

  if (catalogLoading || tournamentsLoading) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-white">Loading...</div>
      </div>
    );
  }

  if (!catalog) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-white">Catalog not found</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-900">
      {/* Header */}
      <div className="bg-gray-800 border-b border-gray-700">
        <div className="max-w-7xl mx-auto px-8 py-6">
          <Link
            href="/"
            className="inline-flex items-center gap-2 text-gray-400 hover:text-white transition mb-4"
          >
            <ChevronLeft className="w-4 h-4" />
            홈으로
          </Link>

          <h1 className="text-4xl font-bold text-white mb-2">{catalog.name}</h1>
          {catalog.description && (
            <p className="text-gray-400">{catalog.description}</p>
          )}
          <p className="text-sm text-gray-500 mt-2">
            {tournaments?.length || 0} tournaments
          </p>
        </div>
      </div>

      {/* Tournaments Grid */}
      <div className="max-w-7xl mx-auto px-8 py-8">
        {tournaments && tournaments.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {tournaments.map((tournament) => (
              <Link
                key={tournament.id}
                href={`/tournaments/${tournament.id}`}
                className="group"
              >
                <div className="bg-gray-800 hover:bg-gray-750 rounded-lg p-6 transition-all border border-gray-700 hover:border-gray-600 h-full">
                  <h3 className="text-xl font-bold text-white mb-3 group-hover:text-blue-400 transition">
                    {tournament.name}
                  </h3>

                  <div className="space-y-2 text-sm text-gray-400">
                    {tournament.year && (
                      <div className="flex items-center gap-2">
                        <Calendar className="w-4 h-4" />
                        <span>{tournament.year}</span>
                      </div>
                    )}

                    {tournament.location && (
                      <div className="flex items-center gap-2">
                        <MapPin className="w-4 h-4" />
                        <span>{tournament.location}</span>
                      </div>
                    )}

                    <div className="pt-2 border-t border-gray-700 mt-4">
                      <span className="text-gray-500">
                        {tournament.event_count} events
                      </span>
                    </div>
                  </div>

                  <div className="mt-4 text-blue-400 group-hover:translate-x-1 transition-transform inline-block">
                    →
                  </div>
                </div>
              </Link>
            ))}
          </div>
        ) : (
          <div className="text-center py-16">
            <p className="text-gray-400 text-lg">
              토너먼트가 없습니다.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
