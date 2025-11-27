'use client'

export const dynamic = 'force-dynamic';

import { useEffect, useState } from 'react'
import { MainLayout } from '@/components/layout/MainLayout'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  getQueueStatus,
  getQueueStats,
  retryFailedVideo,
  getGCSVideos
} from '@/lib/api/client'
import { formatDate } from '@/lib/utils'
import {
  Video,
  Clock,
  CheckCircle2,
  AlertCircle,
  Loader2,
  BarChart3,
  RefreshCw,
  TrendingUp
} from 'lucide-react'

interface QueueStatus {
  pending: number
  processing: number
  completed: number
  failed: number
  total: number
}

interface QueueStats {
  total_videos: number
  completed_videos: number
  pending_videos: number
  failed_videos: number
  completion_rate: number
  retry_stats: Record<string, any>
}

interface FailedVideo {
  filename: string
  gcs_uri: string
  video_id: string
  error?: string
  retry_count?: number
}

export default function DashboardPage() {
  const [status, setStatus] = useState<QueueStatus | null>(null)
  const [stats, setStats] = useState<QueueStats | null>(null)
  const [failedVideos, setFailedVideos] = useState<FailedVideo[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [retryingVideos, setRetryingVideos] = useState<Set<string>>(new Set())
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  useEffect(() => {
    loadDashboardData()
    const interval = setInterval(loadDashboardData, 10000) // Refresh every 10s
    return () => clearInterval(interval)
  }, [])

  const loadDashboardData = async () => {
    try {
      setError(null)

      const [statusData, statsData, gcsData] = await Promise.allSettled([
        getQueueStatus(),
        getQueueStats(),
        getGCSVideos()
      ])

      if (statusData.status === 'fulfilled') {
        setStatus(statusData.value)
      }

      if (statsData.status === 'fulfilled') {
        setStats(statsData.value)
      }

      // Extract failed videos from GCS data
      if (gcsData.status === 'fulfilled') {
        // In real implementation, this would come from Firestore
        // For now, we'll show empty array (needs backend support)
        setFailedVideos([])
      }

    } catch (err: any) {
      setError(err.message || 'Failed to load dashboard data')
    } finally {
      setIsLoading(false)
    }
  }

  const handleRetry = async (videoId: string, filename: string) => {
    try {
      setRetryingVideos(prev => new Set(prev).add(videoId))
      setError(null)
      setSuccessMessage(null)

      const response = await retryFailedVideo(videoId)

      if (response.success) {
        setSuccessMessage(`"${filename}" 재시도 대기열에 추가되었습니다`)
        // Reload data after retry
        setTimeout(loadDashboardData, 1000)
      }
    } catch (err: any) {
      setError(err.message || 'Retry failed')
    } finally {
      setRetryingVideos(prev => {
        const next = new Set(prev)
        next.delete(videoId)
        return next
      })
    }
  }

  if (isLoading) {
    return (
      <MainLayout>
        <div className="container py-8">
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          </div>
        </div>
      </MainLayout>
    )
  }

  return (
    <MainLayout>
      <div className="container py-8 space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold tracking-tight mb-2">대시보드</h1>
            <p className="text-lg text-muted-foreground">
              영상 분석 진행 상황과 통계를 확인하세요
            </p>
          </div>
          <Button variant="outline" onClick={loadDashboardData} className="gap-2">
            <RefreshCw className="h-4 w-4" />
            새로고침
          </Button>
        </div>

        {/* Messages */}
        {successMessage && (
          <Alert>
            <CheckCircle2 className="h-4 w-4" />
            <AlertDescription>{successMessage}</AlertDescription>
          </Alert>
        )}

        {error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {/* Statistics Cards */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">전체 영상</CardTitle>
              <Video className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{status?.total || 0}</div>
              <p className="text-xs text-muted-foreground">
                분석 대상 영상 수
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">완료</CardTitle>
              <CheckCircle2 className="h-4 w-4 text-green-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-green-600">{status?.completed || 0}</div>
              <p className="text-xs text-muted-foreground">
                분석 완료된 영상
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">대기 중</CardTitle>
              <Clock className="h-4 w-4 text-yellow-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-yellow-600">{status?.pending || 0}</div>
              <p className="text-xs text-muted-foreground">
                분석 대기 중인 영상
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">실패</CardTitle>
              <AlertCircle className="h-4 w-4 text-red-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-red-600">{status?.failed || 0}</div>
              <p className="text-xs text-muted-foreground">
                분석 실패한 영상
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Completion Rate Progress */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5" />
                  완료율
                </CardTitle>
                <CardDescription>전체 영상 중 분석 완료 비율</CardDescription>
              </div>
              <div className="text-3xl font-bold">
                {stats?.completion_rate?.toFixed(1) || 0}%
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-2">
            <Progress value={stats?.completion_rate || 0} className="h-2" />
            <div className="flex justify-between text-sm text-muted-foreground">
              <span>{stats?.completed_videos || 0} 완료</span>
              <span>{stats?.total_videos || 0} 전체</span>
            </div>
          </CardContent>
        </Card>

        {/* Processing Status */}
        {(status?.processing || 0) > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Loader2 className="h-5 w-5 animate-spin" />
                현재 분석 중
              </CardTitle>
              <CardDescription>
                {status?.processing}개의 영상이 분석되고 있습니다
              </CardDescription>
            </CardHeader>
          </Card>
        )}

        {/* Recent Activity (Simulated) */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5" />
              최근 활동
            </CardTitle>
            <CardDescription>최근 분석 활동 내역</CardDescription>
          </CardHeader>
          <CardContent>
            {status && status.total > 0 ? (
              <div className="space-y-3">
                {status.completed > 0 && (
                  <div className="flex items-center gap-3 text-sm">
                    <CheckCircle2 className="h-4 w-4 text-green-600" />
                    <span className="flex-1">
                      <span className="font-medium">{status.completed}개 영상</span> 분석 완료
                    </span>
                    <span className="text-muted-foreground">
                      {formatDate(new Date().toISOString())}
                    </span>
                  </div>
                )}
                {status.failed > 0 && (
                  <div className="flex items-center gap-3 text-sm">
                    <AlertCircle className="h-4 w-4 text-red-600" />
                    <span className="flex-1">
                      <span className="font-medium">{status.failed}개 영상</span> 분석 실패
                    </span>
                    <span className="text-muted-foreground">
                      {formatDate(new Date().toISOString())}
                    </span>
                  </div>
                )}
                {status.pending > 0 && (
                  <div className="flex items-center gap-3 text-sm">
                    <Clock className="h-4 w-4 text-yellow-600" />
                    <span className="flex-1">
                      <span className="font-medium">{status.pending}개 영상</span> 대기 중
                    </span>
                    <span className="text-muted-foreground">
                      {formatDate(new Date().toISOString())}
                    </span>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-sm text-muted-foreground text-center py-4">
                아직 분석 활동이 없습니다
              </p>
            )}
          </CardContent>
        </Card>

        {/* Failed Videos (needs backend integration) */}
        {failedVideos.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-red-600" />
                실패한 영상 ({failedVideos.length})
              </CardTitle>
              <CardDescription>
                재시도 버튼을 클릭하여 다시 분석할 수 있습니다
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                {failedVideos.map((video) => (
                  <div
                    key={video.video_id}
                    className="flex items-center gap-3 p-3 border rounded-lg"
                  >
                    <div className="flex-1 min-w-0">
                      <p className="font-medium truncate">{video.filename}</p>
                      {video.error && (
                        <p className="text-sm text-muted-foreground truncate">
                          {video.error}
                        </p>
                      )}
                      {video.retry_count !== undefined && (
                        <p className="text-xs text-muted-foreground">
                          재시도 횟수: {video.retry_count}/3
                        </p>
                      )}
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleRetry(video.video_id, video.filename)}
                      disabled={retryingVideos.has(video.video_id)}
                      className="gap-2"
                    >
                      {retryingVideos.has(video.video_id) ? (
                        <><Loader2 className="h-3 w-3 animate-spin" />재시도 중...</>
                      ) : (
                        <><RefreshCw className="h-3 w-3" />재시도</>
                      )}
                    </Button>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </MainLayout>
  )
}
