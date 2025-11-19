# Firestore Database Schema Design

| Document Info | Details |
| :--- | :--- |
| **Project** | Qwen Hand Analysis - Poker Video Analyzer |
| **Database** | Google Cloud Firestore (NoSQL) |
| **Version** | 1.0.0 |
| **Created** | 2025-11-19 |
| **Purpose** | Define collections, indexes, and security rules for poker analysis data |

---

## 1. System Architecture Overview

### 1.1 Data Flow Architecture

```
[Video Upload] → [FastAPI Server] → [Gemini Analysis]
       ↓                ↓                    ↓
    [GCS Storage]   [Job Queue]      [Firestore DB]
                        ↓                    ↓
                  [WebSocket Updates]  [Client Query]
```

### 1.2 Storage Strategy

- **Firestore**: Primary database for structured data (metadata, hands, players, jobs)
- **Google Cloud Storage**: Video files and cached analysis
- **In-Memory Cache**: Redis (future) for hot data and real-time updates

### 1.3 Design Principles

1. **Denormalization**: Optimize for read performance over write efficiency
2. **Document-Oriented**: Each hand is self-contained with all necessary data
3. **Scalability**: Horizontal scaling through collection partitioning
4. **Real-time Updates**: Leverage Firestore real-time listeners for live progress

---

## 2. Collection Schemas

### 2.1 Collection: `videos`

**Purpose**: Store video metadata, processing status, and tournament information

**Document ID**: `video_{uuid}` (e.g., `video_a1b2c3d4`)

```typescript
interface VideoDocument {
  // Primary Identifiers
  video_id: string;              // PK: "video_a1b2c3d4"
  original_filename: string;     // "WSOP_2024_Day7_Table3.mp4"
  upload_path: string;           // "uploads/2024/11/video_a1b2c3d4.mp4"

  // Cloud Storage References (Phase 6)
  gcs_uri?: string;              // "gs://poker-analysis/videos/..."
  gcs_proxy_uri?: string;        // "gs://poker-analysis/proxy/..." (720p version)

  // Tournament Information
  tournament: {
    id: string;                  // "WSOP_2024_MAIN"
    name: string;                // "WSOP 2024 Main Event"
    event_name: string;          // "Main Event"
    series: string;              // "WSOP Las Vegas"
    year: number;                // 2024 (indexed for year filtering)
    day: number;                 // 7
    table_no: number;            // 3
    stage?: string;              // "Final Table" | "Day 1" | "Heads-up"
  };

  // Technical Specifications
  specs: {
    duration_sec: number;        // 3600
    file_size_bytes: number;     // 1500000000
    format: string;              // "mp4"
    codec?: string;              // "h264"
    resolution: string;          // "1920x1080"
    fps?: number;                // 30
    bitrate?: number;            // 5000000 (bps)
  };

  // Processing Status (JobService integration)
  processing: {
    status: "UPLOADED" | "QUEUED" | "ANALYZING" | "COMPLETED" | "FAILED";
    progress: number;            // 0-100
    current_step?: string;       // "Uploading to Gemini..."
    error_message?: string;      // Error details if failed
    retry_count?: number;        // Number of retry attempts

    // Job tracking
    job_id?: string;             // "job_xyz789"
    started_at?: Timestamp;      // Processing start time
    completed_at?: Timestamp;    // Processing end time

    // Results summary
    hands_count?: number;        // Total hands detected
    confidence_avg?: number;     // Average confidence score
    processing_time_sec?: number; // Total processing duration
  };

  // Gemini Cache Metadata (Performance optimization)
  cache: {
    gemini_file_uri?: string;    // Gemini File API URI
    context_cache_id?: string;   // Context cache identifier
    cache_expires_at?: Timestamp; // Cache expiration time
    cache_token_count?: number;  // Cached tokens for cost tracking
  };

  // Cost Tracking
  cost: {
    upload_tokens?: number;      // Tokens for upload
    analysis_tokens?: number;    // Tokens for analysis
    total_cost_usd?: number;     // Total cost in USD
  };

  // Timestamps
  created_at: Timestamp;         // Document creation
  updated_at: Timestamp;         // Last modification
  analyzed_at?: Timestamp;       // Analysis completion

  // Metadata
  created_by?: string;           // User ID (future auth)
  tags?: string[];               // ["High Stakes", "Final Table", "Featured"]
  is_public: boolean;            // Public visibility flag
  view_count?: number;           // Analytics counter
}
```

