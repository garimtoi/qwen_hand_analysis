# PokerVOD API Specification

## Base URL

```
http://localhost:7000
```

## Authentication

MVP does not require authentication. Future versions will use JWT tokens.

---

## Endpoints

### Health Check

#### GET /health

Basic health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-11-27T12:00:00Z",
  "service": "pokervod-api"
}
```

#### GET /health/detailed

Detailed health check with database connection status.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-11-27T12:00:00Z",
  "service": "pokervod-api",
  "checks": {
    "database": {
      "status": "healthy",
      "latency_ms": 5.2
    }
  },
  "response_time_ms": 12.4
}
```

---

### Videos

#### GET /api/v1/videos

Get paginated list of videos with optional filters.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| tournament_id | string | No | Filter by tournament ID |
| day | integer | No | Filter by day number |
| table_number | integer | No | Filter by table number |
| analysis_status | string | No | Filter by status (pending, processing, completed, failed) |
| search | string | No | Search in filename and tournament name |
| page | integer | No | Page number (default: 1) |
| page_size | integer | No | Items per page (default: 20, max: 100) |
| sort_by | string | No | Sort field (default: created_at) |
| sort_order | string | No | Sort order: asc or desc (default: desc) |

**Response:**
```json
{
  "total": 150,
  "page": 1,
  "page_size": 20,
  "total_pages": 8,
  "items": [
    {
      "id": "wsop2024_day1_table1",
      "nas_path": "/WSOP2024/Day1/table1.mp4",
      "filename": "wsop_2024_main_event_day1_table1.mp4",
      "folder_path": "/WSOP2024/Day1",
      "size_bytes": 5368709120,
      "duration_sec": 7200.5,
      "resolution": "1920x1080",
      "codec": "h264",
      "bitrate": 5000000,
      "tournament_id": "WSOP2024",
      "tournament_name": "WSOP 2024 Main Event",
      "event_name": "Main Event",
      "day": 1,
      "table_number": 1,
      "stream_date": "2024-07-15T18:00:00Z",
      "analysis_status": "completed",
      "hands_count": 127,
      "created_at": "2024-07-15T20:00:00Z",
      "updated_at": "2024-07-15T22:30:00Z",
      "stream_url": "http://localhost/hls/WSOP2024/Day1/table1.mp4/master.m3u8",
      "thumbnail_url": null
    }
  ]
}
```

#### GET /api/v1/videos/{video_id}

Get detailed video information with hands.

**Response:**
```json
{
  "id": "wsop2024_day1_table1",
  "nas_path": "/WSOP2024/Day1/table1.mp4",
  "filename": "wsop_2024_main_event_day1_table1.mp4",
  "tournament_name": "WSOP 2024 Main Event",
  "day": 1,
  "hands_count": 127,
  "stream_url": "http://localhost/hls/WSOP2024/Day1/table1.mp4/master.m3u8",
  "hands": [
    {
      "id": "hand_001",
      "video_id": "wsop2024_day1_table1",
      "hand_number": 1,
      "start_sec": 300.5,
      "end_sec": 420.2,
      "winner": "Phil Ivey",
      "pot_size_bb": 150.0,
      "is_all_in": false,
      "is_showdown": true,
      "is_highlight": true,
      "highlight_score": 8.5,
      "hand_type": "bluff",
      "players_involved": ["Phil Ivey", "Daniel Negreanu"],
      "action_summary": "3-bet pot, BTN vs BB",
      "board_cards": "As Kh Qd Jc Tc"
    }
  ]
}
```

#### GET /api/v1/videos/{video_id}/hands

Get hands for a specific video (paginated).

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| page | integer | No | Page number (default: 1) |
| page_size | integer | No | Items per page (default: 50, max: 200) |

**Response:**
```json
{
  "total": 127,
  "page": 1,
  "page_size": 50,
  "total_pages": 3,
  "items": [...]
}
```

#### GET /api/v1/videos/{video_id}/stream

Get HLS stream URL for video.

**Response:**
```json
{
  "video_id": "wsop2024_day1_table1",
  "hls_url": "http://localhost/hls/WSOP2024/Day1/table1.mp4/master.m3u8",
  "dash_url": null,
  "duration_sec": 7200.5
}
```

#### POST /api/v1/videos/{video_id}/analyze

Trigger hand analysis for a video (background task).

**Response:**
```json
{
  "status": "analyzing",
  "message": "Analysis started for video wsop2024_day1_table1",
  "video_id": "wsop2024_day1_table1"
}
```

---

### Hands

#### GET /api/v1/hands

Get list of hands with filtering.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| video_id | string | No | Filter by video ID |
| winner | string | No | Filter by winner name (partial match) |
| min_pot_bb | float | No | Minimum pot size in BB |
| max_pot_bb | float | No | Maximum pot size in BB |
| is_all_in | boolean | No | Filter all-in hands |
| is_showdown | boolean | No | Filter showdown hands |
| is_highlight | boolean | No | Filter highlighted hands |
| hand_type | string | No | Filter by hand type |
| player | string | No | Filter hands involving specific player |
| page | integer | No | Page number (default: 1) |
| page_size | integer | No | Items per page (default: 20, max: 100) |

**Response:**
```json
{
  "total": 450,
  "page": 1,
  "page_size": 20,
  "total_pages": 23,
  "items": [...]
}
```

