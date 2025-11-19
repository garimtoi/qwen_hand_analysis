import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Cloud, Video, BarChart3 } from 'lucide-react'

export default function Home() {
  return (
    <div className="min-h-screen flex flex-col">
      {/* Hero Section */}
      <section className="flex-1 flex items-center justify-center bg-gradient-to-b from-primary/10 to-background px-4">
        <div className="max-w-4xl mx-auto text-center space-y-8 py-20">
          <h1 className="text-5xl font-bold tracking-tight">
            Poker Video Analyzer
          </h1>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
            AI 기반 포커 영상 분석 도구. Gemini 2.0 Flash로 핸드 히스토리를 자동으로 추출하고 분석합니다.
          </p>

          <div className="flex gap-4 justify-center">
            <Link href="/videos">
              <Button size="lg" className="gap-2">
                <Cloud className="h-5 w-5" />
                GCS 영상 목록
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-20 px-4 bg-muted/50">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-3xl font-bold text-center mb-12">주요 기능</h2>

          <div className="grid md:grid-cols-3 gap-6">
            <Card>
              <CardHeader>
                <Cloud className="h-10 w-10 text-primary mb-2" />
                <CardTitle>클라우드 스토리지</CardTitle>
                <CardDescription>
                  Google Cloud Storage에서 직접 영상 분석
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="text-sm text-muted-foreground space-y-1">
                  <li>• GCS 직접 분석</li>
                  <li>• 대용량 영상 지원</li>
                  <li>• 자동 Firestore 저장</li>
                </ul>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <Video className="h-10 w-10 text-primary mb-2" />
                <CardTitle>AI 분석</CardTitle>
                <CardDescription>
                  Gemini AI가 자동으로 핸드를 분석합니다
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="text-sm text-muted-foreground space-y-1">
                  <li>• 카드 자동 인식</li>
                  <li>• 플레이어 액션 추출</li>
                  <li>• 팟 사이즈 계산</li>
                </ul>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <BarChart3 className="h-10 w-10 text-primary mb-2" />
                <CardTitle>결과 분석</CardTitle>
                <CardDescription>
                  타임라인과 함께 결과를 확인하세요
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="text-sm text-muted-foreground space-y-1">
                  <li>• 인터랙티브 타임라인</li>
                  <li>• 핸드별 상세 정보</li>
                  <li>• 영상 동기화 재생</li>
                </ul>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-4 border-t">
        <div className="max-w-6xl mx-auto text-center text-sm text-muted-foreground">
          <p>Powered by Gemini 2.0 Flash • v0.7.0</p>
        </div>
      </footer>
    </div>
  )
}
