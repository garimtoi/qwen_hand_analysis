'use client'

import { useEffect, useRef } from 'react'
import { Slider } from '@/components/ui/slider'
import { Card, CardContent } from '@/components/ui/card'
import { formatTime } from '@/lib/utils'
import type { Hand } from '@/lib/types'
import { cn } from '@/lib/utils'

interface HandTimelineProps {
  hands: Hand[]
  currentTime: number
  duration: number
  onTimeChange: (time: number) => void
  onHandClick: (hand: Hand) => void
}

export function HandTimeline({
  hands,
  currentTime,
  duration,
  onTimeChange,
  onHandClick,
}: HandTimelineProps) {
  const timelineRef = useRef<HTMLDivElement>(null)

  const handleSliderChange = (value: number[]) => {
    onTimeChange(value[0])
  }

  const getHandsInView = () => {
    return hands.filter(
      (hand) =>
        hand.timestamp_start !== undefined &&
        hand.timestamp_start >= 0 &&
        hand.timestamp_start <= duration
    )
  }

  const visibleHands = getHandsInView()

  return (
    <Card>
      <CardContent className="pt-6">
        <div className="space-y-4">
          {/* Time display */}
          <div className="flex justify-between text-sm text-muted-foreground">
            <span>{formatTime(currentTime)}</span>
            <span>{formatTime(duration)}</span>
          </div>

          {/* Timeline with markers */}
          <div className="relative" ref={timelineRef}>
            {/* Hand markers */}
            <div className="absolute top-0 left-0 right-0 h-8 pointer-events-none">
              {visibleHands.map((hand) => {
                const left = ((hand.timestamp_start || 0) / duration) * 100
                const isActive =
                  currentTime >= (hand.timestamp_start || 0) &&
                  currentTime <= (hand.timestamp_end || hand.timestamp_start || 0)

                return (
                  <div
                    key={hand.hand_number}
                    className={cn(
                      'absolute top-0 w-1 h-8 cursor-pointer pointer-events-auto transition-colors',
                      isActive
                        ? 'bg-primary z-10'
                        : 'bg-primary/50 hover:bg-primary/70'
                    )}
                    style={{ left: `${left}%` }}
                    onClick={() => onHandClick(hand)}
                    title={`Hand #${hand.hand_number}`}
                  />
                )
              })}
            </div>

            {/* Slider */}
            <div className="mt-10">
              <Slider
                value={[currentTime]}
                min={0}
                max={duration}
                step={0.1}
                onValueChange={handleSliderChange}
              />
            </div>
          </div>

          {/* Hand list */}
          <div className="flex gap-2 overflow-x-auto pb-2">
            {visibleHands.map((hand) => {
              const isActive =
                currentTime >= (hand.timestamp_start || 0) &&
                currentTime <= (hand.timestamp_end || hand.timestamp_start || 0)

              return (
                <button
                  key={hand.hand_number}
                  className={cn(
                    'flex-shrink-0 px-3 py-1.5 rounded-md text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-primary text-primary-foreground'
                      : 'bg-muted hover:bg-muted/80'
                  )}
                  onClick={() => onHandClick(hand)}
                >
                  Hand #{hand.hand_number}
                </button>
              )
            })}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
