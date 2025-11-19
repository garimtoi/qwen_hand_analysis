import { create } from 'zustand'
import { devtools } from 'zustand/middleware'
import type { Video } from '@/lib/types'
import { getVideos, getVideo } from '@/lib/api/client'

interface VideoStore {
  videos: Video[]
  currentVideo: Video | null
  isLoading: boolean
  error: string | null

  // Actions
  fetchVideos: () => Promise<void>
  fetchVideo: (id: string) => Promise<void>
  setCurrentVideo: (video: Video | null) => void
  addVideo: (video: Video) => void
  updateVideo: (id: string, updates: Partial<Video>) => void
  removeVideo: (id: string) => void
  clearError: () => void
}

export const useVideoStore = create<VideoStore>()(
  devtools(
    (set, get) => ({
      videos: [],
      currentVideo: null,
      isLoading: false,
      error: null,

      fetchVideos: async () => {
        set({ isLoading: true, error: null })
        try {
          const videos = await getVideos()
          set({ videos, isLoading: false })
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to fetch videos',
            isLoading: false,
          })
        }
      },

      fetchVideo: async (id: string) => {
        set({ isLoading: true, error: null })
        try {
          const video = await getVideo(id)
          set({
            currentVideo: video,
            isLoading: false,
          })
          // Update in videos array if exists
          const videos = get().videos
          const index = videos.findIndex((v) => v.id === id)
          if (index !== -1) {
            const newVideos = [...videos]
            newVideos[index] = video
            set({ videos: newVideos })
          }
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to fetch video',
            isLoading: false,
          })
        }
      },

      setCurrentVideo: (video) => {
        set({ currentVideo: video })
      },

      addVideo: (video) => {
        set((state) => ({
          videos: [video, ...state.videos],
        }))
      },

      updateVideo: (id, updates) => {
        set((state) => ({
          videos: state.videos.map((v) =>
            v.id === id ? { ...v, ...updates } : v
          ),
          currentVideo:
            state.currentVideo?.id === id
              ? { ...state.currentVideo, ...updates }
              : state.currentVideo,
        }))
      },

      removeVideo: (id) => {
        set((state) => ({
          videos: state.videos.filter((v) => v.id !== id),
          currentVideo:
            state.currentVideo?.id === id ? null : state.currentVideo,
        }))
      },

      clearError: () => {
        set({ error: null })
      },
    }),
    { name: 'VideoStore' }
  )
)
