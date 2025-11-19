import { cn } from '@/lib/utils'

interface PlayingCardProps {
  card: string
  className?: string
  size?: 'sm' | 'md' | 'lg'
}

export function PlayingCard({ card, className, size = 'md' }: PlayingCardProps) {
  const rank = card.slice(0, -1)
  const suit = card.slice(-1)

  const suitSymbol = {
    s: '♠',
    h: '♥',
    d: '♦',
    c: '♣',
  }[suit.toLowerCase()] || suit

  const isRed = suit.toLowerCase() === 'h' || suit.toLowerCase() === 'd'

  const sizeClasses = {
    sm: 'text-sm px-1.5 py-1 min-w-[2rem]',
    md: 'text-base px-2 py-1.5 min-w-[2.5rem]',
    lg: 'text-lg px-3 py-2 min-w-[3rem]',
  }

  return (
    <div
      className={cn(
        'inline-flex flex-col items-center justify-center rounded border-2 bg-white font-bold',
        sizeClasses[size],
        isRed ? 'text-red-600 border-red-200' : 'text-gray-900 border-gray-200',
        className
      )}
    >
      <span className="text-xs leading-none">{rank}</span>
      <span className="text-lg leading-none">{suitSymbol}</span>
    </div>
  )
}