### 2.2 Collection: `hands`

**Purpose**: Store detailed poker hand analysis results

**Document ID**: `h_{video_id}_{hand_number}` (e.g., `h_video_a1b2c3d4_001`)

```typescript
interface HandDocument {
  // Primary Identifiers
  hand_id: string;               // PK: "h_video_a1b2c3d4_001"
  video_id: string;              // FK → videos.video_id (indexed)
  hand_number: number;           // Sequential: 1, 2, 3...

  // Timeline Information
  timeline: {
    start_sec: number;           // 20.5 (float precision)
    end_sec: number;             // 125.0
    duration_sec: number;        // 104.5 (calculated)

    // Key moment timestamps for UI markers
    key_moments: {
      preflop_sec?: number;      // 20.5
      flop_sec?: number;         // 45.0
      turn_sec?: number;         // 65.0
      river_sec?: number;        // 85.0
      showdown_sec?: number;     // 120.0
    };
  };

  // Board Cards (Community Cards)
  board: {
    flop: string[];              // ["Ah", "Kd", "7c"]
    turn: string[];              // ["2d"]
    river: string[];             // ["5s"]
    full_board?: string[];       // ["Ah", "Kd", "7c", "2d", "5s"] (denormalized)
  };

  // Player Information (Denormalized for query performance)
  players: Array<{
    // Identity
    name: string;                // "Daniel Negreanu" (normalized)
    display_name?: string;       // "D. Negreanu" (as shown on screen)
    player_id?: string;          // FK → players.player_id (optional)
    seat_number?: number;        // 1-9
    position?: string;           // "BTN" | "SB" | "BB" | "UTG" | "UTG+1" | "MP" | "CO"

    // Cards
    hole_cards?: string[];       // ["As", "Ks"] (when shown)
    hand_shown: boolean;         // Whether cards were revealed

    // Stack Information (with BB notation)
    stack: {
      chips?: number;            // 150000
      bb?: number;               // 150.0 (stack in big blinds)
      display?: string;          // "150,000 (150 bb)" (formatted)
    };

    // Actions per street
    actions?: Array<{
      street: "PREFLOP" | "FLOP" | "TURN" | "RIVER";
      action: "FOLD" | "CHECK" | "CALL" | "BET" | "RAISE" | "ALL-IN";
      amount?: {
        chips: number;           // 10000
        bb: number;              // 10.0
        display: string;         // "10,000 (10 bb)"
      };
      timestamp_sec?: number;    // 25.5
      pot_after?: number;        // Pot size after action
    }>;

    // Results
    is_winner: boolean;          // Won the hand
    win_amount?: {
      chips: number;             // 45000
      bb: number;                // 45.0
      display: string;           // "45,000 (45 bb)"
    };
    hand_rank?: string;          // "Full House, Kings over Twos"
    eliminated?: boolean;        // Knocked out in this hand
  }>;

  // Pot Information
  pot: {
    // Preflop pot (blinds + antes)
    preflop: {
      chips: number;             // 3000
      bb: number;                // 3.0
      display: string;           // "3,000 (3 bb)"
    };

    // Final pot
    total: {
      chips: number;             // 45000
      bb: number;                // 45.0
      display: string;           // "45,000 (45 bb)"
    };

    // Side pots (if any)
    side_pots?: Array<{
      amount_chips: number;
      amount_bb: number;
      eligible_players: string[];
    }>;
  };

  // Game Context
  context: {
    blind_level: string;         // "500/1000"
    big_blind: number;           // 1000
    small_blind: number;         // 500
    ante?: number;               // 100
    stage?: string;              // "Final Table" | "Bubble" | "ITM"
    players_remaining?: number;  // 9
    average_stack_bb?: number;   // 75.0
  };

  // Hand Results
  result: {
    winner: string;              // "Daniel Negreanu"
    winners?: string[];          // Multiple winners for split pot
    win_method: "showdown" | "fold" | "uncalled";
    winning_hand?: string;       // "Ace-high flush"
    winning_cards?: string[];    // ["As", "Ks", "Qh", "Jh", "9h"]
  };

  // AI Analysis & Tagging
  ai_analysis: {
    // Natural language summary
    summary?: string;            // "Aggressive 3-bet pot between Negreanu and Ivey..."

    // Categorization
    tags?: string[];             // ["3-bet pot", "Bluff", "Hero call", "Cooler"]
    hand_type?: string;          // "Premium" | "Marginal" | "Bluff"
    action_type?: string;        // "Aggressive" | "Passive" | "Tight"

    // Confidence and quality
    confidence: number;          // 0.95 (0-1 scale)
    quality_score?: number;      // 0-100 (based on video clarity, card visibility)

    // Interesting moments
    key_decision?: string;       // "River all-in bluff"
    pot_odds_situation?: boolean; // Notable pot odds decision
    bad_beat?: boolean;          // Unlikely loss

    // Vector search reference (Phase 3)
    vector_id?: string;          // Reference to vector DB
    embedding_version?: string;  // "gemini-1.5-001"
  };

  // Metadata
  created_at: Timestamp;
  updated_at: Timestamp;

  // Indexing hints
  search_text?: string;          // Concatenated searchable text (denormalized)
  has_showdown: boolean;         // Quick filter for showdown hands
  is_all_in: boolean;            // Quick filter for all-in situations
  pot_size_category?: "small" | "medium" | "large" | "massive"; // For filtering
}
```

