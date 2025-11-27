'use client'

export const dynamic = 'force-dynamic';

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import Link from 'next/link'
import { MainLayout } from '@/components/layout/MainLayout'
import { HandCard } from '@/components/features/hands/HandCard'
import { PlayingCard } from '@/components/features/hands/PlayingCard'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Loader2, Trophy, Users, Cloud, Calendar, Layers, Eye, ChevronRight } from 'lucide-react'
import { getVideoMetadata, getVideoHands } from '@/lib/api/client'
import type { Hand } from '@/lib/types'

export default function VideoDetailPage() {
  const params = useParams()
  const router = useRouter()
  const videoId = params.id as string

  const [videoMetadata, setVideoMetadata] = useState<any>(null)
  const [hands, setHands] = useState<Hand[]>([])
  const [selectedHand, setSelectedHand] = useState<Hand | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!videoId) return

    const fetchData = async () => {
      setIsLoading(true)
      setError(null)

      try {
        // Fetch video metadata from Firestore
        const [metadata, handsResponse] = await Promise.all([
          getVideoMetadata(videoId),
          getVideoHands(videoId)
        ])

        setVideoMetadata(metadata)
        setHands(handsResponse)
      } catch (err) {
        console.error('Failed to fetch video data:', err)
        setError(err instanceof Error ? err.message : 'Failed to load video data')
      } finally {
        setIsLoading(false)
      }
    }

    fetchData()
  }, [videoId])

  if (isLoading) {
    return (
      <MainLayout>
        <div className="flex items-center justify-center min-h-[50vh]">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      </MainLayout>
    )
  }

  if (error || !videoMetadata) {
    return (
      <MainLayout>
        <div className="container py-8">
          <p className="text-center text-muted-foreground">
            {error || '영상을 찾을 수 없습니다'}
          </p>
        </div>
      </MainLayout>
    )
  }

  return (
    <MainLayout>
      <div className="container py-8 space-y-6">
        {/* Header */}
        <div className="space-y-4">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight mb-2">
                Video Analysis Results
              </h1>
              <div className="flex items-center gap-4 text-muted-foreground">
                <div className="flex items-center gap-1">
                  <Cloud className="h-4 w-4" />
                  <span className="text-sm">GCS Video</span>
                </div>
                {videoMetadata.tournament_id && (
                  <div className="flex items-center gap-1">
                    <Calendar className="h-4 w-4" />
                    <span className="text-sm">
                      {videoMetadata.tournament_id} • Day {videoMetadata.day} • Table {videoMetadata.table}
                    </span>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Metadata Card */}
          <Card>
            <CardHeader>
              <CardTitle>Video Information</CardTitle>
              <CardDescription>
                Analysis completed on{' '}
                {videoMetadata.analysis_info?.analyzed_at
                  ? new Date(videoMetadata.analysis_info.analyzed_at).toLocaleString()
                  : 'Unknown'}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div>
                  <p className="text-sm text-muted-foreground">Total Hands</p>
                  <p className="text-2xl font-bold">{videoMetadata.stats?.total_hands || 0}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Model</p>
                  <p className="text-lg">{videoMetadata.analysis_info?.gemini_model}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Blinds</p>
                  <p className="text-lg">
                    {videoMetadata.blind_structure?.small_blind}/{videoMetadata.blind_structure?.big_blind}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">GCS URI</p>
                  <p className="text-xs truncate" title={videoMetadata.gcs_uri}>
                    {videoMetadata.gcs_uri}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Hands List */}
        <div>
          <h2 className="text-2xl font-bold mb-4">Detected Hands ({hands.length})</h2>

          {hands.length === 0 ? (
            <Card>
              <CardContent className="py-8 text-center text-muted-foreground">
                No hands detected in this video
              </CardContent>
            </Card>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {hands.map((hand) => (
                <Card
                  key={hand.hand_id || hand.hand_number}
                  className="cursor-pointer hover:shadow-lg transition-shadow"
                  onClick={() => router.push(`/videos/${videoId}/hands/${hand.hand_id || hand.hand_number}`)}
                >
                  <CardHeader>
                    <div className="flex items-start justify-between">
                      <CardTitle className="text-lg">
                        Hand #{hand.hand_number}
                      </CardTitle>
                      <Badge variant="outline">
                        <Eye className="h-3 w-3 mr-1" />
                        View
                      </Badge>
                    </div>
                    {hand.start_sec && hand.end_sec && (
                      <CardDescription>
                        {Math.floor(hand.start_sec / 60)}:{(hand.start_sec % 60).toString().padStart(2, '0')} -{' '}
                        {Math.floor(hand.end_sec / 60)}:{(hand.end_sec % 60).toString().padStart(2, '0')}
                      </CardDescription>
                    )}
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {/* Board Cards */}
                    {hand.board_cards && (
                      <div>
                        <p className="text-sm text-muted-foreground mb-2">Board</p>
                        <div className="flex gap-1">
                          {Array.isArray(hand.board_cards) ? (
                            // If board_cards is an array of strings
                            hand.board_cards.map((card, i) => (
                              <div
                                key={i}
                                className="w-8 h-10 bg-white border rounded text-center flex items-center justify-center text-xs font-bold"
                              >
                                {card}
                              </div>
                            ))
                          ) : (
                            // If board_cards is an object with flop, turn, river
                            <>
                              {hand.board_cards.flop?.map((card, i) => (
                                <div
                                  key={`flop-${i}`}
                                  className="w-8 h-10 bg-white border rounded text-center flex items-center justify-center text-xs font-bold"
                                >
                                  {card}
                                </div>
                              ))}
                              {hand.board_cards.turn && (
                                <div className="w-8 h-10 bg-white border rounded text-center flex items-center justify-center text-xs font-bold">
                                  {hand.board_cards.turn}
                                </div>
                              )}
                              {hand.board_cards.river && (
                                <div className="w-8 h-10 bg-white border rounded text-center flex items-center justify-center text-xs font-bold">
                                  {hand.board_cards.river}
                                </div>
                              )}
                            </>
                          )}
                        </div>
                      </div>
                    )}

                    {/* Pot Size */}
                    {hand.pot_size_bb && (
                      <div className="flex justify-between items-center">
                        <span className="text-sm text-muted-foreground">Pot Size</span>
                        <span className="font-semibold">{hand.pot_size_bb} BB</span>
                      </div>
                    )}

                    {/* Winner */}
                    {hand.winner && (
                      <div className="flex justify-between items-center">
                        <span className="text-sm text-muted-foreground">Winner</span>
                        <div className="flex items-center gap-1">
                          <Trophy className="h-4 w-4 text-yellow-500" />
                          <span className="font-semibold">{hand.winner}</span>
                        </div>
                      </div>
                    )}

                    <Button
                      variant="ghost"
                      size="sm"
                      className="w-full justify-between"
                      onClick={(e) => {
                        e.stopPropagation()
                        router.push(`/videos/${videoId}/hands/${hand.hand_id || hand.hand_number}`)
                      }}
                    >
                      View Hand Details
                      <ChevronRight className="h-4 w-4" />
                    </Button>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      </div>
    </MainLayout>
  )
}