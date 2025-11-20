'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { Video, BarChart3, Cloud, ListChecks } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

export function Header() {
  const pathname = usePathname()

  const navItems = [
    { href: '/', label: '홈', icon: Video },
    { href: '/videos', label: 'GCS 영상 목록', icon: Cloud },
    { href: '/queue', label: '배치 분석 큐', icon: ListChecks },
    { href: '/dashboard', label: '대시보드', icon: BarChart3 },
  ]

  return (
    <header className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container flex h-16 items-center">
        <div className="mr-4 flex">
          <Link href="/" className="mr-6 flex items-center space-x-2">
            <Video className="h-6 w-6" />
            <span className="hidden font-bold sm:inline-block">
              Poker Video Analyzer
            </span>
          </Link>
          <nav className="flex items-center space-x-6 text-sm font-medium">
            {navItems.map((item) => {
              const Icon = item.icon
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    'flex items-center gap-2 transition-colors hover:text-foreground/80',
                    pathname === item.href
                      ? 'text-foreground'
                      : 'text-foreground/60'
                  )}
                >
                  <Icon className="h-4 w-4" />
                  <span className="hidden md:inline-block">{item.label}</span>
                </Link>
              )
            })}
          </nav>
        </div>
        <div className="ml-auto flex items-center space-x-4">
          <Link href="/videos">
            <Button size="sm" className="gap-2">
              <Cloud className="h-4 w-4" />
              <span className="hidden sm:inline-block">GCS 영상 보기</span>
            </Button>
          </Link>
        </div>
      </div>
    </header>
  )
}
