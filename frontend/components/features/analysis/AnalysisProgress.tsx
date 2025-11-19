'use client'

import { useEffect, useState } from 'react'
import { CheckCircle2, XCircle, Loader2, Target } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { useWebSocket } from '@/lib/hooks/useWebSocket'
import { useAnalysisStore } from '@/store/analysisStore'
import type { ProgressMessage } from '@/lib/types'

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000'

interface AnalysisProgressProps {
  jobId: string
  onComplete?: (videoId: string) => void
  onError?: (error: string) => void
}

export function AnalysisProgress({
  jobId,
  onComplete,
  onError,
}: AnalysisProgressProps) {
  const [videoId, setVideoId] = useState<string | null>(null)
  const { updateJobFromProgress } = useAnalysisStore()

  const handleMessage = (message: ProgressMessage) => {
    console.log('Progress update:', message)

    // Update job in store
    updateJobFromProgress(message)

    // Store video ID
    if (!videoId && message.job_id) {
      // We'll get video_id from the job endpoint
      // For now, we can extract it from the message if available
      setVideoId(message.job_id)
    }

    // Handle completion
    if (message.type === 'complete' && message.status === 'completed') {
      onComplete?.(videoId || message.job_id)
    }

    // Handle error
    if (message.type === 'error' || message.status === 'failed') {
      onError?.(message.error || 'Analysis failed')
    }
  }

  const { data, isConnected, error: wsError } = useWebSocket(
    `${WS_URL}/ws/progress/${jobId}`,
    {
      onMessage: handleMessage,
      reconnect: true,
      reconnectAttempts: 5,
    }
  )

  const status = data?.status || 'pending'
  const progress = data?.progress || 0
  const message = data?.message || 'Connecting...'
  const handsDetected = data?.hands_detected || 0

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>분석 진행 상황</CardTitle>
            <CardDescription>AI가 영상을 분석하고 있습니다</CardDescription>
          </div>
          <StatusBadge status={status} isConnected={isConnected} />
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {wsError && (
          <Alert variant="destructive">
            <AlertDescription>
              연결 오류: WebSocket 연결에 실패했습니다
            </AlertDescription>
          </Alert>
        )}

        <div className="space-y-2">
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">{message}</span>
            <span className="font-medium">{Math.round(progress)}%</span>
          </div>
          <Progress value={progress} />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div className="flex items-center gap-2 p-3 rounded-lg bg-muted">
            <Target className="h-5 w-5 text-primary" />
            <div>
              <p className="text-xs text-muted-foreground">검출된 핸드</p>
              <p className="text-lg font-bold">{handsDetected}</p>
            </div>
          </div>

          <div className="flex items-center gap-2 p-3 rounded-lg bg-muted">
            <Loader2
              className={`h-5 w-5 ${
                status === 'processing' ? 'animate-spin text-primary' : 'text-muted-foreground'
              }`}
            />
            <div>
              <p className="text-xs text-muted-foreground">상태</p>
              <p className="text-lg font-bold capitalize">{getStatusText(status)}</p>
            </div>
          </div>
        </div>

        {status === 'completed' && (
          <Alert>
            <CheckCircle2 className="h-4 w-4 text-green-500" />
            <AlertDescription>
              분석이 완료되었습니다! {handsDetected}개의 핸드가 검출되었습니다.
            </AlertDescription>
          </Alert>
        )}

        {status === 'failed' && data?.error && (
          <Alert variant="destructive">
            <XCircle className="h-4 w-4" />
            <AlertDescription>
              분석 실패: {data.error}
            </AlertDescription>
          </Alert>
        )}
      </CardContent>
    </Card>
  )
}

function StatusBadge({
  status,
  isConnected,
}: {
  status: string
  isConnected: boolean
}) {
  if (!isConnected) {
    return <Badge variant="outline">연결 중...</Badge>
  }

  switch (status) {
    case 'completed':
      return (
        <Badge className="bg-green-500">
          <CheckCircle2 className="h-3 w-3 mr-1" />
          완료
        </Badge>
      )
    case 'failed':
      return (
        <Badge variant="destructive">
          <XCircle className="h-3 w-3 mr-1" />
          실패
        </Badge>
      )
    case 'processing':
      return (
        <Badge className="bg-blue-500">
          <Loader2 className="h-3 w-3 mr-1 animate-spin" />
          처리 중
        </Badge>
      )
    default:
      return <Badge variant="secondary">대기 중</Badge>
  }
}

function getStatusText(status: string): string {
  switch (status) {
    case 'pending':
      return '대기 중'
    case 'processing':
      return '처리 중'
    case 'completed':
      return '완료'
    case 'failed':
      return '실패'
    default:
      return status
  }
}