#### GET /api/v1/hands/{hand_id}

Get hand details.

**Response:**
```json
{
  "id": "hand_001",
  "video_id": "wsop2024_day1_table1",
  "hand_number": 1,
  "start_sec": 300.5,
  "end_sec": 420.2,
  "winner": "Phil Ivey",
  "pot_size_bb": 150.0,
  "is_all_in": false,
  "is_showdown": true,
  "is_highlight": true,
  "highlight_score": 8.5,
  "hand_type": "bluff",
  "players_involved": ["Phil Ivey", "Daniel Negreanu"],
  "action_summary": "3-bet pot, BTN vs BB",
  "board_cards": "As Kh Qd Jc Tc",
  "phh_data": {...},
  "created_at": "2024-07-15T22:00:00Z",
  "duration_sec": 119.7,
  "jump_url": null
}
```

#### GET /api/v1/hands/{hand_id}/jump

Get video jump URL for hand.

**Response:**
```json
{
  "hand_id": "hand_001",
  "video_id": "wsop2024_day1_table1",
  "hls_url": "http://localhost/hls/WSOP2024/Day1/table1.mp4/master.m3u8",
  "start_sec": 300.5,
  "end_sec": 420.2,
  "jump_url": "/watch/wsop2024_day1_table1?t=300"
}
```

---

### Search

#### GET /api/v1/search

Universal search across videos, hands, tournaments, and players.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| q | string | Yes | Search query (min 2 characters) |
| tournament_id | string | No | Filter by tournament |
| player | string | No | Filter by player name |
| hand_type | string | No | Filter by hand type |
| min_pot_bb | float | No | Minimum pot size |
| max_pot_bb | float | No | Maximum pot size |
| date_from | string | No | Start date (YYYY-MM-DD) |
| date_to | string | No | End date (YYYY-MM-DD) |
| page | integer | No | Page number (default: 1) |
| page_size | integer | No | Items per page (default: 20, max: 100) |
| sort_by | string | No | Sort by: relevance, date, pot_size (default: relevance) |
| sort_order | string | No | Sort order: asc or desc (default: desc) |

**Response:**
```json
{
  "query": "phil ivey bluff",
  "total": 47,
  "page": 1,
  "page_size": 20,
  "total_pages": 3,
  "results": [
    {
      "type": "hand",
      "id": "hand_127",
      "title": "Hand #127 - Phil Ivey",
      "description": "3-bet pot, BTN vs BB",
      "thumbnail_url": null,
      "url": "/watch/wsop2024_day1_table1?t=300",
      "video_id": "wsop2024_day1_table1",
      "hand_number": 127,
      "start_sec": 300.5,
      "tournament_name": "WSOP 2024 Main Event",
      "players": ["Phil Ivey", "Daniel Negreanu"],
      "pot_size_bb": 150.0,
      "score": 15.5
    }
  ],
  "filters": {
    "player": "Phil Ivey",
    "hand_type": "bluff"
  }
}
```

#### GET /api/v1/search/autocomplete

Get autocomplete suggestions.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| q | string | Yes | Partial search query |

**Response:**
```json
{
  "query": "phil i",
  "suggestions": [
    {
      "type": "player",
      "value": "Phil Ivey",
      "label": "Phil Ivey",
      "description": "Player",
      "icon": "👤"
    },
    {
      "type": "tournament",
      "value": "WSOP 2024",
      "label": "WSOP 2024",
      "description": "Tournament",
      "icon": "🏆"
    }
  ]
}
```

#### GET /api/v1/search/tournaments

Get list of tournaments for filters.

**Response:**
```json
[
  {
    "id": "WSOP2024",
    "name": "WSOP 2024 Main Event",
    "event_count": 0,
    "video_count": 45
  }
]
```

#### GET /api/v1/search/players

Get list of players for filters.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| limit | integer | No | Max players (default: 100, max: 500) |

**Response:**
```json
[
  {
    "name": "Phil Ivey",
    "hand_count": 234,
    "tournament_count": 0
  }
]
```

#### GET /api/v1/search/hand-types

Get list of hand types for filters.

**Response:**
```json
[
  {
    "type": "bluff",
    "label": "Bluff",
    "count": 156
  },
  {
    "type": "cooler",
    "label": "Cooler",
    "count": 89
  }
]
```

---

## Error Responses

### 400 Bad Request

```json
{
  "detail": "Validation error message"
}
```

### 404 Not Found

```json
{
  "detail": "Resource not found"
}
```

### 500 Internal Server Error

```json
{
  "detail": "Internal server error"
}
```

---

## Pagination

All paginated endpoints follow this structure:

```json
{
  "total": 150,
  "page": 1,
  "page_size": 20,
  "total_pages": 8,
  "items": [...]
}
```

---

## Filtering Best Practices

1. **Combine multiple filters** for precise results
2. **Use autocomplete** for player/tournament names
3. **Sort by relevance** for search results
4. **Paginate large result sets** to improve performance

---

## Rate Limiting

Currently disabled for MVP. Future implementation will use:

- 100 requests per minute per IP
- 1000 requests per hour per IP

---

## CORS

Allowed origins for MVP:
- http://localhost:3000
- http://localhost

Production will use whitelisted domains only.