### 2.3 Collection: `players`

**Purpose**: Player profiles, statistics, and name normalization

**Document ID**: `player_{normalized_name}` (e.g., `player_daniel_negreanu`)

```typescript
interface PlayerDocument {
  // Primary Identifiers
  player_id: string;             // PK: "player_daniel_negreanu"
  canonical_name: string;        // "Daniel Negreanu" (official)

  // Name Variations (for matching)
  aliases: string[];             // ["D. Negreanu", "Kid Poker", "DNegs", "Negreanu"]
  common_spellings: string[];    // ["Negreanu", "Negranu"] (typo handling)

  // Profile Information
  profile: {
    country?: string;            // "Canada"
    hometown?: string;           // "Toronto, ON"
    image_url?: string;          // Profile picture URL
    hendon_mob_id?: string;      // External database reference
    wsop_player_id?: string;     // WSOP database reference
  };

  // Statistics (from our analyzed videos)
  stats: {
    // Basic counts
    total_hands: number;         // Total hands in our database
    total_videos: number;        // Number of videos appeared in
    hands_won: number;           // Hands won at showdown

    // Playing style metrics
    vpip?: number;               // Voluntarily Put money In Pot %
    pfr?: number;                // Pre-Flop Raise %
    aggression_factor?: number;  // (Bet + Raise) / Call

    // Results
    total_winnings_bb?: number;  // Cumulative in big blinds
    biggest_pot_won_bb?: number; // Largest single pot

    // Hand categories played
    premium_hands?: number;      // AA, KK, QQ, AK
    bluffs_shown?: number;       // Bluffs revealed
    hero_calls?: number;         // Successful light calls

    // By position stats
    btn_vpip?: number;           // Button VPIP
    sb_vpip?: number;            // Small blind VPIP
    bb_defend?: number;          // Big blind defense %
  };

  // Temporal Statistics
  yearly_stats?: Map<number, {
    year: number;
    hands_played: number;
    win_rate_bb_100?: number;    // BB won per 100 hands
    tournaments: string[];
  }>;

  // Achievements & Notable Hands
  achievements?: Array<{
    type: string;                // "Biggest Bluff", "Bad Beat", "Comeback"
    hand_id: string;             // Reference to hands collection
    description: string;
    date: Timestamp;
  }>;

  // Search Optimization
  search_keywords?: string[];    // ["poker", "pro", "wsop", "champion"]
  popularity_score?: number;     // For ranking in search results

  // Metadata
  created_at: Timestamp;
  updated_at: Timestamp;
  last_seen_at?: Timestamp;       // Last video analysis containing this player

  // Data Quality
  confidence_score: number;      // 0-1, confidence in player identification
  verified: boolean;              // Manually verified identity
  merge_candidates?: string[];   // Potential duplicate player IDs
}
```

