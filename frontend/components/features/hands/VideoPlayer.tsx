'use client'

import { useEffect, useRef } from 'react'
import videojs from 'video.js'
import 'video.js/dist/video-js.css'
import type { Hand } from '@/lib/types'

interface VideoPlayerProps {
  src: string
  hands?: Hand[]
  currentTime?: number
  onTimeUpdate?: (time: number) => void
  onHandClick?: (hand: Hand) => void
}

export function VideoPlayer({
  src,
  hands = [],
  currentTime,
  onTimeUpdate,
  onHandClick,
}: VideoPlayerProps) {
  const videoRef = useRef<HTMLDivElement>(null)
  const playerRef = useRef<any>(null)

  useEffect(() => {
    if (!playerRef.current && videoRef.current) {
      const videoElement = document.createElement('video-js')
      videoElement.classList.add('vjs-big-play-centered')
      videoRef.current.appendChild(videoElement)

      const player = (playerRef.current = videojs(videoElement, {
        controls: true,
        responsive: true,
        fluid: true,
        preload: 'auto',
        sources: [
          {
            src,
            type: 'video/mp4',
          },
        ],
      }))

      // Add time update listener
      player.on('timeupdate', () => {
        const time = player.currentTime()
        if (typeof time === 'number') {
          onTimeUpdate?.(time)
        }
      })

      // Add markers for hands
      if (hands.length > 0) {
        addHandMarkers(player, hands, onHandClick)
      }
    }
  }, [src, videoRef])

  // Seek to current time when prop changes
  useEffect(() => {
    if (playerRef.current && typeof currentTime === 'number') {
      const player = playerRef.current
      if (Math.abs(player.currentTime() - currentTime) > 0.5) {
        player.currentTime(currentTime)
      }
    }
  }, [currentTime])

  // Cleanup
  useEffect(() => {
    const player = playerRef.current

    return () => {
      if (player && !player.isDisposed()) {
        player.dispose()
        playerRef.current = null
      }
    }
  }, [])

  return (
    <div className="w-full">
      <div ref={videoRef} className="rounded-lg overflow-hidden" />
    </div>
  )
}

function addHandMarkers(
  player: any,
  hands: Hand[],
  onHandClick?: (hand: Hand) => void
) {
  // Create markers container
  const progressControl = player.controlBar.progressControl
  const seekBar = progressControl.seekBar

  hands.forEach((hand) => {
    if (hand.timestamp_start !== undefined) {
      const marker = document.createElement('div')
      marker.className = 'vjs-marker'
      marker.style.cssText = `
        position: absolute;
        width: 4px;
        height: 100%;
        background-color: #3b82f6;
        cursor: pointer;
        z-index: 1;
      `

      // Calculate position
      const duration = player.duration()
      if (duration > 0) {
        const left = (hand.timestamp_start / duration) * 100
        marker.style.left = `${left}%`
      }

      // Add tooltip
      marker.title = `Hand #${hand.hand_number}`

      // Add click handler
      marker.addEventListener('click', (e) => {
        e.stopPropagation()
        if (hand.timestamp_start !== undefined) {
          player.currentTime(hand.timestamp_start)
        }
        onHandClick?.(hand)
      })

      seekBar.el().appendChild(marker)
    }
  })
}
