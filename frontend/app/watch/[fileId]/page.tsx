'use client';

export const dynamic = 'force-dynamic';

import { useParams, useSearchParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { fetchFile, fetchStreamInfo, fetchFileHands } from '@/lib/api/ott';
import { useState, useEffect, Suspense, useRef } from 'react';
import dynamicImport from 'next/dynamic';
import { ChevronLeft, Loader2, Info } from 'lucide-react';
import Link from 'next/link';
import type { HandTimecode } from '@/lib/types/ott';
import type { VideoPlayerHandle } from '@/components/player/VideoPlayer';

// Dynamic import to avoid SSR issues with Video.js
const VideoPlayer = dynamicImport(
  () => import('@/components/player/VideoPlayer').then((mod) => mod.VideoPlayer),
  { ssr: false }
);

const HandTimeline = dynamicImport(
  () => import('@/components/player/HandTimeline').then((mod) => mod.HandTimeline),
  { ssr: false }
);

const HandInfoPanel = dynamicImport(
  () => import('@/components/player/HandInfoPanel').then((mod) => mod.HandInfoPanel),
  { ssr: false }
);

function WatchPageContent() {
  const params = useParams();
  const searchParams = useSearchParams();
  const fileId = params.fileId as string;
  const handNumber = searchParams.get('hand');

  const [currentTime, setCurrentTime] = useState(0);
  const [currentHand, setCurrentHand] = useState<HandTimecode | null>(null);
  const [showInfoPanel, setShowInfoPanel] = useState(true);
  const videoPlayerRef = useRef<VideoPlayerHandle>(null);

  const { data: file, isLoading: fileLoading } = useQuery({
    queryKey: ['file', fileId],
    queryFn: () => fetchFile(fileId),
  });

  const { data: streamInfo, isLoading: streamLoading } = useQuery({
    queryKey: ['stream', fileId],
    queryFn: () => fetchStreamInfo(fileId),
    enabled: !!file,
  });

  const { data: hands, isLoading: handsLoading } = useQuery({
    queryKey: ['hands', fileId],
    queryFn: () => fetchFileHands(fileId),
    enabled: !!file,
  });

  // Auto-select hand from URL
  useEffect(() => {
    if (hands && handNumber) {
      const hand = hands.find((h) => h.hand_number === parseInt(handNumber));
      if (hand) {
        setCurrentHand(hand);
        // Jump to hand when video player is ready
        setTimeout(() => {
          if (videoPlayerRef.current?.jumpToHand) {
            videoPlayerRef.current.jumpToHand(hand);
          }
        }, 1000);
      }
    }
  }, [hands, handNumber]);

  // Handle hand click from timeline
  const handleHandClick = (hand: HandTimecode) => {
    setCurrentHand(hand);
    if (videoPlayerRef.current?.jumpToHand) {
      videoPlayerRef.current.jumpToHand(hand);
    }
  };

  if (fileLoading || streamLoading) {
    return (
      <div className="min-h-screen bg-[#141414] flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-white animate-spin" />
      </div>
    );
  }

  if (!file || !streamInfo) {
    return (
      <div className="min-h-screen bg-[#141414] flex items-center justify-center">
        <div className="text-center">
          <p className="text-white text-xl mb-2">Video not found</p>
          <Link href="/" className="text-gray-400 hover:text-white transition">
            Go back home
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#141414]">
      {/* Header */}
      <div className="bg-[#0a0a0a] border-b border-gray-900">
        <div className="max-w-screen-2xl mx-auto px-8 py-4">
          <div className="flex items-center justify-between">
            <Link
              href="/"
              className="inline-flex items-center gap-2 text-gray-400 hover:text-white transition"
            >
              <ChevronLeft className="w-5 h-5" />
              <span className="font-medium">Back to Browse</span>
            </Link>

            <button
              onClick={() => setShowInfoPanel(!showInfoPanel)}
              className="inline-flex items-center gap-2 px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg transition"
            >
              <Info className="w-4 h-4" />
              {showInfoPanel ? 'Hide' : 'Show'} Hand Info
            </button>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-screen-2xl mx-auto px-8 py-6">
        <div className={`grid gap-6 ${showInfoPanel ? 'grid-cols-1 lg:grid-cols-3' : 'grid-cols-1'}`}>
          {/* Video Player Section */}
          <div className={showInfoPanel ? 'lg:col-span-2' : 'lg:col-span-1 max-w-screen-xl mx-auto w-full'}>
            {/* Video Player */}
            <div className="bg-black rounded-lg overflow-hidden shadow-2xl">
              <VideoPlayer
                ref={videoPlayerRef}
                hlsUrl={streamInfo.hls_url}
                hands={hands || []}
                onTimeUpdate={setCurrentTime}
                onHandChange={setCurrentHand}
              />
            </div>

            {/* Hand Timeline */}
            {hands && hands.length > 0 && (
              <HandTimeline
                hands={hands}
                duration={streamInfo.duration_sec}
                currentTime={currentTime}
                currentHand={currentHand}
                onHandClick={handleHandClick}
              />
            )}

            {/* Video Info */}
            <div className="mt-6">
              <h1 className="text-2xl md:text-3xl font-bold text-white mb-2">
                {file.filename}
              </h1>
              <div className="flex flex-wrap gap-4 text-sm text-gray-400">
                <span className="flex items-center gap-1">
                  <span className="w-2 h-2 bg-green-500 rounded-full" />
                  {streamInfo.resolution}
                </span>
                <span>•</span>
                <span>{formatDuration(streamInfo.duration_sec)}</span>
                {file.hands_count > 0 && (
                  <>
                    <span>•</span>
                    <span className="font-semibold text-white">{file.hands_count} hands analyzed</span>
                  </>
                )}
                {file.view_count > 0 && (
                  <>
                    <span>•</span>
                    <span>{file.view_count} views</span>
                  </>
                )}
              </div>

              {/* Keyboard shortcuts info */}
              <details className="mt-4 bg-gray-900/50 border border-gray-800 rounded-lg">
                <summary className="px-4 py-3 cursor-pointer text-gray-300 font-medium hover:text-white transition">
                  Keyboard Shortcuts
                </summary>
                <div className="px-4 pb-4 pt-2 grid grid-cols-2 md:grid-cols-3 gap-3 text-sm">
                  <div className="flex justify-between gap-2">
                    <kbd className="px-2 py-1 bg-gray-800 rounded text-xs font-mono">Space</kbd>
                    <span className="text-gray-400">Play/Pause</span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <kbd className="px-2 py-1 bg-gray-800 rounded text-xs font-mono">←/→</kbd>
                    <span className="text-gray-400">Seek ±5s</span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <kbd className="px-2 py-1 bg-gray-800 rounded text-xs font-mono">J/L</kbd>
                    <span className="text-gray-400">Seek ±10s</span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <kbd className="px-2 py-1 bg-gray-800 rounded text-xs font-mono">↑/↓</kbd>
                    <span className="text-gray-400">Volume</span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <kbd className="px-2 py-1 bg-gray-800 rounded text-xs font-mono">F</kbd>
                    <span className="text-gray-400">Fullscreen</span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <kbd className="px-2 py-1 bg-gray-800 rounded text-xs font-mono">M</kbd>
                    <span className="text-gray-400">Mute</span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <kbd className="px-2 py-1 bg-gray-800 rounded text-xs font-mono">,/.</kbd>
                    <span className="text-gray-400">Frame step</span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <kbd className="px-2 py-1 bg-gray-800 rounded text-xs font-mono">0</kbd>
                    <span className="text-gray-400">Start</span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <kbd className="px-2 py-1 bg-gray-800 rounded text-xs font-mono">End</kbd>
                    <span className="text-gray-400">End</span>
                  </div>
                </div>
              </details>
            </div>
          </div>

          {/* Hand Info Panel - Right Sidebar */}
          {showInfoPanel && (
            <div className="lg:col-span-1">
              <div className="sticky top-6">
                <HandInfoPanel
                  hand={currentHand}
                  currentTime={currentTime}
                  isLoading={handsLoading}
                />
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function formatTime(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);

  if (hours > 0) {
    return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }
  return `${minutes}:${secs.toString().padStart(2, '0')}`;
}

function formatDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);

  if (hours > 0) {
    return `${hours}h ${minutes}m`;
  }
  return `${minutes}m`;
}

export default function WatchPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen bg-[#141414] flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-white animate-spin" />
      </div>
    }>
      <WatchPageContent />
    </Suspense>
  );
}