### 2.4 Collection: `jobs` (Optional - Can be merged with videos)

**Purpose**: Track analysis job queue and status

**Document ID**: `job_{uuid}` (e.g., `job_xyz789`)

```typescript
interface JobDocument {
  // Primary Identifiers
  job_id: string;                // PK: "job_xyz789"
  video_id: string;              // FK → videos.video_id

  // Job Configuration
  config: {
    use_refinement: boolean;      // Iterative refinement enabled
    expected_hands?: number;      // Expected number of hands
    prompt_version: string;       // "V2" | "V3"
    model_version: string;        // "gemini-2.0-flash-exp"
    max_retries: number;          // 3
  };

  // Status Tracking
  status: {
    current: "PENDING" | "UPLOADING" | "ANALYZING" | "REFINING" | "COMPLETED" | "FAILED";
    progress: number;             // 0-100
    message: string;              // Current status message

    // Detailed progress
    steps_completed: string[];   // ["upload", "initial_analysis"]
    steps_remaining: string[];    // ["refinement", "validation"]

    // Timing
    created_at: Timestamp;
    started_at?: Timestamp;
    completed_at?: Timestamp;
    duration_sec?: number;

    // Error handling
    error?: {
      message: string;
      code: string;
      timestamp: Timestamp;
      stack_trace?: string;
    };

    retry_attempts: Array<{
      attempt_number: number;
      timestamp: Timestamp;
      error: string;
    }>;
  };

  // Results Summary
  results?: {
    hands_detected: number;
    confidence_avg: number;
    processing_time_sec: number;
    tokens_used: number;
    cost_usd: number;
  };

  // WebSocket Connection
  websocket?: {
    connection_id?: string;
    connected_at?: Timestamp;
    last_ping?: Timestamp;
  };

  // Metadata
  created_by?: string;           // User ID (future)
  priority: number;              // Job priority (0-10)
  scheduled_for?: Timestamp;      // Delayed execution
}
```

---

## 3. Firestore Indexes Configuration

### 3.1 Composite Indexes

Create the following indexes for optimal query performance:

