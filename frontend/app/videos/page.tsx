'use client'

export const dynamic = 'force-dynamic';

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { MainLayout } from '@/components/layout/MainLayout'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useVideoStore } from '@/store/videoStore'
import { formatFileSize, formatDate } from '@/lib/utils'
import { Video, Clock, HardDrive, Cloud, Loader2, PlayCircle } from 'lucide-react'
import { analyzeGCSVideo, getGCSVideos } from '@/lib/api/client'
import { useAnalysisStore } from '@/store/analysisStore'
import { AnalysisProgress } from '@/components/features/analysis/AnalysisProgress'

export default function VideosPage() {
  const router = useRouter()
  const { videos, isLoading, error, fetchVideos } = useVideoStore()
  const { activeJobs } = useAnalysisStore()
  const [analyzingVideos, setAnalyzingVideos] = useState<Set<string>>(new Set())
  const [currentJobId, setCurrentJobId] = useState<string | null>(null)

  useEffect(() => {
    fetchVideos()
  }, [fetchVideos])

  const handleAnalyze = async (gcs_uri: string, filename: string) => {
    try {
      setAnalyzingVideos(prev => new Set(prev).add(gcs_uri))

      const response = await analyzeGCSVideo(gcs_uri, {
        tournament_id: 'wsop_archive',
        day: 1,
        table_no: 1
      })

      setCurrentJobId(response.job_id)

      // Navigate to video detail once analysis starts
      setTimeout(() => {
        router.push(`/videos/${response.video_id}`)
      }, 2000)

    } catch (error) {
      console.error('Failed to start analysis:', error)
      setAnalyzingVideos(prev => {
        const next = new Set(prev)
        next.delete(gcs_uri)
        return next
      })
    }
  }

  const handleAnalysisComplete = (videoId: string) => {
    router.push(`/videos/${videoId}`)
  }

  return (
    <MainLayout>
      <div className="container py-8 space-y-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold tracking-tight mb-2">GCS 영상 목록</h1>
            <p className="text-lg text-muted-foreground">
              Google Cloud Storage의 영상을 분석하고 결과를 확인하세요
            </p>
          </div>
          <Button variant="outline" onClick={() => fetchVideos()} className="gap-2">
            <Cloud className="h-4 w-4" />
            새로고침
          </Button>
        </div>

        {error && (
          <Card className="border-destructive">
            <CardContent className="pt-6">
              <p className="text-destructive">{error}</p>
            </CardContent>
          </Card>
        )}

        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          </div>
        ) : videos.length === 0 ? (
          <Card>
            <CardContent className="flex flex-col items-center justify-center py-12">
              <Cloud className="h-12 w-12 text-muted-foreground mb-4" />
              <p className="text-lg font-medium mb-2">GCS에 영상이 없습니다</p>
              <p className="text-sm text-muted-foreground mb-4">
                Google Cloud Storage에 영상을 업로드한 후 새로고침하세요
              </p>
              <Button onClick={() => fetchVideos()} variant="outline">
                <Cloud className="h-4 w-4 mr-2" />
                새로고침
              </Button>
            </CardContent>
          </Card>
        ) : (
          <>
            {currentJobId && (
              <AnalysisProgress
                jobId={currentJobId}
                onComplete={handleAnalysisComplete}
                onError={() => setCurrentJobId(null)}
              />
            )}
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {videos.map((video) => {
                const isAnalyzing = analyzingVideos.has(video.file_path)
                const hasResults = video.status === 'completed'

                return (
                  <Card key={video.id} className="h-full">
                    <CardHeader>
                      <div className="flex items-start justify-between gap-2">
                        <CardTitle className="text-lg truncate">
                          {video.filename}
                        </CardTitle>
                        {video.source === 'gcs' && (
                          <Badge variant="outline">
                            <Cloud className="h-3 w-3 mr-1" />
                            GCS
                          </Badge>
                        )}
                      </div>
                      <CardDescription className="flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {formatDate(video.uploaded_at)}
                      </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      <div className="flex items-center gap-2 text-sm text-muted-foreground">
                        <HardDrive className="h-4 w-4" />
                        {formatFileSize(video.file_size)}
                      </div>

                      <div className="flex gap-2">
                        {hasResults ? (
                          <Link href={`/videos/${video.id}`} className="flex-1">
                            <Button variant="outline" className="w-full gap-2">
                              <PlayCircle className="h-4 w-4" />
                              결과 보기
                            </Button>
                          </Link>
                        ) : (
                          <Button
                            onClick={() => handleAnalyze(video.file_path, video.filename)}
                            disabled={isAnalyzing}
                            className="flex-1 gap-2"
                          >
                            {isAnalyzing ? (
                              <>
                                <Loader2 className="h-4 w-4 animate-spin" />
                                분석 중...
                              </>
                            ) : (
                              <>
                                <PlayCircle className="h-4 w-4" />
                                분석 시작
                              </>
                            )}
                          </Button>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                )
              })}
            </div>
          </>
        )}
      </div>
    </MainLayout>
  )
}
