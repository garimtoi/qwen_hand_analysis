'use client';

export const dynamic = 'force-dynamic';

import { useState } from 'react';
import { useParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { fetchCatalog, fetchCatalogFiles, fetchSubCatalogs, fetchSubCatalogFiles } from '@/lib/api/ott';
import Link from 'next/link';
import { ChevronLeft, Play, Loader2 } from 'lucide-react';
import { HoverThumbnail } from '@/components/home/HoverThumbnail';

function formatDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);

  if (hours > 0) {
    return `${hours}h ${minutes}m`;
  }
  return `${minutes}m`;
}

export default function CatalogPage() {
  const params = useParams();
  const catalogId = params.id as string;
  const [selectedSubCatalog, setSelectedSubCatalog] = useState<string | null>(null);

  const { data: catalog, isLoading: catalogLoading } = useQuery({
    queryKey: ['catalog', catalogId],
    queryFn: () => fetchCatalog(catalogId),
  });

  const { data: subCatalogs, isLoading: subCatalogsLoading } = useQuery({
    queryKey: ['subCatalogs', catalogId],
    queryFn: () => fetchSubCatalogs(catalogId),
  });

  // Fetch files based on selected subcatalog
  const { data: filesData, isLoading: filesLoading } = useQuery({
    queryKey: ['files', catalogId, selectedSubCatalog, 50],
    queryFn: () =>
      selectedSubCatalog
        ? fetchSubCatalogFiles(selectedSubCatalog, 50)
        : fetchCatalogFiles(catalogId, 50),
  });

  if (catalogLoading || subCatalogsLoading) {
    return (
      <div className="min-h-screen bg-[#141414] flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-white animate-spin" />
      </div>
    );
  }

  if (!catalog) {
    return (
      <div className="min-h-screen bg-[#141414] flex items-center justify-center">
        <div className="text-white">Catalog not found</div>
      </div>
    );
  }

  const files = filesData?.files || [];
  const hasSubCatalogs = subCatalogs && subCatalogs.length > 0;

  return (
    <div className="min-h-screen bg-[#141414]">
      {/* Header */}
      <div className="bg-gradient-to-b from-gray-900 to-[#141414] border-b border-gray-800">
        <div className="max-w-7xl mx-auto px-8 py-8">
          <Link
            href="/"
            className="inline-flex items-center gap-2 text-gray-400 hover:text-white transition mb-6"
          >
            <ChevronLeft className="w-4 h-4" />
            홈으로
          </Link>

          <h1 className="text-4xl font-bold text-white mb-2">{catalog.name}</h1>
          {catalog.description && (
            <p className="text-gray-400">{catalog.description}</p>
          )}
          <p className="text-sm text-gray-500 mt-2">
            {filesData?.total || 0} videos
          </p>
        </div>
      </div>

      {/* SubCatalog Tabs */}
      {hasSubCatalogs && (
        <div className="max-w-7xl mx-auto px-8 pt-6">
          <div className="flex gap-2 flex-wrap border-b border-gray-800 pb-4">
            <button
              onClick={() => setSelectedSubCatalog(null)}
              className={`px-4 py-2 rounded-full text-sm font-medium transition-all ${
                selectedSubCatalog === null
                  ? 'bg-white text-black'
                  : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
              }`}
            >
              전체
            </button>
            {subCatalogs.map((sc) => (
              <button
                key={sc.id}
                onClick={() => setSelectedSubCatalog(sc.id)}
                className={`px-4 py-2 rounded-full text-sm font-medium transition-all ${
                  selectedSubCatalog === sc.id
                    ? 'bg-white text-black'
                    : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
                }`}
              >
                {sc.name}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Videos Grid - Netflix Style */}
      <div className="max-w-7xl mx-auto px-8 py-8">
        {filesLoading ? (
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-8 h-8 text-white animate-spin" />
          </div>
        ) : files.length > 0 ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4">
            {files.map((file) => (
              <Link
                key={file.id}
                href={`/watch/${file.id}`}
                className="group"
              >
                <div className="relative aspect-video bg-gray-800 rounded-lg overflow-hidden border border-transparent hover:border-white/30 transition-all">
                  {/* Netflix-style auto-cycling thumbnail */}
                  <HoverThumbnail
                    fileId={file.id}
                    alt={file.filename}
                    thumbnailCount={5}
                    cycleInterval={10000}
                    className="group-hover:scale-105 transition-transform duration-300"
                  />

                  {/* Hover Overlay */}
                  <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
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
                  <h3 className="text-white text-sm font-medium truncate group-hover:text-gray-200">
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