```json
{
  "indexes": [
    {
      "collectionGroup": "videos",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "tournament.year", "order": "DESCENDING" },
        { "fieldPath": "created_at", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "videos",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "processing.status", "order": "ASCENDING" },
        { "fieldPath": "updated_at", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "videos",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "tournament.id", "order": "ASCENDING" },
        { "fieldPath": "tournament.day", "order": "ASCENDING" },
        { "fieldPath": "tournament.table_no", "order": "ASCENDING" }
      ]
    },
    {
      "collectionGroup": "hands",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "video_id", "order": "ASCENDING" },
        { "fieldPath": "hand_number", "order": "ASCENDING" }
      ]
    },
    {
      "collectionGroup": "hands",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "video_id", "order": "ASCENDING" },
        { "fieldPath": "timeline.start_sec", "order": "ASCENDING" }
      ]
    },
    {
      "collectionGroup": "hands",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "players.name", "arrayConfig": "CONTAINS" },
        { "fieldPath": "ai_analysis.confidence", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "hands",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "result.winner", "order": "ASCENDING" },
        { "fieldPath": "pot.total.bb", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "hands",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "ai_analysis.tags", "arrayConfig": "CONTAINS" },
        { "fieldPath": "timeline.start_sec", "order": "ASCENDING" }
      ]
    },
    {
      "collectionGroup": "hands",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "has_showdown", "order": "ASCENDING" },
        { "fieldPath": "pot.total.bb", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "hands",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "is_all_in", "order": "ASCENDING" },
        { "fieldPath": "timeline.start_sec", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "players",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "stats.total_hands", "order": "DESCENDING" },
        { "fieldPath": "canonical_name", "order": "ASCENDING" }
      ]
    },
    {
      "collectionGroup": "players",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "verified", "order": "ASCENDING" },
        { "fieldPath": "popularity_score", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "jobs",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "status.current", "order": "ASCENDING" },
        { "fieldPath": "status.created_at", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "jobs",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "video_id", "order": "ASCENDING" },
        { "fieldPath": "status.created_at", "order": "DESCENDING" }
      ]
    }
  ],
  "fieldOverrides": []
}
```

### 3.2 Single-Field Indexes (Auto-created)

Firestore automatically creates single-field indexes for:
- `video_id` in all collections
- `hand_number` in hands
- `player_id` in players
- `job_id` in jobs
- All timestamp fields

---

## 4. Security Rules

### 4.1 Basic Security Rules (Prototype Phase)

```javascript
rules_version = '2';

service cloud.firestore {
  match /databases/{database}/documents {

    // Helper functions
    function isAuthenticated() {
      return request.auth != null;
    }

    function isAdmin() {
      return isAuthenticated() &&
        request.auth.token.admin == true;
    }

    function isOwner(userId) {
      return isAuthenticated() &&
        request.auth.uid == userId;
    }

    // Videos collection
    match /videos/{videoId} {
      // Public read for prototype
      allow read: if true;

      // Only authenticated users can create
      allow create: if isAuthenticated();

      // Only admin or owner can update/delete
      allow update: if isAdmin() ||
        (isAuthenticated() && resource.data.created_by == request.auth.uid);
      allow delete: if isAdmin();
    }

    // Hands collection
    match /hands/{handId} {
      // Public read for prototype
      allow read: if true;

      // Only system (admin) can write hands
      allow write: if isAdmin();
    }

    // Players collection
    match /players/{playerId} {
      // Public read
      allow read: if true;

      // Only admin can modify player data
      allow write: if isAdmin();
    }

    // Jobs collection
    match /jobs/{jobId} {
      // Users can read their own jobs
      allow read: if true; // Public for prototype

      // Only authenticated users can create jobs
      allow create: if isAuthenticated();

      // Only admin can update/delete jobs
      allow update, delete: if isAdmin();
    }
  }
}
```

### 4.2 Production Security Rules (Future)

