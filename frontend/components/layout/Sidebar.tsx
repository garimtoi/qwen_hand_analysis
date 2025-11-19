'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { Home, Cloud, Video, BarChart3, Settings } from 'lucide-react'
import { cn } from '@/lib/utils'

interface SidebarProps {
  className?: string
}

export function Sidebar({ className }: SidebarProps) {
  const pathname = usePathname()

  const routes = [
    {
      href: '/',
      label: '홈',
      icon: Home,
      active: pathname === '/',
    },
    {
      href: '/videos',
      label: 'GCS 영상',
      icon: Cloud,
      active: pathname === '/videos' || pathname.startsWith('/videos/'),
    },
    {
      href: '/analytics',
      label: '분석',
      icon: BarChart3,
      active: pathname === '/analytics',
    },
    {
      href: '/settings',
      label: '설정',
      icon: Settings,
      active: pathname === '/settings',
    },
  ]

  return (
    <div className={cn('pb-12 w-64', className)}>
      <div className="space-y-4 py-4">
        <div className="px-3 py-2">
          <h2 className="mb-2 px-4 text-lg font-semibold tracking-tight">
            메뉴
          </h2>
          <div className="space-y-1">
            {routes.map((route) => {
              const Icon = route.icon
              return (
                <Link
                  key={route.href}
                  href={route.href}
                  className={cn(
                    'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground',
                    route.active
                      ? 'bg-accent text-accent-foreground'
                      : 'text-muted-foreground'
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {route.label}
                </Link>
              )
            })}
          </div>
        </div>
      </div>
    </div>
  )
}
