'use client';

export const dynamic = 'force-dynamic';

import { useParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { fetchTournament, fetchEvents } from '@/lib/api/ott';
import Link from 'next/link';
import { ChevronLeft, Calendar, MapPin, Film, Play } from 'lucide-react';

export default function TournamentPage() {
  const params = useParams();
  const tournamentId = params.id as string;

  const { data: tournament, isLoading: tournamentLoading } = useQuery({
    queryKey: ['tournament', tournamentId],
    queryFn: () => fetchTournament(tournamentId),
  });

  const { data: events, isLoading: eventsLoading } = useQuery({
    queryKey: ['events', tournamentId],
    queryFn: () => fetchEvents(tournamentId),
  });

  if (tournamentLoading || eventsLoading) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-white">Loading...</div>
      </div>
    );
  }

  if (!tournament) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-white">Tournament not found</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-900">
      {/* Header */}
      <div className="bg-gray-800 border-b border-gray-700">
        <div className="max-w-7xl mx-auto px-8 py-6">
          <Link
            href={`/catalogs/${tournament.catalog_id}`}
            className="inline-flex items-center gap-2 text-gray-400 hover:text-white transition mb-4"
          >
            <ChevronLeft className="w-4 h-4" />
            카탈로그로
          </Link>

          <h1 className="text-4xl font-bold text-white mb-2">{tournament.name}</h1>

          <div className="flex gap-4 text-sm text-gray-400 mt-2">
            {tournament.year && (
              <span className="flex items-center gap-1">
                <Calendar className="w-4 h-4" />
                {tournament.year}
              </span>
            )}
            {tournament.location && (
              <span className="flex items-center gap-1">
                <MapPin className="w-4 h-4" />
                {tournament.location}
              </span>
            )}
          </div>

          <p className="text-sm text-gray-500 mt-2">
            {events?.length || 0} events
          </p>
        </div>
      </div>

      {/* Events List */}
      <div className="max-w-7xl mx-auto px-8 py-8">
        {events && events.length > 0 ? (
          <div className="space-y-4">
            {events.map((event) => (
              <Link
                key={event.id}
                href={`/events/${event.id}`}
                className="group block"
              >
                <div className="bg-gray-800 hover:bg-gray-750 rounded-lg p-6 transition-all border border-gray-700 hover:border-gray-600">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 bg-blue-600/20 rounded-lg flex items-center justify-center">
                        <Film className="w-6 h-6 text-blue-400" />
                      </div>

                      <div>
                        <h3 className="text-xl font-bold text-white group-hover:text-blue-400 transition">
                          {event.name}
                        </h3>

                        <div className="flex gap-4 text-sm text-gray-400 mt-1">
                          {event.day && <span>Day {event.day}</span>}
                          {event.session && <span>{event.session}</span>}
                          <span>{event.file_count} videos</span>
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 text-blue-400 group-hover:translate-x-1 transition-transform">
                      <Play className="w-5 h-5" />
                      <span>Watch</span>
                    </div>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        ) : (
          <div className="text-center py-16">
            <p className="text-gray-400 text-lg">
              이벤트가 없습니다.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
