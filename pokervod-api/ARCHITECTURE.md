# PokerVOD API Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         PokerVOD API System                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐                                                  │
│  │   Client     │                                                  │
│  │ (Next.js)    │                                                  │
│  └──────┬───────┘                                                  │
│         │ HTTP/REST                                                │
│         ▼                                                          │
│  ┌──────────────────────────────────────────────────────────┐     │
│  │              FastAPI Application Layer                    │     │
│  │  ┌─────────────────────────────────────────────────┐     │     │
│  │  │              API Routes (routers/)              │     │     │
│  │  │  • /health      - Health checks                 │     │     │
│  │  │  • /videos      - Video management              │     │     │
│  │  │  • /hands       - Hand queries                  │     │     │
│  │  │  • /search      - Full-text search              │     │     │
│  │  └─────────────────────┬───────────────────────────┘     │     │
│  │                        │                                  │     │
│  │  ┌─────────────────────▼───────────────────────────┐     │     │
│  │  │           Service Layer (services/)             │     │     │
│  │  │  • VideoService     - Video CRUD + filtering    │     │     │
│  │  │  • SearchService    - Search + autocomplete     │     │     │
│  │  │  • StreamService    - HLS URL generation        │     │     │
│  │  └─────────────────────┬───────────────────────────┘     │     │
│  │                        │                                  │     │
│  │  ┌─────────────────────▼───────────────────────────┐     │     │
│  │  │         Data Layer (models/ + database.py)      │     │     │
│  │  │  • Video Model      - Video metadata            │     │     │
│  │  │  • Hand Model       - Hand history              │     │     │
│  │  │  • User Model       - Authentication (future)   │     │     │
│  │  └─────────────────────┬───────────────────────────┘     │     │
│  └────────────────────────┼───────────────────────────────────┘     │
│                           │                                        │
│                           ▼                                        │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │              PostgreSQL Database                         │      │
│  │  • videos table       - Video records                    │      │
│  │  • hands table        - Hand records (FK to videos)      │      │
│  │  • users table        - User accounts (future)           │      │
│  └─────────────────────────────────────────────────────────┘      │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Layer Responsibilities

### 1. Router Layer (`app/routers/`)

**Purpose**: HTTP request/response handling

- Parse query parameters and request body
- Validate input using Pydantic schemas
- Call appropriate service methods
- Format responses
- Handle HTTP errors

**Files**:
- `health.py` - Health check endpoints
- `videos.py` - Video management endpoints
- `hands.py` - Hand query endpoints
- `search.py` - Search and autocomplete endpoints

**Key Principles**:
- Thin controllers - delegate business logic to services
- Use dependency injection (`Depends()`)
- Return Pydantic response models
- Handle exceptions gracefully

---

### 2. Service Layer (`app/services/`)

**Purpose**: Business logic and orchestration

- Implement complex queries
- Combine multiple data sources
- Apply business rules
- Calculate derived values (scores, URLs)

**Files**:
- `video_service.py` - Video CRUD, filtering, pagination
- `search_service.py` - Full-text search, autocomplete, aggregations
- `stream_service.py` - HLS/DASH URL generation

**Key Principles**:
- Each service is a class accepting `AsyncSession`
- No direct HTTP concerns (no request/response objects)
- Reusable across different endpoints
- Testable in isolation

---

### 3. Data Layer (`app/models/`)

**Purpose**: Database schema and ORM

- Define SQLAlchemy models
- Relationships between tables
- Database indexes
- Type definitions

**Files**:
- `video.py` - Video model with tournament metadata
- `hand.py` - Hand model with PHH data
- `user.py` - User model (future authentication)

**Key Principles**:
- Use SQLAlchemy 2.0 async patterns
- Add indexes on frequently queried fields
- Use JSON/JSONB for flexible data (PHH)
- Foreign key constraints for referential integrity

---

### 4. Schema Layer (`app/schemas/`)

**Purpose**: Request/response validation

- Pydantic models for API contracts
- Input validation
- Serialization/deserialization
- API documentation (OpenAPI)

