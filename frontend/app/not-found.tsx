'use client'

import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Home, ArrowLeft, Search } from 'lucide-react'

export default function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center px-4 bg-gradient-to-b from-background to-muted/20">
      <Card className="max-w-md w-full shadow-lg">
        <CardHeader className="text-center pb-4">
          <div className="mx-auto mb-4 w-20 h-20 rounded-full bg-primary/10 flex items-center justify-center">
            <Search className="h-10 w-10 text-primary" />
          </div>
          <CardTitle className="text-3xl font-bold">404</CardTitle>
          <CardDescription className="text-lg mt-2">
            페이지를 찾을 수 없습니다
          </CardDescription>
        </CardHeader>
        <CardContent className="text-center space-y-4">
          <p className="text-sm text-muted-foreground">
            요청하신 페이지가 존재하지 않거나 이동되었습니다.
            <br />
            주소를 확인하시거나 홈으로 돌아가주세요.
          </p>

          <div className="flex flex-col sm:flex-row gap-3 pt-4">
            <Link href="/" className="flex-1">
              <Button variant="default" className="w-full gap-2">
                <Home className="h-4 w-4" />
                홈으로
              </Button>
            </Link>
            <Button
              variant="outline"
              onClick={() => window.history.back()}
              className="flex-1 gap-2"
            >
              <ArrowLeft className="h-4 w-4" />
              뒤로 가기
            </Button>
          </div>

          <div className="pt-4 border-t mt-6">
            <p className="text-xs text-muted-foreground mb-3">자주 찾는 페이지</p>
            <div className="flex flex-col gap-2 text-sm">
              <Link href="/videos" className="text-primary hover:underline">
                GCS 영상 목록
              </Link>
              <Link href="/dashboard" className="text-primary hover:underline">
                대시보드
              </Link>
              <Link href="/queue" className="text-primary hover:underline">
                배치 분석 큐
              </Link>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
