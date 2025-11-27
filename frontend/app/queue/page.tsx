'use client'

export const dynamic = 'force-dynamic';

import { useEffect, useState } from 'react'
import { MainLayout } from '@/components/layout/MainLayout'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  scanUnanalyzedVideos,
  queueBatchAnalysis,
  getGCSVideos
} from '@/lib/api/client'
import { formatFileSize, formatDate } from '@/lib/utils'
import {
  Search,
  PlayCircle,
  Loader2,
  CheckCircle2,
  Clock,
  AlertCircle,
  HardDrive,
  Cloud
} from 'lucide-react'

type VideoStatus = 'all' | 'pending' | 'processing' | 'completed' | 'failed'

interface GCSVideoItem {
  filename: string
  gcs_uri: string
  size_mb: number
  updated_at: string
  status?: string
}

export default function QueuePage() {
  const [videos, setVideos] = useState<GCSVideoItem[]>([])
  const [unanalyzedVideos, setUnanalyzedVideos] = useState<string[]>([])
  const [selectedVideos, setSelectedVideos] = useState<Set<string>>(new Set())
  const [isScanning, setIsScanning] = useState(false)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [statusFilter, setStatusFilter] = useState<VideoStatus>('all')
  const [scanResult, setScanResult] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  // Load GCS videos on mount
  useEffect(() => {
    loadVideos()
  }, [])

  const loadVideos = async () => {
    try {
      setIsLoading(true)
      setError(null)
      const response = await getGCSVideos()
      setVideos(response.videos)
    } catch (err: any) {
      setError(err.message || 'Failed to load videos')
    } finally {
      setIsLoading(false)
    }
  }

  const handleScanUnanalyzed = async () => {
    try {
      setIsScanning(true)
      setError(null)
      setScanResult(null)

      const response = await scanUnanalyzedVideos()
      setUnanalyzedVideos(response.unanalyzed_videos)
      setScanResult(`발견: ${response.unanalyzed_count}개의 미분석 영상`)

      // Mark videos as unanalyzed
      setVideos(prev => prev.map(v => ({
        ...v,
        status: response.unanalyzed_videos.includes(v.gcs_uri) ? 'pending' : 'completed'
      })))
    } catch (err: any) {
      setError(err.message || 'Scan failed')
    } finally {
      setIsScanning(false)
    }
  }

  const handleAnalyzeSelected = async () => {
    if (selectedVideos.size === 0) {
      setError('선택된 영상이 없습니다')
      return
    }

    try {
      setIsAnalyzing(true)
      setError(null)

      const response = await queueBatchAnalysis({
        gcs_uris: Array.from(selectedVideos),
        tournament_id: 'wsop_archive',
        priority: 0
      })

      setScanResult(`배치 분석 시작: ${response.batch_id} (${response.total_videos}개 영상)`)
      setSelectedVideos(new Set())

      // Reload to update status
      setTimeout(loadVideos, 1000)
    } catch (err: any) {
      setError(err.message || 'Batch analysis failed')
    } finally {
      setIsAnalyzing(false)
    }
  }

  const toggleVideoSelection = (gcs_uri: string) => {
    setSelectedVideos(prev => {
      const next = new Set(prev)
      if (next.has(gcs_uri)) {
        next.delete(gcs_uri)
      } else {
        next.add(gcs_uri)
      }
      return next
    })
  }

  const toggleSelectAll = () => {
    if (selectedVideos.size === filteredVideos.length) {
      setSelectedVideos(new Set())
    } else {
      setSelectedVideos(new Set(filteredVideos.map(v => v.gcs_uri)))
    }
  }

  const filteredVideos = videos.filter(v => {
    if (statusFilter === 'all') return true
    return v.status === statusFilter
  })

  const getStatusBadge = (status?: string) => {
    switch (status) {
      case 'pending':
        return <Badge variant="outline" className="gap-1"><Clock className="h-3 w-3" />대기 중</Badge>
      case 'processing':
        return <Badge variant="secondary" className="gap-1"><Loader2 className="h-3 w-3 animate-spin" />분석 중</Badge>
      case 'completed':
        return <Badge variant="default" className="gap-1"><CheckCircle2 className="h-3 w-3" />완료</Badge>
      case 'failed':
        return <Badge variant="destructive" className="gap-1"><AlertCircle className="h-3 w-3" />실패</Badge>
      default:
        return <Badge variant="outline">알 수 없음</Badge>
    }
  }

  return (
    <MainLayout>
      <div className="container py-8 space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold tracking-tight mb-2">배치 분석 큐</h1>
            <p className="text-lg text-muted-foreground">
              GCS 영상을 스캔하고 배치로 분석하세요
            </p>
          </div>
          <div className="flex gap-2">
            <Button
              variant="outline"
              onClick={handleScanUnanalyzed}
              disabled={isScanning}
              className="gap-2"
            >
              {isScanning ? (
                <><Loader2 className="h-4 w-4 animate-spin" />스캔 중...</>
              ) : (
                <><Search className="h-4 w-4" />미분석 영상 스캔</>
              )}
            </Button>
            <Button
              onClick={handleAnalyzeSelected}
              disabled={isAnalyzing || selectedVideos.size === 0}
              className="gap-2"
            >
              {isAnalyzing ? (
                <><Loader2 className="h-4 w-4 animate-spin" />분석 중...</>
              ) : (
                <><PlayCircle className="h-4 w-4" />선택 영상 분석 ({selectedVideos.size})</>
              )}
            </Button>
          </div>
        </div>

        {/* Scan Result / Error */}
        {scanResult && (
          <Alert>
            <CheckCircle2 className="h-4 w-4" />
            <AlertDescription>{scanResult}</AlertDescription>
          </Alert>
        )}

        {error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {/* Status Filter */}
        <div className="flex gap-2">
          {(['all', 'pending', 'processing', 'completed', 'failed'] as VideoStatus[]).map(status => (
            <Button
              key={status}
              variant={statusFilter === status ? 'default' : 'outline'}
              size="sm"
              onClick={() => setStatusFilter(status)}
            >
              {status === 'all' ? '전체' :
               status === 'pending' ? '대기 중' :
               status === 'processing' ? '분석 중' :
               status === 'completed' ? '완료' : '실패'}
            </Button>
          ))}
        </div>

        {/* Video List */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>영상 목록 ({filteredVideos.length}개)</CardTitle>
              {filteredVideos.length > 0 && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={toggleSelectAll}
                >
                  {selectedVideos.size === filteredVideos.length ? '전체 선택 해제' : '전체 선택'}
                </Button>
              )}
            </div>
            <CardDescription>
              선택한 영상을 배치로 분석할 수 있습니다
            </CardDescription>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
              </div>
            ) : filteredVideos.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
                <Cloud className="h-12 w-12 mb-4" />
                <p className="text-lg font-medium mb-2">
                  {statusFilter === 'all' ? 'GCS에 영상이 없습니다' : `${statusFilter} 상태의 영상이 없습니다`}
                </p>
                <p className="text-sm mb-4">
                  미분석 영상을 스캔하거나 GCS에 영상을 업로드하세요
                </p>
                <Button variant="outline" onClick={loadVideos}>
                  새로고침
                </Button>
              </div>
            ) : (
              <div className="space-y-2">
                {filteredVideos.map((video) => (
                  <div
                    key={video.gcs_uri}
                    className="flex items-center gap-3 p-4 border rounded-lg hover:bg-accent/50 transition-colors"
                  >
                    <Checkbox
                      checked={selectedVideos.has(video.gcs_uri)}
                      onCheckedChange={() => toggleVideoSelection(video.gcs_uri)}
                    />
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <p className="font-medium truncate">{video.filename}</p>
                        {getStatusBadge(video.status)}
                      </div>
                      <div className="flex items-center gap-4 text-sm text-muted-foreground">
                        <span className="flex items-center gap-1">
                          <HardDrive className="h-3 w-3" />
                          {video.size_mb.toFixed(2)} MB
                        </span>
                        <span className="flex items-center gap-1">
                          <Clock className="h-3 w-3" />
                          {formatDate(video.updated_at)}
                        </span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </MainLayout>
  )
}