```javascript
rules_version = '2';

service cloud.firestore {
  match /databases/{database}/documents {

    // Helper functions
    function isAuthenticated() {
      return request.auth != null;
    }

    function isVerifiedEmail() {
      return isAuthenticated() &&
        request.auth.token.email_verified == true;
    }

    function hasRole(role) {
      return isAuthenticated() &&
        request.auth.token.role == role;
    }

    function isOwner(userId) {
      return isAuthenticated() &&
        request.auth.uid == userId;
    }

    function canReadVideo(video) {
      return video.is_public == true ||
        isOwner(video.created_by) ||
        hasRole('admin');
    }

    // Rate limiting helper
    function rateLimitNotExceeded() {
      return request.time > resource.data.last_write + duration.value(1, 's');
    }

    // Videos collection
    match /videos/{videoId} {
      allow read: if canReadVideo(resource.data);

      allow create: if isVerifiedEmail() &&
        request.resource.data.created_by == request.auth.uid &&
        request.resource.data.specs.file_size_bytes < 5000000000; // 5GB limit

      allow update: if (isOwner(resource.data.created_by) || hasRole('admin')) &&
        rateLimitNotExceeded();

      allow delete: if isOwner(resource.data.created_by) || hasRole('admin');
    }

    // Hands collection
    match /hands/{handId} {
      // Read access based on parent video
      allow read: if true; // Simplified for now

      // Only system services can write
      allow write: if hasRole('system') || hasRole('admin');
    }

    // Players collection
    match /players/{playerId} {
      allow read: if true; // Public player stats

      // Only admins can modify
      allow write: if hasRole('admin');
    }

    // Jobs collection
    match /jobs/{jobId} {
      // Users can read their own jobs
      allow read: if isOwner(resource.data.created_by) || hasRole('admin');

      // Rate-limited job creation
      allow create: if isVerifiedEmail() &&
        request.resource.data.created_by == request.auth.uid;

      // Only system can update job status
      allow update: if hasRole('system') || hasRole('admin');

      allow delete: if hasRole('admin');
    }

    // User profiles (future)
    match /users/{userId} {
      allow read: if isOwner(userId) || hasRole('admin');
      allow update: if isOwner(userId) && rateLimitNotExceeded();
      allow create: if isAuthenticated() && request.auth.uid == userId;
      allow delete: if false; // Soft delete only
    }
  }
}
```

---

## 5. Data Migration Strategy

### 5.1 JSONL to Firestore Migration

#### Current JSONL Structure
```
output/
  {video_id}/
    hands.jsonl         # One JSON object per line
    metadata.json       # Video metadata
```

#### Migration Steps

1. **Phase 1: Schema Validation**
   ```python
   # Validate JSONL structure matches Firestore schema
   def validate_jsonl_schema(jsonl_path: str) -> bool:
       with open(jsonl_path, 'r') as f:
           for line in f:
               hand = json.loads(line)
               # Validate required fields
               assert 'hand_number' in hand
               assert 'timeline' in hand
               assert 'players' in hand
       return True
   ```

2. **Phase 2: Batch Import**
   ```python
   from google.cloud import firestore

   def migrate_hands_to_firestore(video_id: str, jsonl_path: str):
       db = firestore.Client()
       batch = db.batch()

       with open(jsonl_path, 'r') as f:
           for idx, line in enumerate(f):
               hand_data = json.loads(line)

               # Transform to Firestore format
               hand_doc = transform_to_firestore_format(hand_data)

               # Add to batch
               hand_ref = db.collection('hands').document(
                   f"h_{video_id}_{hand_data['hand_number']:03d}"
               )
               batch.set(hand_ref, hand_doc)

               # Commit every 500 documents
               if (idx + 1) % 500 == 0:
                   batch.commit()
                   batch = db.batch()

       # Commit remaining
       batch.commit()
   ```

3. **Phase 3: Data Transformation**
   ```python
   def transform_to_firestore_format(jsonl_hand: dict) -> dict:
       """Transform JSONL format to Firestore schema"""
       return {
           'hand_id': f"h_{jsonl_hand['video_id']}_{jsonl_hand['hand_number']:03d}",
           'video_id': jsonl_hand['video_id'],
           'hand_number': jsonl_hand['hand_number'],
           'timeline': {
               'start_sec': jsonl_hand['start_time'],
               'end_sec': jsonl_hand['end_time'],
               'duration_sec': jsonl_hand['end_time'] - jsonl_hand['start_time'],
               'key_moments': extract_key_moments(jsonl_hand)
           },
           'board': normalize_board(jsonl_hand.get('board', {})),
           'players': transform_players(jsonl_hand.get('players', [])),
           'pot': calculate_pot_info(jsonl_hand),
           'context': extract_context(jsonl_hand),
           'result': extract_result(jsonl_hand),
           'ai_analysis': {
               'summary': jsonl_hand.get('summary', ''),
               'confidence': jsonl_hand.get('confidence', 0.0),
               'tags': jsonl_hand.get('tags', [])
           },
           'created_at': firestore.SERVER_TIMESTAMP,
           'updated_at': firestore.SERVER_TIMESTAMP
       }
   ```

