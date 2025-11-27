# PokerVOD API

FastAPI backend for Poker Video-on-Demand platform.

## Features

- **Video Management**: List, filter, and stream poker videos
- **Hand Timeline**: Access hand-level data with timestamps
- **Advanced Search**: Full-text search with filters (tournament, player, hand type, pot size)
- **Autocomplete**: Fast search suggestions
- **HLS Streaming**: Generate HLS stream URLs for nginx-vod-module
- **RESTful API**: Clean, versioned API design

## Tech Stack

- **FastAPI** 0.104.1 - Modern Python web framework
- **SQLAlchemy** 2.0 - Async ORM
- **PostgreSQL** - Primary database
- **Pydantic** v2 - Request/response validation
- **Uvicorn** - ASGI server

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your database credentials
```

### 3. Run Server

```bash
# Development mode
python main.py

# Production mode
uvicorn main:app --host 0.0.0.0 --port 7000 --workers 4
```

### 4. Access API Documentation

- **Swagger UI**: http://localhost:7000/docs
- **ReDoc**: http://localhost:7000/redoc

## API Endpoints

### Videos

```
GET  /api/v1/videos              # List videos (paginated)
GET  /api/v1/videos/{id}         # Get video details
GET  /api/v1/videos/{id}/hands   # Get hands for video
GET  /api/v1/videos/{id}/stream  # Get HLS stream URL
POST /api/v1/videos/{id}/analyze # Trigger hand analysis
```

### Hands

```
GET /api/v1/hands              # List hands (filtered)
GET /api/v1/hands/{id}         # Get hand details
GET /api/v1/hands/{id}/jump    # Get video jump URL
```

### Search

```
GET /api/v1/search                 # Universal search
GET /api/v1/search/autocomplete    # Autocomplete suggestions
GET /api/v1/search/tournaments     # List tournaments
GET /api/v1/search/players         # List players
GET /api/v1/search/hand-types      # List hand types
```

### Health

```
GET /health           # Basic health check
GET /health/detailed  # Detailed health check (includes DB)
```

## Database Schema

### Videos Table

```sql
CREATE TABLE videos (
    id VARCHAR(200) PRIMARY KEY,
    nas_path TEXT UNIQUE NOT NULL,
    filename VARCHAR(500),
    tournament_id VARCHAR(100),
    tournament_name VARCHAR(200),
    day INT,
    table_number INT,
    duration_sec FLOAT,
    analysis_status VARCHAR(20),
    hands_count INT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

### Hands Table

```sql
CREATE TABLE hands (
    id VARCHAR(200) PRIMARY KEY,
    video_id VARCHAR(200) REFERENCES videos(id),
    hand_number INT,
    start_sec FLOAT,
    end_sec FLOAT,
    winner VARCHAR(100),
    pot_size_bb FLOAT,
    is_all_in BOOLEAN,
    is_showdown BOOLEAN,
    is_highlight BOOLEAN,
    hand_type VARCHAR(50),
    players_involved TEXT[],
    phh_data JSONB,
    created_at TIMESTAMP
);
```

## Search Capabilities

### Filters

- **Tournament**: Filter by tournament ID
- **Player**: Search hands involving specific player
- **Hand Type**: bluff, cooler, hero_call, bad_beat, etc.
- **Pot Size**: Range filter (min/max BB)
- **Date Range**: Filter by upload/stream date

### Autocomplete

Provides suggestions for:
- Player names
- Tournament names
- Hand types
- Popular search queries

## Development

### Project Structure

```
pokervod-api/
├── main.py              # FastAPI entry point
├── app/
│   ├── config.py        # Settings
│   ├── database.py      # SQLAlchemy setup
│   ├── models/          # Database models
│   ├── schemas/         # Pydantic schemas
│   ├── routers/         # API endpoints
│   ├── services/        # Business logic
│   └── utils/           # Utilities
└── requirements.txt
```

### Code Style

- Follow PEP 8
- Use type hints
- Async/await for I/O operations
- Pydantic for validation

### Testing

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

## Docker Deployment

### Build Image

```bash
docker build -t pokervod-api .
```

### Run Container

```bash
docker run -d \
  -p 7000:7000 \
  -e DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/pokervod \
  pokervod-api
```

### Docker Compose

See `docker-compose.yml` in project root.

## Performance Considerations

### Database Optimization

- **Indexes**: Added on frequently queried fields (tournament_id, winner, hand_type)
- **Connection Pooling**: 20 base connections, 40 max overflow
- **Async I/O**: Non-blocking database operations

### Pagination

- Default: 20 items per page
- Max: 100 items per page (configurable)

### Caching (Future)

- Redis for search results
- CDN for static content

## Security

### Current Implementation (MVP)

- CORS enabled for development
- Input validation via Pydantic
- SQL injection prevention via SQLAlchemy

### Future Implementation

- JWT authentication
- Rate limiting
- API key management
- Row-level security

## Monitoring

### Health Checks

- Basic: `/health`
- Detailed: `/health/detailed` (includes DB latency)

### Metrics (Future)

- Prometheus endpoint
- Request/response times
- Database query performance

## API Versioning

Current version: **v1**

Versioning strategy:
- Path-based: `/api/v1/...`
- Breaking changes require new version
- v1 will be maintained for compatibility

## License

MIT License - See LICENSE file for details

## Support

For issues or questions, contact the development team.
