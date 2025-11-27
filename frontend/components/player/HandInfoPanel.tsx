'use client';

import { useEffect, useState } from 'react';
import type { HandTimecode } from '@/lib/types/ott';
import { Loader2, Users, Trophy, TrendingUp, Clock } from 'lucide-react';

interface HandInfoPanelProps {
  hand: HandTimecode | null;
  currentTime: number;
  isLoading?: boolean;
  className?: string;
}

export function HandInfoPanel({
  hand,
  currentTime,
  isLoading = false,
  className = '',
}: HandInfoPanelProps) {
  const [highlightedSection, setHighlightedSection] = useState<string | null>(null);

  // Auto-highlight section based on video progress
  useEffect(() => {
    if (!hand) return;

    const handProgress = currentTime - hand.start_sec;
    const handDuration = hand.end_sec - hand.start_sec;
    const progressPercentage = (handProgress / handDuration) * 100;

    if (progressPercentage < 30) {
      setHighlightedSection('preflop');
    } else if (progressPercentage < 60) {
      setHighlightedSection('flop');
    } else if (progressPercentage < 80) {
      setHighlightedSection('turn');
    } else {
      setHighlightedSection('river');
    }
  }, [currentTime, hand]);

  if (isLoading) {
    return (
      <div className={`bg-[#141414] border border-gray-800 rounded-lg p-6 ${className}`}>
        <div className="flex items-center justify-center h-64">
          <Loader2 className="w-8 h-8 text-gray-500 animate-spin" />
        </div>
      </div>
    );
  }

  if (!hand) {
    return (
      <div className={`bg-[#141414] border border-gray-800 rounded-lg p-6 ${className}`}>
        <div className="flex flex-col items-center justify-center h-64 text-center">
          <Users className="w-12 h-12 text-gray-600 mb-3" />
          <p className="text-gray-400">No hand selected</p>
          <p className="text-gray-600 text-sm mt-2">
            Click a marker on the timeline to view hand details
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className={`bg-[#141414] border border-gray-800 rounded-lg overflow-hidden ${className}`}>
      {/* Header */}
      <div className="bg-gradient-to-r from-red-900/20 to-purple-900/20 px-6 py-4 border-b border-gray-800">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-white font-bold text-lg">Hand #{hand.hand_number}</h3>
            <p className="text-gray-400 text-sm">
              {formatTime(hand.start_sec)} - {formatTime(hand.end_sec)}
            </p>
          </div>
          {hand.highlight_score >= 0.7 && (
            <div className="flex items-center gap-1 bg-yellow-500/20 px-3 py-1 rounded-full">
              <span className="text-yellow-400 text-xs font-semibold">
                ⭐ {(hand.highlight_score * 100).toFixed(0)}%
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Content */}
      <div className="p-6 space-y-6">
        {/* Winner & Pot */}
        {hand.winner && (
          <div className="bg-gradient-to-br from-green-900/20 to-emerald-900/20 border border-green-800/30 rounded-lg p-4">
            <div className="flex items-center gap-3 mb-2">
              <Trophy className="w-5 h-5 text-green-400" />
              <span className="text-green-400 font-semibold">Winner</span>
            </div>
            <p className="text-white text-lg font-bold">{hand.winner}</p>
            {hand.pot_size_bb && (
              <p className="text-green-400 text-sm mt-1">
                Pot: <span className="font-mono font-bold">{Math.round(hand.pot_size_bb)} BB</span>
              </p>
            )}
          </div>
        )}

        {/* Players */}
        <div>
          <div className="flex items-center gap-2 mb-3">
            <Users className="w-4 h-4 text-gray-400" />
            <h4 className="text-gray-300 font-semibold text-sm">Players ({hand.players.length})</h4>
          </div>
          <div className="space-y-2">
            {hand.players.map((player, idx) => (
              <div
                key={idx}
                className="bg-gray-800/50 rounded px-3 py-2 flex items-center justify-between hover:bg-gray-800 transition-colors"
              >
                <div className="flex items-center gap-2">
                  <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-500 rounded-full flex items-center justify-center text-white text-xs font-bold">
                    {player.charAt(0).toUpperCase()}
                  </div>
                  <span className="text-white font-medium text-sm">{player}</span>
                </div>
                {player === hand.winner && (
                  <Trophy className="w-4 h-4 text-yellow-400" />
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Board Cards */}
        {hand.board && (
          <div>
            <div className="flex items-center gap-2 mb-3">
              <TrendingUp className="w-4 h-4 text-gray-400" />
              <h4 className="text-gray-300 font-semibold text-sm">Board</h4>
            </div>
            <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-lg p-4">
              <div className="flex gap-2 font-mono text-white text-lg font-bold tracking-wide">
                {hand.board.match(/.{1,2}/g)?.map((card, idx) => (
                  <div
                    key={idx}
                    className={`
                      w-12 h-16 bg-white rounded flex items-center justify-center
                      ${card.includes('♥') || card.includes('♦') ? 'text-red-600' : 'text-gray-900'}
                      shadow-lg
                    `}
                  >
                    {card}
                  </div>
                )) || <span className="text-gray-400 text-sm">No board cards</span>}
              </div>
            </div>
          </div>
        )}

        {/* Cards Shown */}
        {hand.cards_shown && hand.cards_shown.length > 0 && (
          <div>
            <div className="flex items-center gap-2 mb-3">
              <Clock className="w-4 h-4 text-gray-400" />
              <h4 className="text-gray-300 font-semibold text-sm">Cards Shown</h4>
            </div>
            <div className="space-y-2">
              {hand.cards_shown.map((cards, idx) => (
                <div
                  key={idx}
                  className="bg-gray-800/50 rounded px-3 py-2 font-mono text-white text-sm"
                >
                  {cards}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tags & Badges */}
        <div className="flex flex-wrap gap-2 pt-4 border-t border-gray-800">
          {hand.is_all_in && (
            <span className="bg-red-900/30 text-red-400 px-3 py-1 rounded-full text-xs font-semibold border border-red-800/50">
              All-In
            </span>
          )}
          {hand.is_showdown && (
            <span className="bg-blue-900/30 text-blue-400 px-3 py-1 rounded-full text-xs font-semibold border border-blue-800/50">
              Showdown
            </span>
          )}
          {hand.tags.map((tag, idx) => (
            <span
              key={idx}
              className="bg-purple-900/30 text-purple-400 px-3 py-1 rounded-full text-xs font-semibold border border-purple-800/50"
            >
              {tag}
            </span>
          ))}
        </div>

        {/* Action Timeline Placeholder */}
        <div className="pt-4 border-t border-gray-800">
          <h4 className="text-gray-300 font-semibold text-sm mb-3">Hand Progress</h4>
          <div className="relative h-2 bg-gray-800 rounded-full overflow-hidden">
            <div
              className="absolute top-0 left-0 h-full bg-gradient-to-r from-blue-500 to-purple-500 transition-all duration-300"
              style={{
                width: `${Math.min(
                  ((currentTime - hand.start_sec) / (hand.end_sec - hand.start_sec)) * 100,
                  100
                )}%`,
              }}
            />
          </div>
          <div className="flex justify-between mt-2 text-xs text-gray-500">
            <span className={highlightedSection === 'preflop' ? 'text-blue-400 font-semibold' : ''}>
              Preflop
            </span>
            <span className={highlightedSection === 'flop' ? 'text-blue-400 font-semibold' : ''}>
              Flop
            </span>
            <span className={highlightedSection === 'turn' ? 'text-blue-400 font-semibold' : ''}>
              Turn
            </span>
            <span className={highlightedSection === 'river' ? 'text-blue-400 font-semibold' : ''}>
              River
            </span>
          </div>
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

export default HandInfoPanel;
