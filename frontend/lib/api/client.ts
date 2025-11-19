import type {
  Video,
  Hand,
  Job,
  AnalyzeVideoRequest,
  AnalyzeVideoResponse,
} from '@/lib/types'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public data?: any
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function fetchApi<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const url = `${API_URL}${endpoint}`

  try {
    const response = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options?.headers,
      },
    })

    if (!response.ok) {
      const error = await response.json().catch(() => ({
        detail: response.statusText,
      }))
      throw new ApiError(
        response.status,
        error.detail || 'An error occurred',
        error
      )
    }

    return response.json()
  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }
    throw new ApiError(0, 'Network error', error)
  }
}

// Health Check
export async function checkHealth(): Promise<{
  status: string
  gemini_api: string
}> {
  return fetchApi('/health')
}

// Video Operations
export async function getVideos(): Promise<Video[]> {
  // Fetch from both local and GCS
  const [localResponse, gcsResponse] = await Promise.allSettled([
    fetchApi<{ total_count: number; videos: Video[] }>('/api/videos'),
    fetchApi<{ bucket: string; total_count: number; videos: Array<{filename: string; gcs_uri: string; size_mb: number; updated_at: string}> }>('/api/gcs-videos')
  ])

  const localVideos = localResponse.status === 'fulfilled' ? localResponse.value.videos : []

  // Convert GCS videos to Video format if successful
  const gcsVideos: Video[] = gcsResponse.status === 'fulfilled'
    ? gcsResponse.value.videos.map(v => ({
        id: v.filename.replace(/\.[^.]+$/, ''), // Remove extension
        filename: v.filename,
        file_path: v.gcs_uri,
        file_size: Math.round(v.size_mb * 1024 * 1024), // MB to bytes
        uploaded_at: v.updated_at || new Date().toISOString(),
        status: 'pending' as const,
        source: 'gcs' as const
      }))
    : []

  return [...localVideos, ...gcsVideos]
}

export async function getVideo(videoId: string): Promise<Video> {
  return fetchApi(`/api/videos/${videoId}`)
}

export async function analyzeVideo(
  request: AnalyzeVideoRequest
): Promise<AnalyzeVideoResponse> {
  return fetchApi('/api/analyze', {
    method: 'POST',
    body: JSON.stringify(request),
  })
}

// GCS-based analysis (replaces local upload)
export async function analyzeGCSVideo(
  gcs_uri: string,
  metadata?: {
    tournament_id?: string
    day?: number
    table_no?: number
  }
): Promise<{ job_id: string; video_id: string }> {
  return fetchApi('/api/analyze-gcs', {
    method: 'POST',
    body: JSON.stringify({
      gcs_uri,
      ...metadata
    }),
  })
}

// Job Operations
export async function getJob(jobId: string): Promise<Job> {
  return fetchApi(`/api/jobs/${jobId}`)
}

// Hand Operations
export async function getHands(videoId: string): Promise<{
  video_id: string
  hands: Hand[]
  total_hands: number
  file_path: string
}> {
  return fetchApi(`/api/hands/${videoId}`)
}

// Firestore-based API functions
export async function getVideoMetadata(videoId: string): Promise<Video> {
  return fetchApi(`/api/videos/${videoId}`)
}

export async function getVideoHands(videoId: string): Promise<Hand[]> {
  const response = await fetchApi<{ hands: Hand[] }>(`/api/videos/${videoId}/hands`)
  return response.hands
}

export async function getHandDetail(handId: string): Promise<Hand> {
  return fetchApi(`/api/hands/${handId}`)
}

// GCS video list
export async function getGCSVideos(): Promise<{
  bucket: string
  total_count: number
  videos: Array<{
    filename: string
    gcs_uri: string
    size_mb: number
    updated_at: string
  }>
}> {
  return fetchApi('/api/gcs-videos')
}

export { ApiError }
