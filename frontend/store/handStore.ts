import { create } from 'zustand'
import { devtools } from 'zustand/middleware'
import type { Hand } from '@/lib/types'
import { getHands } from '@/lib/api/client'

interface HandStore {
  hands: Hand[]
  currentHand: Hand | null
  isLoading: boolean
  error: string | null
  videoId: string | null

  // Actions
  fetchHands: (videoId: string) => Promise<void>
  setCurrentHand: (hand: Hand | null) => void
  setCurrentHandByNumber: (handNumber: number) => void
  nextHand: () => void
  previousHand: () => void
  clearHands: () => void
  clearError: () => void
}

export const useHandStore = create<HandStore>()(
  devtools(
    (set, get) => ({
      hands: [],
      currentHand: null,
      isLoading: false,
      error: null,
      videoId: null,

      fetchHands: async (videoId: string) => {
        set({ isLoading: true, error: null, videoId })
        try {
          const response = await getHands(videoId)
          set({
            hands: response.hands,
            currentHand: response.hands[0] || null,
            isLoading: false,
          })
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to fetch hands',
            isLoading: false,
          })
        }
      },

      setCurrentHand: (hand) => {
        set({ currentHand: hand })
      },

      setCurrentHandByNumber: (handNumber) => {
        const hands = get().hands
        const hand = hands.find((h) => h.hand_number === handNumber)
        if (hand) {
          set({ currentHand: hand })
        }
      },

      nextHand: () => {
        const { hands, currentHand } = get()
        if (!currentHand || hands.length === 0) return

        const currentIndex = hands.findIndex(
          (h) => h.hand_number === currentHand.hand_number
        )
        if (currentIndex < hands.length - 1) {
          set({ currentHand: hands[currentIndex + 1] })
        }
      },

      previousHand: () => {
        const { hands, currentHand } = get()
        if (!currentHand || hands.length === 0) return

        const currentIndex = hands.findIndex(
          (h) => h.hand_number === currentHand.hand_number
        )
        if (currentIndex > 0) {
          set({ currentHand: hands[currentIndex - 1] })
        }
      },

      clearHands: () => {
        set({
          hands: [],
          currentHand: null,
          videoId: null,
        })
      },

      clearError: () => {
        set({ error: null })
      },
    }),
    { name: 'HandStore' }
  )
)