4. **Phase 4: Index Building**
   ```bash
   # Deploy indexes before migration
   firebase deploy --only firestore:indexes
   ```

5. **Phase 5: Verification**
   ```python
   def verify_migration(video_id: str):
       """Verify all hands migrated correctly"""
       db = firestore.Client()

       # Count JSONL records
       jsonl_count = count_jsonl_hands(f"output/{video_id}/hands.jsonl")

       # Count Firestore documents
       firestore_count = db.collection('hands')\
           .where('video_id', '==', video_id)\
           .count()

       assert jsonl_count == firestore_count
       print(f"✅ Migration verified: {jsonl_count} hands")
   ```

### 5.2 Rollback Strategy

1. **Backup Before Migration**
   ```bash
   gcloud firestore export gs://poker-backups/firestore-backup-$(date +%Y%m%d)
   ```

2. **Rollback Procedure**
   ```bash
   # Delete migrated documents
   firebase firestore:delete --all-collections --force

   # Restore from backup
   gcloud firestore import gs://poker-backups/firestore-backup-20240119
   ```

---

## 6. Query Patterns & Examples

### 6.1 Common Query Patterns

```python
from google.cloud import firestore

db = firestore.Client()

# 1. Get all hands for a video (sorted by time)
hands = db.collection('hands')\
    .where('video_id', '==', 'video_abc123')\
    .order_by('timeline.start_sec')\
    .stream()

# 2. Find hands by player name
player_hands = db.collection('hands')\
    .where('players', 'array_contains_any', [
        {'name': 'Daniel Negreanu'}
    ])\
    .order_by('ai_analysis.confidence', direction=firestore.Query.DESCENDING)\
    .limit(50)\
    .stream()

# 3. Get high-stakes all-in hands
big_pots = db.collection('hands')\
    .where('is_all_in', '==', True)\
    .where('pot.total.bb', '>=', 100)\
    .order_by('pot.total.bb', direction=firestore.Query.DESCENDING)\
    .limit(20)\
    .stream()

# 4. Find hands with specific tags
tagged_hands = db.collection('hands')\
    .where('ai_analysis.tags', 'array_contains', 'Bluff')\
    .where('has_showdown', '==', True)\
    .stream()

# 5. Get recent videos by tournament
recent_videos = db.collection('videos')\
    .where('tournament.year', '==', 2024)\
    .where('processing.status', '==', 'COMPLETED')\
    .order_by('created_at', direction=firestore.Query.DESCENDING)\
    .limit(10)\
    .stream()

# 6. Player statistics aggregation
player_stats = db.collection('players')\
    .where('verified', '==', True)\
    .order_by('stats.total_hands', direction=firestore.Query.DESCENDING)\
    .limit(100)\
    .stream()
```

### 6.2 Real-time Listeners

```python
# Listen for job status updates
def on_job_update(doc_snapshot, changes, read_time):
    for doc in doc_snapshot:
        job = doc.to_dict()
        print(f"Job {job['job_id']}: {job['status']['current']} - {job['status']['progress']}%")

# Subscribe to job updates
job_ref = db.collection('jobs').document('job_xyz789')
job_watch = job_ref.on_snapshot(on_job_update)

# Listen for new hands added to a video
def on_new_hand(doc_snapshot, changes, read_time):
    for change in changes:
        if change.type.name == 'ADDED':
            hand = change.document.to_dict()
            print(f"New hand detected: {hand['hand_id']}")

hands_query = db.collection('hands').where('video_id', '==', 'video_abc123')
hands_watch = hands_query.on_snapshot(on_new_hand)
```

