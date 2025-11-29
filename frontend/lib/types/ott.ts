// OTT Platform Type Definitions

export interface Catalog {
  id: string;
  name: string;
  description?: string;
  tournament_count: number;
  subcatalog_count?: number;
  created_at: string;
  updated_at: string;
}

export interface SubCatalog {
  id: string;
  catalog_id: string;
  name: string;
  description?: string;
  display_order: number;
  tournament_count: number;
  file_count: number;
  created_at: string;
  updated_at: string;
}

export interface Tournament {
  id: string;
  catalog_id: string;
  name: string;
  year?: number;
  location?: string;
  start_date?: string;
  end_date?: string;
  event_count: number;
  created_at: string;
}

export interface Event {
  id: string;
  tournament_id: string;
  name: string;
  day?: number;
  session?: string;
  file_count: number;
  created_at: string;
}

export interface VideoFile {
  id: string;
  event_id: string;
  nas_path: string;
  filename: string;
  size_bytes: number;
  duration_sec: number;
  resolution?: string;
  codec?: string;
  fps?: number;
  bitrate_kbps?: number;
  analysis_status: 'pending' | 'analyzing' | 'completed' | 'failed';
  analysis_error?: string;
  analyzed_at?: string;
  hands_count: number;
  view_count: number;
  last_viewed_at?: string;
  created_at: string;
  updated_at: string;
}

export interface HandTimecode {
  id: number;
  file_id: string;
  phh_hand_id?: string;
  hand_number: number;
  start_sec: number;
  end_sec: number;
  winner?: string;
  pot_size_bb?: number;
  is_all_in: boolean;
  is_showdown: boolean;
  players: string[];
  cards_shown?: string[];
  board?: string;
  highlight_score: number;
  tags: string[];
  created_at: string;
}

export interface Player {
  name: string;
  display_name?: string;
  country?: string;
  total_hands: number;
  total_wins: number;
  total_all_ins: number;
  avg_pot_bb: number;
  first_seen_at: string;
  last_seen_at: string;
}

export interface StreamInfo {
  hls_url: string;
  dash_url?: string;
  duration_sec: number;
  resolution: string;
}

export interface SearchParams {
  q?: string;
  player?: string;
  min_pot_bb?: number;
  is_all_in?: boolean;
  tournament_id?: string;
  limit?: number;
  offset?: number;
}

export interface SearchResult {
  hands: HandTimecode[];
  total: number;
  offset: number;
  limit: number;
}

export interface PlayerStats {
  player: Player;
  tournaments_played: number;
  biggest_pot_bb: number;
  showdown_rate: number;
  all_in_rate: number;
  recent_hands: HandTimecode[];
}
