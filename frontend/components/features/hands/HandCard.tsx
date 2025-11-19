import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { PlayingCard } from './PlayingCard'
import { formatTime } from '@/lib/utils'
import type { Hand } from '@/lib/types'
import { Trophy, Clock, Target } from 'lucide-react'

interface HandCardProps {
  hand: Hand
  onClick?: () => void
  isActive?: boolean
}

export function HandCard({ hand, onClick, isActive }: HandCardProps) {
  // Handle both array and BoardCards object formats
  const allCards = Array.isArray(hand.board_cards)
    ? hand.board_cards
    : [
        ...(hand.board_cards.flop || []),
        hand.board_cards.turn,
        hand.board_cards.river,
      ].filter(Boolean) as string[]

  return (
    <Card
      className={`cursor-pointer transition-colors ${
        isActive ? 'border-primary ring-2 ring-primary' : 'hover:border-primary/50'
      }`}
      onClick={onClick}
    >
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg">Hand #{hand.hand_number}</CardTitle>
          {hand.confidence && (
            <Badge variant={hand.confidence > 0.8 ? 'default' : 'secondary'}>
              {Math.round(hand.confidence * 100)}%
            </Badge>
          )}
        </div>
        {hand.timestamp_start !== undefined && (
          <CardDescription className="flex items-center gap-1">
            <Clock className="h-3 w-3" />
            {formatTime(hand.timestamp_start)}
          </CardDescription>
        )}
      </CardHeader>
      <CardContent className="space-y-3">
        {allCards.length > 0 && (
          <div>
            <p className="text-xs text-muted-foreground mb-2">Board</p>
            <div className="flex gap-1 flex-wrap">
              {allCards.map((card, i) => (
                <PlayingCard key={i} card={card} size="sm" />
              ))}
            </div>
          </div>
        )}

        <div className="grid grid-cols-2 gap-2 text-sm">
          {hand.pot_size && (
            <div className="flex items-center gap-1">
              <Target className="h-3 w-3 text-muted-foreground" />
              <span className="text-muted-foreground">Pot:</span>
              <span className="font-medium">${hand.pot_size}</span>
            </div>
          )}
          {hand.winner && (
            <div className="flex items-center gap-1">
              <Trophy className="h-3 w-3 text-yellow-500" />
              <span className="text-muted-foreground">Winner:</span>
              <span className="font-medium truncate">{hand.winner}</span>
            </div>
          )}
        </div>

        {hand.players.length > 0 && (
          <div>
            <p className="text-xs text-muted-foreground mb-1">
              {hand.players.length} Players
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
