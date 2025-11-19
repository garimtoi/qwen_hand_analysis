import { create } from 'zustand'
import { devtools, persist } from 'zustand/middleware'

interface UIStore {
  sidebarOpen: boolean
  currentVideoTime: number
  playbackSpeed: number
  volume: number
  isMuted: boolean
  theme: 'light' | 'dark' | 'system'

  // Actions
  toggleSidebar: () => void
  setSidebarOpen: (open: boolean) => void
  setCurrentVideoTime: (time: number) => void
  setPlaybackSpeed: (speed: number) => void
  setVolume: (volume: number) => void
  setMuted: (muted: boolean) => void
  setTheme: (theme: 'light' | 'dark' | 'system') => void
}

export const useUIStore = create<UIStore>()(
  devtools(
    persist(
      (set) => ({
        sidebarOpen: false,
        currentVideoTime: 0,
        playbackSpeed: 1.0,
        volume: 0.8,
        isMuted: false,
        theme: 'system',

        toggleSidebar: () => {
          set((state) => ({ sidebarOpen: !state.sidebarOpen }))
        },

        setSidebarOpen: (open) => {
          set({ sidebarOpen: open })
        },

        setCurrentVideoTime: (time) => {
          set({ currentVideoTime: time })
        },

        setPlaybackSpeed: (speed) => {
          set({ playbackSpeed: speed })
        },

        setVolume: (volume) => {
          set({ volume: Math.max(0, Math.min(1, volume)) })
        },

        setMuted: (muted) => {
          set({ isMuted: muted })
        },

        setTheme: (theme) => {
          set({ theme })
        },
      }),
      {
        name: 'ui-store',
        partialize: (state) => ({
          playbackSpeed: state.playbackSpeed,
          volume: state.volume,
          isMuted: state.isMuted,
          theme: state.theme,
        }),
      }
    ),
    { name: 'UIStore' }
  )
)
