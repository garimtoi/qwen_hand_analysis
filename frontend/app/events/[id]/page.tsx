'use client';

export const dynamic = 'force-dynamic';

import { useParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { fetchEvent, fetchFiles } from '@/lib/api/ott';
import Link from 'next/link';
import { ChevronLeft, Film, Play, Clock, HardDrive } from 'lucide-react';

function formatDuration(seconds: number | null): string {
  if (!seconds) return '--:--';
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

function formatFileSize(bytes: number | null): string {
  if (!bytes) return '--';
  const gb = bytes / (1024 * 1024 * 1024);
  if (gb >= 1) return `${gb.toFixed(2)} GB`;
  const mb = bytes / (1024 * 1024);
  return `${mb.toFixed(1)} MB`;
}

export default function EventPage() {
  const params = useParams();
  const eventId = params.id as string;

  const { data: event, isLoading: eventLoading } = useQuery({
    queryKey: ['event', eventId],
    queryFn: () => fetchEvent(eventId),
  });

  const { data: files, isLoading: filesLoading } = useQuery({
    queryKey: ['files', eventId],
    queryFn: () => fetchFiles(eventId),
  });

  if (eventLoading || filesLoading) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-white">Loading...</div>
      </div>
    );
  }

  if (!event) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-white">Event not found</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-900">
      {/* Header */}
      <div className="bg-gray-800 border-b border-gray-700">
        <div className="max-w-7xl mx-auto px-8 py-6">
          <Link
            href={`/tournaments/${event.tournament_id}`}
            className="inline-flex items-center gap-2 text-gray-400 hover:text-white transition mb-4"
          >
            <ChevronLeft className="w-4 h-4" />
            토너먼트로
          </Link>

          <h1 className="text-4xl font-bold text-white mb-2">{event.name}</h1>

          <div className="flex gap-4 text-sm text-gray-400 mt-2">
            {event.day && <span>Day {event.day}</span>}
            {event.session && <span>{event.session}</span>}
          </div>

          <p className="text-sm text-gray-500 mt-2">
            {files?.length || 0} videos
          </p>
        </div>
      </div>

      {/* Files Grid */}
      <div className="max-w-7xl mx-auto px-8 py-8">
        {files && files.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {files.map((file) => (
              <Link
                key={file.id}
                href={`/watch/${file.id}`}
                className="group"
              >
                <div className="bg-gray-800 hover:bg-gray-750 rounded-lg overflow-hidden transition-all border border-gray-700 hover:border-gray-600">
                  {/* Thumbnail placeholder */}
                  <div className="relative aspect-video bg-gray-700 flex items-center justify-center">
                    <Film className="w-12 h-12 text-gray-500" />

                    {/* Play overlay */}
                    <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                      <div className="w-16 h-16 bg-white/20 rounded-full flex items-center justify-center backdrop-blur-sm">
                        <Play className="w-8 h-8 text-white fill-white" />
                      </div>
                    </div>

                    {/* Duration badge */}
                    {file.duration_sec && (
                      <div className="absolute bottom-2 right-2 bg-black/80 text-white text-xs px-2 py-1 rounded">
                        {formatDuration(file.duration_sec)}
                      </div>
                    )}
                  </div>

                  {/* Info */}
                  <div className="p-4">
                    <h3 className="text-white font-medium truncate group-hover:text-blue-400 transition">
                      {file.filename}
                    </h3>

                    <div className="flex items-center gap-4 mt-2 text-sm text-gray-400">
                      {file.resolution && (
                        <span>{file.resolution}</span>
                      )}
                      {file.size_bytes && (
                        <span className="flex items-center gap-1">
                          <HardDrive className="w-3 h-3" />
                          {formatFileSize(file.size_bytes)}
                        </span>
                      )}
                    </div>

                    {file.hands_count !== undefined && file.hands_count > 0 && (
                      <div className="mt-2">
                        <span className="text-xs bg-blue-600/20 text-blue-400 px-2 py-1 rounded">
                          {file.hands_count} hands
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              </Link>
            ))}
          </div>
        ) : (
          <div className="text-center py-16">
            <p className="text-gray-400 text-lg">
              비디오가 없습니다.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