---

## 7. Performance Optimization

### 7.1 Denormalization Strategy

- **Player names**: Store both normalized and display names in hands collection
- **BB calculations**: Pre-calculate and store both chip and BB amounts
- **Search text**: Concatenate searchable fields into single field for full-text search
- **Winner info**: Duplicate winner information at hand level to avoid joins

### 7.2 Caching Strategy

```python
# Use Firestore's built-in offline persistence
db = firestore.Client()
db._firestore_api_internal._transport._grpc_channel._channel_options = [
    ('grpc.keepalive_time_ms', 10000),
    ('grpc.http2.min_time_between_pings_ms', 10000),
    ('grpc.keepalive_permit_without_calls', True),
]
```

### 7.3 Batch Operations

```python
# Batch write for better performance
def batch_create_hands(hands: List[dict]):
    batch = db.batch()

    for hand in hands:
        hand_ref = db.collection('hands').document(hand['hand_id'])
        batch.set(hand_ref, hand)

    # Firestore limit: 500 operations per batch
    batch.commit()
```

---

## 8. Cost Optimization

### 8.1 Firestore Pricing Considerations

- **Document reads**: $0.036 per 100,000 documents
- **Document writes**: $0.108 per 100,000 documents
- **Document deletes**: $0.012 per 100,000 documents
- **Storage**: $0.108 per GB per month

### 8.2 Cost Reduction Strategies

1. **Use collection group queries** instead of multiple queries
2. **Implement client-side caching** for frequently accessed data
3. **Use pagination** with cursors for large result sets
4. **Archive old data** to Cloud Storage for cold storage
5. **Aggregate statistics** periodically instead of real-time calculations

### 8.3 Estimated Monthly Costs

For 1000 videos with average 50 hands each:
- Documents: 50,000 hands + 1,000 videos + 500 players = ~51,500 docs
- Storage: ~500MB (estimated)
- Reads: 1M reads/month (estimated)
- Writes: 100K writes/month (estimated)

**Estimated cost**: ~$40-60/month

---

## 9. Monitoring & Maintenance

### 9.1 Key Metrics to Monitor

```python
# Firestore usage metrics
metrics = {
    'document_reads_per_minute': 'firestore.googleapis.com/document/read_count',
    'document_writes_per_minute': 'firestore.googleapis.com/document/write_count',
    'active_connections': 'firestore.googleapis.com/network/active_connections',
    'rule_evaluations': 'firestore.googleapis.com/rules/evaluation_count',
}
```

### 9.2 Maintenance Tasks

1. **Weekly**: Review slow queries and optimize indexes
2. **Monthly**: Archive completed jobs older than 30 days
3. **Quarterly**: Review and update security rules
4. **Yearly**: Analyze usage patterns and restructure if needed

---

## 10. Future Enhancements

### 10.1 Phase 2 Features
- Full-text search with Algolia/Elasticsearch integration
- Advanced player statistics and rankings
- Hand history export to standard formats

### 10.2 Phase 3 Features
- Vector similarity search for semantic queries
- Machine learning predictions for hand outcomes
- Real-time collaboration features

### 10.3 Phase 4 Features
- Multi-region replication for global access
- GraphQL API layer for flexible queries
- Advanced analytics dashboard

---

## Appendix A: TypeScript Interfaces

Complete TypeScript definitions are available in:
- `frontend/types/firestore.d.ts`
- `backend/models/firestore_models.py`

## Appendix B: Sample Data

Example documents for testing are available in:
- `tests/fixtures/sample_video.json`
- `tests/fixtures/sample_hand.json`
- `tests/fixtures/sample_player.json`

---

**Document Version**: 1.0.0
**Last Updated**: 2025-11-19
**Author**: Database Architecture Team
**Review Status**: Ready for Implementation