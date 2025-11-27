'use client';

import { useState } from 'react';
import type { HandTimecode } from '@/lib/types/ott';

interface HandTimelineProps {
  hands: HandTimecode[];
  duration: number;
  currentTime: number;
  currentHand: HandTimecode | null;
  onHandClick: (hand: HandTimecode) => void;
}

export function HandTimeline({
  hands,
  duration,
  currentTime,
  currentHand,
  onHandClick,
}: HandTimelineProps) {
  const [hoveredHand, setHoveredHand] = useState<HandTimecode | null>(null);
  const [tooltipPosition, setTooltipPosition] = useState({ x: 0, y: 0 });

  if (!duration || duration === 0) return null;

  const progressPercentage = (currentTime / duration) * 100;

  // Color coding by pot size
  const getMarkerColor = (hand: HandTimecode) => {
    if (hand.highlight_score >= 0.8) return 'bg-red-500 hover:bg-red-400';
    if (hand.highlight_score >= 0.7) return 'bg-yellow-500 hover:bg-yellow-400';
    if (hand.is_all_in) return 'bg-orange-500 hover:bg-orange-400';
    if (hand.pot_size_bb && hand.pot_size_bb > 100) return 'bg-purple-500 hover:bg-purple-400';
    return 'bg-green-500 hover:bg-green-400';
  };

  const handleMouseEnter = (hand: HandTimecode, e: React.MouseEvent) => {
    setHoveredHand(hand);
    const rect = e.currentTarget.getBoundingClientRect();
    setTooltipPosition({
      x: rect.left + rect.width / 2,
      y: rect.top,
    });
  };

  const handleMouseLeave = () => {
    setHoveredHand(null);
  };

  return (
    <div className="relative">
      <div className="relative h-12 bg-[#181818] rounded-md mt-4 overflow-hidden border border-gray-800">
        {/* Progress bar background */}
        <div
          className="absolute top-0 left-0 h-full bg-gradient-to-r from-blue-600/20 to-purple-600/20 transition-all duration-200"
          style={{ width: `${progressPercentage}%` }}
        />

        {/* Current time indicator */}
        <div
          className="absolute top-0 h-full w-1 bg-red-500 z-20 shadow-lg shadow-red-500/50"
          style={{ left: `${progressPercentage}%` }}
        >
          <div className="absolute -top-1 -left-1 w-3 h-3 bg-red-500 rounded-full shadow-lg shadow-red-500/50" />
        </div>

        {/* Hand markers */}
        {hands.map((hand) => {
          const startPercentage = (hand.start_sec / duration) * 100;
          const widthPercentage =
            ((hand.end_sec - hand.start_sec) / duration) * 100;
          const isActive = currentHand?.id === hand.id;
          const markerColor = getMarkerColor(hand);

          return (
            <button
              key={hand.id}
              className={`
                absolute top-1/2 -translate-y-1/2 h-7 rounded
                transition-all duration-200 hover:h-9 hover:z-10
                ${markerColor}
                ${
                  isActive
                    ? 'ring-2 ring-white ring-offset-2 ring-offset-[#181818] h-9 z-10 shadow-lg'
                    : ''
                }
              `}
              style={{
                left: `${startPercentage}%`,
                width: `${Math.max(widthPercentage, 0.3)}%`,
              }}
              onClick={() => onHandClick(hand)}
              onMouseEnter={(e) => handleMouseEnter(hand, e)}
              onMouseLeave={handleMouseLeave}
              aria-label={`Hand #${hand.hand_number}`}
            />
          );
        })}

        {/* Timeline labels */}
        <div className="absolute inset-0 flex items-center justify-between px-3 pointer-events-none">
          <span className="text-xs font-medium text-gray-400 bg-[#181818]/80 px-2 py-1 rounded">
            {formatTime(currentTime)}
          </span>
          <span className="text-xs font-medium text-gray-400 bg-[#181818]/80 px-2 py-1 rounded">
            {hands.length} hands
          </span>
          <span className="text-xs font-medium text-gray-400 bg-[#181818]/80 px-2 py-1 rounded">
            {formatTime(duration)}
          </span>
        </div>
      </div>

      {/* Hover Tooltip */}
      {hoveredHand && (
        <div
          className="fixed z-50 pointer-events-none"
          style={{
            left: `${tooltipPosition.x}px`,
            top: `${tooltipPosition.y - 120}px`,
            transform: 'translateX(-50%)',
          }}
        >
          <div className="bg-[#141414] border border-gray-700 rounded-lg shadow-2xl p-4 min-w-[240px] max-w-[320px] animate-in fade-in zoom-in-95 duration-150">
            {/* Hand number and time */}
            <div className="flex items-center justify-between mb-2 pb-2 border-b border-gray-800">
              <span className="text-white font-bold">Hand #{hoveredHand.hand_number}</span>
              {hoveredHand.highlight_score >= 0.7 && (
                <span className="text-yellow-400 text-xs">
                  ⭐ {(hoveredHand.highlight_score * 100).toFixed(0)}%
                </span>
              )}
            </div>

            {/* Time range */}
            <div className="text-xs text-gray-400 mb-2">
              {formatTime(hoveredHand.start_sec)} - {formatTime(hoveredHand.end_sec)}
            </div>

            {/* Winner */}
            {hoveredHand.winner && (
              <div className="mb-2">
                <span className="text-green-400 text-sm font-semibold">
                  {hoveredHand.winner} wins
                </span>
              </div>
            )}

            {/* Pot size */}
            {hoveredHand.pot_size_bb && (
              <div className="mb-2">
                <span className="text-purple-400 font-mono font-bold text-lg">
                  {Math.round(hoveredHand.pot_size_bb)} BB
                </span>
              </div>
            )}

            {/* Players */}
            {hoveredHand.players.length > 0 && (
              <div className="text-xs text-gray-400 mb-2">
                {hoveredHand.players.slice(0, 3).join(', ')}
                {hoveredHand.players.length > 3 && ` +${hoveredHand.players.length - 3} more`}
              </div>
            )}

            {/* Badges */}
            <div className="flex flex-wrap gap-1 mt-2">
              {hoveredHand.is_all_in && (
                <span className="text-xs bg-red-900/50 text-red-400 px-2 py-0.5 rounded-full border border-red-800/50">
                  All-In
                </span>
              )}
              {hoveredHand.is_showdown && (
                <span className="text-xs bg-blue-900/50 text-blue-400 px-2 py-0.5 rounded-full border border-blue-800/50">
                  Showdown
                </span>
              )}
              {hoveredHand.tags.slice(0, 2).map((tag, idx) => (
                <span
                  key={idx}
                  className="text-xs bg-purple-900/50 text-purple-400 px-2 py-0.5 rounded-full border border-purple-800/50"
                >
                  {tag}
                </span>
              ))}
            </div>

            {/* Tooltip arrow */}
            <div className="absolute -bottom-2 left-1/2 -translate-x-1/2 w-4 h-4 bg-[#141414] border-r border-b border-gray-700 rotate-45" />
          </div>
        </div>
      )}

      {/* Legend */}
      <div className="flex items-center justify-center gap-4 mt-2 text-xs text-gray-500">
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 bg-red-500 rounded" />
          <span>Epic (80%+)</span>
        </div>
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 bg-yellow-500 rounded" />
          <span>Highlight (70%+)</span>
        </div>
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 bg-orange-500 rounded" />
          <span>All-In</span>
        </div>
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 bg-purple-500 rounded" />
          <span>Big Pot (100+ BB)</span>
        </div>
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 bg-green-500 rounded" />
          <span>Standard</span>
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

export default HandTimeline;
