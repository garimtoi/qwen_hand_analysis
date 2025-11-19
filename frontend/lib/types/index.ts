// API Response Types

export interface Video {
  id: string
  filename: string
  file_path: string
  file_size: number
  duration?: number
  tournament_id?: string
  day?: number
  table_no?: number
  uploaded_at: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  job_id?: string
  source?: 'local' | 'gcs'
}

export interface Hand {
  // Firestore fields
  hand_id?: string
  video_id?: string
  tournament_id?: string

  // Core fields
  hand_number: number
  timestamp_start?: number
  timestamp_end?: number
  start_sec?: number  // Alternative timestamp format
  end_sec?: number    // Alternative timestamp format

  // Board and game state
  board_cards: BoardCards | string[]  // Can be either format
  players: Player[]
  pot_size?: number
  pot_size_bb?: number  // Pot in big blinds
  winner?: string
  win_method?: WinMethod
  confidence?: number
}

export interface BoardCards {
  flop?: string[]
  turn?: string
  river?: string
}

export interface Player {
  name: string
  position?: string
  hole_cards?: string[]
  actions: PlayerAction[]
  stack_size?: number
}

export interface PlayerAction {
  street: Street
  action: Action
  amount?: number
  timestamp?: number
}

export type Street = 'PREFLOP' | 'FLOP' | 'TURN' | 'RIVER'
export type Action = 'FOLD' | 'CHECK' | 'CALL' | 'BET' | 'RAISE' | 'ALL_IN'
export type WinMethod = 'SHOWDOWN' | 'FOLD'

export interface Job {
  job_id: string
  video_id: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  progress: number
  current_step: string
  hands_detected: number
  started_at: string
  completed_at?: string
  error?: string
}

// WebSocket Message Types

export interface ProgressMessage {
  type: 'progress' | 'complete' | 'error' | 'hand_detected'
  job_id: string
  status: Job['status']
  progress: number
  message: string
  hands_detected: number
  error?: string
}

// API Request Types

export interface AnalyzeVideoRequest {
  video_path: string
  tournament_id?: string
  day?: number
  table_no?: number
  use_refinement?: boolean
}

export interface AnalyzeVideoResponse {
  job_id: string
  video_id: string
  websocket_url: string
}

export interface UploadVideoRequest {
  file: File
  tournament_id?: string
  day?: number
  table_no?: number
  use_refinement?: boolean
}

// UI State Types

export interface UploadProgress {
  loaded: number
  total: number
  percentage: number
  speed?: number
}

export interface VideoFilter {
  status?: Video['status']
  tournament_id?: string
  date_from?: Date
  date_to?: Date
}

export interface HandFilter {
  player_name?: string
  min_pot_size?: number
  action_types?: Action[]
}

// Chart Data Types

export interface HandDistribution {
  hand_type: string
  count: number
  percentage: number
}

export interface PlayerStats {
  name: string
  hands_played: number
  vpip: number
  pfr: number
  total_won: number
}

export interface ActionDistribution {
  street: Street
  action: Action
  count: number
}
