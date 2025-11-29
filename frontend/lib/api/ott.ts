// OTT Platform API Client

import type {
  Catalog,
  SubCatalog,
  Tournament,
  Event,
  VideoFile,
  HandTimecode,
  Player,
  StreamInfo,
  SearchParams,
  SearchResult,
  PlayerStats,
} from '../types/ott';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5001';

// Helper function for API calls
async function apiCall<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${endpoint}`;

  try {
    const response = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options?.headers,
      },
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || `API error: ${response.status}`);
    }

    return response.json();
  } catch (error) {
    console.error(`API call failed: ${endpoint}`, error);
    throw error;
  }
}

// Catalog APIs
export async function fetchCatalogs(): Promise<Catalog[]> {
  return apiCall<Catalog[]>('/ott/catalogs');
}

export async function fetchCatalog(id: string): Promise<Catalog> {
  return apiCall<Catalog>(`/ott/catalogs/${id}`);
}

export async function fetchTournaments(catalogId: string): Promise<Tournament[]> {
  return apiCall<Tournament[]>(`/ott/catalogs/${catalogId}/tournaments`);
}

export async function fetchCatalogFiles(
  catalogId: string,
  limit: number = 12,
  offset: number = 0
): Promise<{ catalog_id: string; files: VideoFile[]; total: number }> {
  return apiCall(`/ott/catalogs/${catalogId}/files?limit=${limit}&offset=${offset}`);
}

export async function fetchSubCatalogs(catalogId: string): Promise<SubCatalog[]> {
  return apiCall<SubCatalog[]>(`/ott/catalogs/${catalogId}/subcatalogs`);
}

// SubCatalog APIs
export async function fetchSubCatalog(id: string): Promise<SubCatalog> {
  return apiCall<SubCatalog>(`/ott/subcatalogs/${id}`);
}

export async function fetchSubCatalogTournaments(subcatalogId: string): Promise<Tournament[]> {
  return apiCall<Tournament[]>(`/ott/subcatalogs/${subcatalogId}/tournaments`);
}

export async function fetchSubCatalogFiles(
  subcatalogId: string,
  limit: number = 12,
  offset: number = 0
): Promise<{ subcatalog_id: string; files: VideoFile[]; total: number }> {
  return apiCall(`/ott/subcatalogs/${subcatalogId}/files?limit=${limit}&offset=${offset}`);
}

// Tournament APIs
export async function fetchTournament(id: string): Promise<Tournament> {
  return apiCall<Tournament>(`/ott/tournaments/${id}`);
}

export async function fetchEvents(tournamentId: string): Promise<Event[]> {
  return apiCall<Event[]>(`/ott/tournaments/${tournamentId}/events`);
}

// Event APIs
export async function fetchEvent(id: string): Promise<Event> {
  return apiCall<Event>(`/ott/events/${id}`);
}

export async function fetchFiles(eventId: string): Promise<VideoFile[]> {
  return apiCall<VideoFile[]>(`/ott/events/${eventId}/files`);
}

// File APIs
export async function fetchFile(id: string): Promise<VideoFile> {
  return apiCall<VideoFile>(`/ott/files/${id}`);
}

export async function fetchStreamInfo(fileId: string): Promise<StreamInfo> {
  const result = await apiCall<StreamInfo>(`/ott/files/${fileId}/stream`);

  // Convert relative URL to full backend URL if needed
  // hls_url from backend may be "/ott/files/{id}/video" which needs API_BASE prefix
  if (result.hls_url && result.hls_url.startsWith('/')) {
    result.hls_url = `${API_BASE}${result.hls_url}`;
  }

  return result;
}

export async function fetchFileHands(fileId: string): Promise<HandTimecode[]> {
  return apiCall<HandTimecode[]>(`/ott/files/${fileId}/hands`);
}

export async function triggerAnalysis(fileId: string): Promise<{ job_id: string }> {
  return apiCall<{ job_id: string }>(`/ott/files/${fileId}/analyze`, {
    method: 'POST',
  });
}

// Hand APIs
export async function fetchHand(id: string): Promise<HandTimecode> {
  return apiCall<HandTimecode>(`/ott/hands/${id}`);
}

// Search APIs
export async function searchHands(params: SearchParams): Promise<SearchResult> {
  const queryParams = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null) {
      queryParams.append(key, String(value));
    }
  });

  return apiCall<SearchResult>(`/ott/search?${queryParams.toString()}`);
}

// Highlight APIs
export async function fetchHighlights(
  limit: number = 20,
  minScore: number = 0.8
): Promise<HandTimecode[]> {
  return apiCall<HandTimecode[]>(
    `/ott/highlights?limit=${limit}&min_score=${minScore}`
  );
}

// Player APIs
export async function fetchPlayers(
  limit: number = 50,
  offset: number = 0
): Promise<Player[]> {
  return apiCall<Player[]>(`/ott/players?limit=${limit}&offset=${offset}`);
}

export async function fetchPlayerHands(
  playerName: string,
  limit: number = 50,
  offset: number = 0
): Promise<HandTimecode[]> {
  return apiCall<HandTimecode[]>(
    `/ott/players/${encodeURIComponent(playerName)}/hands?limit=${limit}&offset=${offset}`
  );
}

export async function fetchPlayerStats(playerName: string): Promise<PlayerStats> {
  return apiCall<PlayerStats>(
    `/ott/players/${encodeURIComponent(playerName)}/stats`
  );
}
