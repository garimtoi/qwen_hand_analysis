import { create } from 'zustand'
import { devtools } from 'zustand/middleware'
import type { Job, ProgressMessage } from '@/lib/types'
import { getJob } from '@/lib/api/client'

interface AnalysisStore {
  jobs: Map<string, Job>
  currentJobId: string | null
  isLoading: boolean
  error: string | null

  // Computed
  activeJobs: Job[]

  // Actions
  fetchJob: (jobId: string) => Promise<void>
  setCurrentJob: (jobId: string | null) => void
  addJob: (job: Job) => void
  updateJob: (jobId: string, updates: Partial<Job>) => void
  updateJobFromProgress: (message: ProgressMessage) => void
  removeJob: (jobId: string) => void
  clearError: () => void
}

export const useAnalysisStore = create<AnalysisStore>()(
  devtools(
    (set, get) => ({
      jobs: new Map(),
      currentJobId: null,
      isLoading: false,
      error: null,

      // Computed
      get activeJobs() {
        const jobs = Array.from(get().jobs.values())
        return jobs.filter(job => job.status === 'processing' || job.status === 'pending')
      },

      fetchJob: async (jobId: string) => {
        set({ isLoading: true, error: null })
        try {
          const job = await getJob(jobId)
          set((state) => {
            const newJobs = new Map(state.jobs)
            newJobs.set(jobId, job)
            return {
              jobs: newJobs,
              isLoading: false,
            }
          })
        } catch (error) {
          set({
            error: error instanceof Error ? error.message : 'Failed to fetch job',
            isLoading: false,
          })
        }
      },

      setCurrentJob: (jobId) => {
        set({ currentJobId: jobId })
      },

      addJob: (job) => {
        set((state) => {
          const newJobs = new Map(state.jobs)
          newJobs.set(job.job_id, job)
          return { jobs: newJobs }
        })
      },

      updateJob: (jobId, updates) => {
        set((state) => {
          const job = state.jobs.get(jobId)
          if (!job) return state

          const newJobs = new Map(state.jobs)
          newJobs.set(jobId, { ...job, ...updates })
          return { jobs: newJobs }
        })
      },

      updateJobFromProgress: (message: ProgressMessage) => {
        const { job_id, status, progress, message: stepMessage, hands_detected } = message
        get().updateJob(job_id, {
          status,
          progress,
          current_step: stepMessage,
          hands_detected,
        })
      },

      removeJob: (jobId) => {
        set((state) => {
          const newJobs = new Map(state.jobs)
          newJobs.delete(jobId)
          return {
            jobs: newJobs,
            currentJobId: state.currentJobId === jobId ? null : state.currentJobId,
          }
        })
      },

      clearError: () => {
        set({ error: null })
      },
    }),
    { name: 'AnalysisStore' }
  )
)
