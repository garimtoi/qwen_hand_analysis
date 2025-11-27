# HLS Streaming Test Suite - Quick Reference Card

**Issue #15 | POC-2 | 2025-11-27**

## 🚀 Quick Start

### Run Tests (Choose One)

```bash
# Python (Cross-platform)
python scripts/test_hls_streaming.py --verbose

# PowerShell (Windows)
.\scripts\test_hls_stream.ps1 -Verbose

# Integration Tests
pytest backend/tests/test_hls_streaming.py -v

# Example Demo
python scripts/example_hls_test.py
```

## 📁 Created Files

| File | Size | Purpose |
|------|------|---------|
| `scripts/test_hls_streaming.py` | 21 KB | Python test suite |
| `backend/api/routes/streaming.py` | 9.8 KB | Backend HLS endpoints |
| `backend/tests/test_hls_streaming.py` | 17 KB | Integration tests |
| `docs/HLS_STREAMING_TEST.md` | 12 KB | Technical docs |
| `scripts/README_HLS_TESTING.md` | 10 KB | Quick start guide |
| `scripts/example_hls_test.py` | 5.9 KB | Example usage |

## 🔗 API Endpoints

```bash
# Test URL generation
GET /api/streaming/test/{file_id}

# Get manifest (redirects to nginx-vod)
GET /api/streaming/manifest/{file_id}?playlist=master.m3u8

# Get segment (redirects)
GET /api/streaming/segment/{file_id}/seg-1.ts

# Get thumbnail
GET /api/streaming/thumbnail/{file_id}?time_sec=120

# Get full info
GET /api/streaming/info/{file_id}

# Health check
GET /api/streaming/health
```

## 🧪 Test Coverage

✓ nginx-vod health check
✓ Master playlist generation
✓ Media playlist (index.m3u8)
✓ Segment delivery (MPEG-TS)
✓ CORS headers
✓ Cache behavior
✓ Latency measurement
✓ Error handling (404)

## 🔧 URL Mapping

```
NAS Path:        /media/WSOP/2025/Day1/table1.mp4
                        ↓
Master Playlist: /hls/WSOP/2025/Day1/table1.mp4/master.m3u8
Media Playlist:  /hls/WSOP/2025/Day1/table1.mp4/index.m3u8
Segment:         /hls/WSOP/2025/Day1/table1.mp4/seg-1.ts
Thumbnail:       /thumb/WSOP/2025/Day1/table1.mp4/thumb-00001.jpg
```

## 📊 Performance Targets

| Metric | Target | Typical |
|--------|--------|---------|
| Master Playlist | <50ms | 40-45ms |
| Cached Request | <30ms | 25-35ms |
| Segment Delivery | <150ms | 100-125ms |

## 🐛 Quick Troubleshooting

```bash
# nginx-vod not running?
docker ps | grep nginx-vod
docker restart pokervod-nginx-1

# File not found (404)?
docker exec pokervod-nginx-1 ls -la /media/WSOP/test_video.mp4

# Check nginx logs
docker logs pokervod-nginx-1 --tail 50

# Test direct access
curl http://localhost:5080/hls/WSOP/test_video.mp4/master.m3u8

# Check API health
curl http://localhost:7000/api/streaming/health | jq
```

## 🧰 curl Examples

```bash
# Test URL generation
curl http://localhost:7000/api/streaming/test/wsop-2025-day1-table1 | jq

# Get manifest
curl -L http://localhost:7000/api/streaming/manifest/wsop-2025-day1-table1

# Get streaming info
curl http://localhost:7000/api/streaming/info/wsop-2025-day1-table1 | jq

# Direct nginx-vod access
curl http://localhost:5080/hls/WSOP/test_video.mp4/master.m3u8
```

## 🎬 Player Integration

### video.js
```javascript
videojs('player', {
  html5: { hls: { overrideNative: true }}
});
player.src({
  src: 'http://localhost:5080/hls/WSOP/test.mp4/master.m3u8',
  type: 'application/x-mpegURL'
});
```

### hls.js
```javascript
var hls = new Hls();
hls.loadSource('http://localhost:5080/hls/WSOP/test.mp4/master.m3u8');
hls.attachMedia(video);
```

## 📚 Documentation

- **Technical**: `docs/HLS_STREAMING_TEST.md`
- **Quick Start**: `scripts/README_HLS_TESTING.md`
- **Summary**: `HLS_STREAMING_TEST_SUMMARY.md`
- **API Docs**: http://localhost:7000/docs#/Streaming

## ⚙️ Environment Variables

```bash
NGINX_VOD_BASE_URL=http://localhost:5080
DATABASE_URL=postgresql+asyncpg://pokervod:password@localhost:5432/pokervod
```

## ✅ Checklist

- [ ] nginx-vod container running
- [ ] PostgreSQL database initialized
- [ ] FastAPI backend running (port 7000)
- [ ] Test video file on NAS
- [ ] File record in database
- [ ] Run test suite
- [ ] Check API docs

## 🔐 Security

- ✓ Path traversal prevention
- ✓ Segment name validation
- ✓ Read-only NAS mount
- ✓ CORS headers configured

## 📝 Notes

- PowerShell version: `scripts/test_hls_stream.ps1`
- Python version: `scripts/test_hls_streaming.py`
- Both test suites provide equivalent functionality
- Integration tests use mocking (no services required)

---

**Quick Help**: `python scripts/example_hls_test.py`