**Files**:
- `video.py` - Video request/response schemas
- `hand.py` - Hand request/response schemas
- `search.py` - Search query and result schemas

**Key Principles**:
- Use Pydantic v2 features
- Separate request/response schemas when needed
- Provide clear field descriptions
- Support nested models

---

## Database Schema

### ER Diagram

```
┌─────────────────────────────────────────┐
│              videos                      │
├─────────────────────────────────────────┤
│ id (PK)                VARCHAR(200)     │
│ nas_path (UNIQUE)      TEXT             │
│ filename               VARCHAR(500)     │
│ folder_path            TEXT             │
│ tournament_id          VARCHAR(100)     │
│ tournament_name        VARCHAR(200)     │
│ day                    INTEGER          │
│ table_number           INTEGER          │
│ duration_sec           FLOAT            │
│ analysis_status        VARCHAR(20)      │
│ hands_count            INTEGER          │
│ created_at             TIMESTAMP        │
│ updated_at             TIMESTAMP        │
└────────────┬────────────────────────────┘
             │ 1
             │
             │ N
┌────────────▼────────────────────────────┐
│              hands                       │
├─────────────────────────────────────────┤
│ id (PK)                VARCHAR(200)     │
│ video_id (FK)          VARCHAR(200)     │
│ hand_number            INTEGER          │
│ start_sec              FLOAT            │
│ end_sec                FLOAT            │
│ winner                 VARCHAR(100)     │
│ pot_size_bb            FLOAT            │
│ is_all_in              BOOLEAN          │
│ is_showdown            BOOLEAN          │
│ is_highlight           BOOLEAN          │
│ highlight_score        FLOAT            │
│ hand_type              VARCHAR(50)      │
│ players_involved       TEXT[]           │
│ action_summary         VARCHAR(200)     │
│ board_cards            VARCHAR(20)      │
│ phh_data               JSONB            │
│ created_at             TIMESTAMP        │
└─────────────────────────────────────────┘
```

### Indexes

**Videos:**
- `idx_videos_nas_path` - Fast lookup by file path
- `idx_videos_folder_path` - Folder browsing
- `idx_videos_tournament_id` - Tournament filtering
- `idx_videos_tournament_day` - Composite index for tournament+day
- `idx_videos_analysis_status` - Status filtering

**Hands:**
- `idx_hands_video_id` - Fast joins with videos
- `idx_hands_video_hand_num` - Composite index for video+hand number
- `idx_hands_winner` - Player search
- `idx_hands_hand_type` - Hand type filtering
- `idx_hands_highlight_score` - Highlight sorting
- `idx_hands_is_all_in` - All-in filtering
- `idx_hands_is_showdown` - Showdown filtering

---

## Request Flow

### Example: Search for Player Hands

```
1. Client Request:
   GET /api/v1/search?q=phil+ivey&hand_type=bluff&page=1

2. Router (search.py):
   ├─ Parse query parameters
   ├─ Validate using SearchQuery schema
   └─ Call SearchService.search()

3. Service (search_service.py):
   ├─ Build SQL queries for videos and hands
   ├─ Apply filters (hand_type, player)
   ├─ Execute queries (async)
   ├─ Calculate relevance scores
   ├─ Combine results
   ├─ Sort by score
   └─ Paginate

4. Database:
   ├─ Query hands table with indexes
   └─ Return matching rows

5. Service:
   ├─ Convert ORM models to Pydantic schemas
   └─ Build SearchResponse

6. Router:
   └─ Return JSON response

7. Client:
   └─ Render search results
```

---

## Technology Decisions

### Why FastAPI?

- **Performance**: Async/await for high concurrency
- **Developer Experience**: Auto-generated API docs (Swagger/ReDoc)
- **Type Safety**: Pydantic validation reduces bugs
- **Modern Python**: Python 3.11+ features

### Why SQLAlchemy 2.0?

- **Async Support**: Non-blocking database operations
- **ORM**: Reduces boilerplate SQL
- **Type Hints**: Better IDE support
- **Migrations**: Alembic integration

