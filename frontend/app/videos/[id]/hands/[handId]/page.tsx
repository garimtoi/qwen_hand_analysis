'use client'

export const dynamic = 'force-dynamic';

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import Link from 'next/link'
import { MainLayout } from '@/components/layout/MainLayout'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Loader2,
  ArrowLeft,
  Users,
  Trophy,
  Layers,
  DollarSign,
  Activity,
  Clock
} from 'lucide-react'
import { getHandDetail } from '@/lib/api/client'

interface HandDetail {
  hand_id: string
  hand_number: number
  video_id: string
  tournament_id: string
  board_cards: string[]
  pot_size_bb: number
  winner: string
  start_sec: number
  end_sec: number
  players: Array<{
    id: string
    player_name: string
    seat_no: number
    hole_cards: string[]
    starting_stack_bb: number
    ending_stack_bb: number
    stack_change_bb: number
    is_winner: boolean
  }>
  actions: Array<{
    id: string
    action_index: number
    player_name: string
    street: string
    action_type: string
    amount_bb: number
    timestamp_sec: number
  }>
}

export default function HandDetailPage() {
  const params = useParams()
  const router = useRouter()
  const videoId = params.id as string
  const handId = params.handId as string

  const [handData, setHandData] = useState<HandDetail | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!handId) return

    const fetchHandDetail = async () => {
      setIsLoading(true)
      setError(null)

      try {
        const data = await getHandDetail(handId)
        setHandData(data as unknown as HandDetail)
      } catch (err) {
        console.error('Failed to fetch hand detail:', err)
        setError(err instanceof Error ? err.message : 'Failed to load hand data')
      } finally {
        setIsLoading(false)
      }
    }

    fetchHandDetail()
  }, [handId])

  if (isLoading) {
    return (
      <MainLayout>
        <div className="flex items-center justify-center min-h-[50vh]">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      </MainLayout>
    )
  }

  if (error || !handData) {
    return (
      <MainLayout>
        <div className="container py-8">
          <p className="text-center text-muted-foreground">
            {error || 'Hand data not found'}
          </p>
        </div>
      </MainLayout>
    )
  }

  // Group actions by street
  const actionsByStreet = handData.actions.reduce((acc, action) => {
    if (!acc[action.street]) acc[action.street] = []
    acc[action.street].push(action)
    return acc
  }, {} as Record<string, typeof handData.actions>)

  const streetOrder = ['PREFLOP', 'FLOP', 'TURN', 'RIVER']
  const orderedStreets = streetOrder.filter(street => actionsByStreet[street])

  return (
    <MainLayout>
      <div className="container py-8 space-y-6">
        {/* Navigation */}
        <div className="flex items-center gap-4">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => router.push(`/videos/${videoId}`)}
          >
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back to Video
          </Button>
        </div>

        {/* Header */}
        <div className="space-y-4">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight mb-2">
                Hand #{handData.hand_number}
              </h1>
              <div className="flex items-center gap-4 text-muted-foreground">
                {handData.tournament_id && (
                  <Badge variant="outline">{handData.tournament_id}</Badge>
                )}
                <div className="flex items-center gap-1">
                  <Clock className="h-4 w-4" />
                  <span className="text-sm">
                    {Math.floor(handData.start_sec / 60)}:{(handData.start_sec % 60).toString().padStart(2, '0')} -
                    {Math.floor(handData.end_sec / 60)}:{(handData.end_sec % 60).toString().padStart(2, '0')}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Board Cards */}
          <Card>
            <CardHeader>
              <CardTitle>Board Cards</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex gap-2">
                {handData.board_cards.map((card, i) => (
                  <div
                    key={i}
                    className="w-12 h-16 bg-white border-2 border-gray-300 rounded flex items-center justify-center text-lg font-bold shadow-md"
                  >
                    {card}
                  </div>
                ))}
              </div>
              <div className="mt-4 flex items-center gap-4">
                <div className="flex items-center gap-2">
                  <DollarSign className="h-5 w-5 text-green-600" />
                  <span className="font-semibold">Pot: {handData.pot_size_bb} BB</span>
                </div>
                {handData.winner && (
                  <div className="flex items-center gap-2">
                    <Trophy className="h-5 w-5 text-yellow-500" />
                    <span className="font-semibold">Winner: {handData.winner}</span>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Players */}
        <div>
          <h2 className="text-2xl font-bold mb-4">
            <Users className="inline-block h-6 w-6 mr-2" />
            Players ({handData.players.length})
          </h2>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {handData.players
              .sort((a, b) => a.seat_no - b.seat_no)
              .map((player) => (
                <Card
                  key={player.id}
                  className={player.is_winner ? 'ring-2 ring-yellow-500' : ''}
                >
                  <CardHeader>
                    <div className="flex items-start justify-between">
                      <CardTitle className="text-lg">
                        Seat {player.seat_no}: {player.player_name}
                      </CardTitle>
                      {player.is_winner && (
                        <Badge className="bg-yellow-500">
                          <Trophy className="h-3 w-3 mr-1" />
                          Winner
                        </Badge>
                      )}
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {/* Hole Cards */}
                    {player.hole_cards && player.hole_cards.length > 0 && (
                      <div>
                        <p className="text-sm text-muted-foreground mb-1">Hole Cards</p>
                        <div className="flex gap-1">
                          {player.hole_cards.map((card, i) => (
                            <div
                              key={i}
                              className="w-8 h-10 bg-white border rounded text-center flex items-center justify-center text-xs font-bold"
                            >
                              {card}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Stack Info */}
                    <div className="space-y-1">
                      <div className="flex justify-between text-sm">
                        <span className="text-muted-foreground">Starting Stack</span>
                        <span>{player.starting_stack_bb} BB</span>
                      </div>
                      <div className="flex justify-between text-sm">
                        <span className="text-muted-foreground">Ending Stack</span>
                        <span>{player.ending_stack_bb} BB</span>
                      </div>
                      <div className="flex justify-between text-sm font-semibold">
                        <span>Change</span>
                        <span className={player.stack_change_bb >= 0 ? 'text-green-600' : 'text-red-600'}>
                          {player.stack_change_bb > 0 ? '+' : ''}{player.stack_change_bb} BB
                        </span>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
          </div>
        </div>

        {/* Action Timeline */}
        <div>
          <h2 className="text-2xl font-bold mb-4">
            <Activity className="inline-block h-6 w-6 mr-2" />
            Action Timeline
          </h2>
          <div className="space-y-4">
            {orderedStreets.map((street) => (
              <Card key={street}>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Layers className="h-5 w-5" />
                    {street}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    {actionsByStreet[street].map((action, i) => (
                      <div
                        key={action.id}
                        className="flex items-center justify-between py-2 border-b last:border-0"
                      >
                        <div className="flex items-center gap-3">
                          <Badge variant="outline" className="min-w-[80px]">
                            {action.action_type}
                          </Badge>
                          <span className="font-medium">{action.player_name}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          {action.amount_bb > 0 && (
                            <span className="font-semibold">{action.amount_bb} BB</span>
                          )}
                          <span className="text-sm text-muted-foreground">
                            {Math.floor(action.timestamp_sec / 60)}:
                            {(action.timestamp_sec % 60).toString().padStart(2, '0')}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </div>
    </MainLayout>
  )
}