### Why PostgreSQL?

- **JSON Support**: JSONB for flexible PHH data
- **Array Type**: Store player lists efficiently
- **Full-text Search**: Built-in tsvector (future feature)
- **Robust**: ACID compliance, proven reliability

### Why Pydantic v2?

- **Validation**: Automatic request validation
- **Serialization**: Fast JSON encoding
- **Documentation**: OpenAPI schema generation
- **Performance**: 5-50x faster than v1

---

## Scalability Considerations

### Current Architecture (MVP)

- Single server deployment
- Direct PostgreSQL connection
- No caching layer
- Suitable for < 100 concurrent users

### Future Optimizations

1. **Caching**:
   - Redis for search results
   - CDN for static content
   - Database query caching

2. **Database**:
   - Read replicas for queries
   - Connection pooling optimization
   - Materialized views for aggregations

3. **Application**:
   - Horizontal scaling with load balancer
   - Background task queue (Celery)
   - WebSocket for real-time updates

4. **Search**:
   - Elasticsearch for advanced full-text search
   - Algolia for autocomplete

---

## Security Considerations

### Current Implementation

- CORS whitelisting
- SQL injection prevention (SQLAlchemy)
- Input validation (Pydantic)

### Future Implementation

- JWT authentication
- Rate limiting (per IP/user)
- API key management
- HTTPS only in production
- Database encryption at rest
- Audit logging

---

## Testing Strategy

### Unit Tests

- Service layer methods
- Validation schemas
- Utility functions

### Integration Tests

- API endpoints (TestClient)
- Database operations
- Search functionality

### Load Tests

- Concurrent requests (Locust)
- Database connection pool
- Response time benchmarks

---

## Deployment

### Development

```bash
python main.py
# Runs on http://localhost:7000
```

### Production

```bash
uvicorn main:app --host 0.0.0.0 --port 7000 --workers 4
```

### Docker

```bash
docker build -t pokervod-api .
docker run -p 7000:7000 pokervod-api
```

### Environment Variables

See `.env.example` for required configuration.

---

## Monitoring

### Health Checks

- `/health` - Basic uptime check
- `/health/detailed` - Database connectivity + latency

### Metrics (Future)

- Prometheus endpoint (`/metrics`)
- Request count, latency, errors
- Database query performance
- Cache hit rates

### Logging

- Structured JSON logs
- Log levels: DEBUG, INFO, WARNING, ERROR
- Request/response logging (production)

---

## API Versioning

### Current Version: v1

- Path-based: `/api/v1/...`
- Breaking changes require new version
- v1 maintenance guarantee: 1 year after v2 release

### Future Versions

- v2: Enhanced search (Elasticsearch)
- v2: WebSocket support
- v2: Advanced analytics

---

## Performance Targets

| Metric | Target | Notes |
|--------|--------|-------|
| Response Time (p50) | < 100ms | Simple queries |
| Response Time (p99) | < 500ms | Complex searches |
| Throughput | > 1000 req/s | Single server |
| Database Latency | < 10ms | Local network |
| Cache Hit Rate | > 80% | Search results |

---

## Dependencies

See `requirements.txt` for full list.

**Core**:
- fastapi==0.104.1
- sqlalchemy[asyncio]==2.0.23
- asyncpg==0.29.0
- pydantic==2.5.0

**Development**:
- pytest
- pytest-asyncio
- httpx (for testing)

---

## Future Enhancements

1. **Authentication**: JWT tokens, user management
2. **Advanced Search**: Elasticsearch integration
3. **Real-time Updates**: WebSocket for live hands
4. **Analytics**: Player statistics, hand trends
5. **Recommendations**: AI-powered hand suggestions
6. **Export**: PHH download, CSV export
7. **Admin Panel**: Video management UI

---

## References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [Pydantic v2 Documentation](https://docs.pydantic.dev/latest/)
- [PostgreSQL JSON Functions](https://www.postgresql.org/docs/current/functions-json.html)
