# HLS Streaming Test Suite - Quick Start Guide

Complete guide for testing HLS streaming functionality in POC-2.

## Overview

This test suite validates the complete HLS streaming pipeline:
- **NAS Storage** → **nginx-vod-module** → **FastAPI Backend** → **Video Players**

## Prerequisites

### 1. Running Services

Ensure the following services are running:

```bash
# Check nginx-vod-module
docker ps | grep nginx-vod
curl http://localhost:5080/health

# Check PostgreSQL
docker ps | grep postgres
psql postgresql://pokervod:password@localhost:5432/pokervod -c "\dt"

# Check FastAPI Backend
curl http://localhost:7000/health
```

### 2. Test Video File

Place a test video file on the NAS:

```bash
# Example structure
/media/WSOP/test_video.mp4
/media/HCL/episode1.mp4
```

Verify nginx-vod can access it:

```bash
docker exec pokervod-nginx-1 ls -la /media/WSOP/test_video.mp4
```

### 3. Database Record

Ensure a file record exists in PostgreSQL:

```sql
INSERT INTO files (id, event_id, nas_path, filename, duration_sec, resolution, codec)
VALUES (
    'test-file-id',
    'test-event-id',
    '/media/WSOP/test_video.mp4',
    'test_video.mp4',
    300.0,
    '1920x1080',
    'h264'
);
```

## Quick Start

### Run Python Test Suite

```bash
# Basic test (uses default video path)
python scripts/test_hls_streaming.py

# Custom video path
python scripts/test_hls_streaming.py --video-path WSOP/2025/Day1/table1.mp4

# Verbose output with all tests
python scripts/test_hls_streaming.py --run-all-tests --verbose

# Custom nginx URL
python scripts/test_hls_streaming.py --nginx-url http://192.168.1.100:5080
```

### Run PowerShell Test Suite

```powershell
# Basic test
.\scripts\test_hls_stream.ps1

# Custom parameters
.\scripts\test_hls_stream.ps1 -VideoPath "WSOP/2025/Day1/table1.mp4" -Verbose

# Run all tests
.\scripts\test_hls_stream.ps1 -RunAllTests
```

### Run Example Script

```bash
python scripts/example_hls_test.py
```

### Run Integration Tests

```bash
# All streaming tests
pytest backend/tests/test_hls_streaming.py -v

# Specific test class
pytest backend/tests/test_hls_streaming.py::TestStreamingEndpoints -v

# With coverage
pytest backend/tests/test_hls_streaming.py \
  --cov=backend.api.routes.streaming \
  --cov-report=term-missing
```

## Test Structure

### 1. Python Test Suite (`test_hls_streaming.py`)

**Test Coverage:**
- ✓ nginx-vod health check
- ✓ HLS master playlist generation
- ✓ HLS media playlist (index.m3u8)
- ✓ Segment delivery and MPEG-TS validation
- ✓ CORS headers
- ✓ Cache behavior
- ✓ Latency and throughput measurement
- ✓ Error handling (404)

**Output Example:**
```
PokerVOD OTT - HLS Streaming Test Suite
============================================================
nginx URL: http://localhost:5080
Video Path: WSOP/test_video.mp4
Timestamp: 2025-11-27 23:00:00

============================================================
 Test 1: nginx-vod Health Check
============================================================
✓ PASS - nginx-vod Health Check | Status Code: 200

...

============================================================
 Test Summary
============================================================
Total Tests: 8
Passed: 8
Failed: 0
Pass Rate: 100.0%

✓ HLS Streaming tests passed!
```

### 2. Backend API Endpoints (`streaming.py`)

**Endpoints:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/streaming/test/{file_id}` | GET | Test HLS URL generation |
| `/api/streaming/manifest/{file_id}` | GET | Get HLS manifest (redirects) |
| `/api/streaming/segment/{file_id}/{segment}` | GET | Get HLS segment (redirects) |
| `/api/streaming/thumbnail/{file_id}` | GET | Get thumbnail at timestamp |
| `/api/streaming/info/{file_id}` | GET | Get streaming info + metadata |
| `/api/streaming/health` | GET | Health check |

**Usage Example:**

```bash
# Test URL generation
curl http://localhost:7000/api/streaming/test/wsop-2025-day1-table1 | jq

# Get manifest (follows redirect)
curl -L http://localhost:7000/api/streaming/manifest/wsop-2025-day1-table1

# Get streaming info
curl http://localhost:7000/api/streaming/info/wsop-2025-day1-table1 | jq
```

### 3. Integration Tests (`test_hls_streaming.py`)

**Test Classes:**
- `TestHLSURLGeneration` - URL generation logic
- `TestStreamingEndpoints` - API endpoint behavior
- `TestManifestFormatValidation` - M3U8 format validation
- `TestMockNginxVodResponses` - Mock nginx responses
- `TestHealthCheck` - Health check endpoint

## API Testing with curl

### Test HLS URL Generation

```bash
curl http://localhost:7000/api/streaming/test/wsop-2025-day1-table1 | jq
```

**Response:**
```json
{
  "file_id": "wsop-2025-day1-table1",
  "filename": "table1.mp4",
  "nas_path": "/media/WSOP/2025/Day1/table1.mp4",
  "duration_sec": 3600,
  "resolution": "1920x1080",
  "streaming": {
    "hls_master": "http://localhost:5080/hls/WSOP/2025/Day1/table1.mp4/master.m3u8",
    "hls_index": "http://localhost:5080/hls/WSOP/2025/Day1/table1.mp4/index.m3u8",
    "dash": null
  },
  "thumbnails": {
    "default": "http://localhost:5080/thumb/WSOP/2025/Day1/table1.mp4/thumb-00001.jpg"
  },
  "metadata": {
    "codec": "h264",
    "fps": 30.0,
    "bitrate_kbps": 5000
  }
}
```

### Test Direct nginx-vod Access

```bash
# Master playlist
curl http://localhost:5080/hls/WSOP/test_video.mp4/master.m3u8

# Media playlist
curl http://localhost:5080/hls/WSOP/test_video.mp4/index.m3u8

# Segment
curl http://localhost:5080/hls/WSOP/test_video.mp4/seg-1.ts -o segment.ts

# Thumbnail
curl http://localhost:5080/thumb/WSOP/test_video.mp4/thumb-00001.jpg -o thumb.jpg
```

## Common Issues and Solutions

### Issue 1: "Connection refused" Error

**Symptoms:**
```
✗ FAIL - nginx-vod Health Check | Connection refused
```

**Solutions:**
```bash
# Check nginx-vod is running
docker ps | grep nginx-vod

# Check logs
docker logs pokervod-nginx-1

# Restart container
docker restart pokervod-nginx-1
```

### Issue 2: "File not found" (404)

**Symptoms:**
```
✗ FAIL - HLS Master Playlist | Status Code: 404
```

**Solutions:**
```bash
# Verify file exists
docker exec pokervod-nginx-1 ls -la /media/WSOP/test_video.mp4

# Check mount configuration in docker-compose.yml
docker inspect pokervod-nginx-1 | grep -A 10 Mounts

# Test with absolute path
curl http://localhost:5080/hls/WSOP/test_video.mp4/master.m3u8
```

### Issue 3: Invalid MPEG-TS Format

**Symptoms:**
```
✗ FAIL - HLS Segment Delivery | MPEG-TS: False
```

**Solutions:**
```bash
# Check video codec
ffprobe /path/to/video.mp4

# Transcode if necessary (H.264 recommended)
ffmpeg -i input.mp4 -c:v libx264 -c:a aac -movflags +faststart output.mp4
```

### Issue 4: CORS Errors in Browser

**Symptoms:**
```
Access to fetch at '...' from origin 'http://localhost:3000' has been blocked by CORS policy
```

**Solutions:**

Add to nginx configuration:
```nginx
location /hls/ {
    add_header Access-Control-Allow-Origin *;
    add_header Access-Control-Allow-Methods "GET, OPTIONS";
    add_header Access-Control-Expose-Headers "Content-Length";
}
```

### Issue 5: High Latency

**Symptoms:**
```
✗ FAIL - Latency and Throughput | Average: 250ms (Target: <100ms)
```

**Solutions:**
```bash
# Enable nginx caching
# Add to nginx.conf:
proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=hls_cache:10m;

# Check network latency to NAS
ping nas.local

# Use local SSD for nginx cache
```

## Performance Benchmarks

### Expected Results

| Metric | Target | Typical | Notes |
|--------|--------|---------|-------|
| Master Playlist | <50ms | 40-45ms | First request |
| Master Playlist (cached) | <30ms | 25-35ms | Subsequent requests |
| Segment Delivery | <150ms | 100-125ms | ~188 KB segments |
| Thumbnail | <100ms | 60-80ms | JPEG compression |
| CORS Headers | N/A | Present | Required for browsers |

### Latency Distribution (100 samples)

```
P50: 38ms
P75: 45ms
P95: 52ms
P99: 68ms
```

## Integration with Video Players

### video.js Example

```html
<!DOCTYPE html>
<html>
<head>
  <link href="https://vjs.zencdn.net/8.10.0/video-js.css" rel="stylesheet" />
</head>
<body>
  <video id="video-player" class="video-js vjs-default-skin" controls preload="auto" width="1280" height="720">
    <source src="http://localhost:5080/hls/WSOP/test_video.mp4/master.m3u8" type="application/x-mpegURL">
  </video>

  <script src="https://vjs.zencdn.net/8.10.0/video.min.js"></script>
  <script>
    var player = videojs('video-player', {
      html5: {
        hls: {
          overrideNative: true
        }
      }
    });
  </script>
</body>
</html>
```

### hls.js Example

```html
<!DOCTYPE html>
<html>
<head>
  <script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>
</head>
<body>
  <video id="video" controls width="1280" height="720"></video>

  <script>
    var video = document.getElementById('video');
    var videoSrc = 'http://localhost:5080/hls/WSOP/test_video.mp4/master.m3u8';

    if (Hls.isSupported()) {
      var hls = new Hls();
      hls.loadSource(videoSrc);
      hls.attachMedia(video);
      hls.on(Hls.Events.MANIFEST_PARSED, function() {
        video.play();
      });
    } else if (video.canPlayType('application/vnd.apple.mpegurl')) {
      video.src = videoSrc;
      video.addEventListener('loadedmetadata', function() {
        video.play();
      });
    }
  </script>
</body>
</html>
```

## Environment Variables

Configure in `.env`:

```bash
# nginx-vod-module base URL
NGINX_VOD_BASE_URL=http://localhost:5080

# PostgreSQL database
DATABASE_URL=postgresql+asyncpg://pokervod:password@localhost:5432/pokervod

# SQL query debugging
SQL_ECHO=false
```

## Next Steps

1. **Load Testing**: Use Apache JMeter or k6 to simulate concurrent streams
2. **CDN Integration**: Configure CloudFront or Cloudflare for global delivery
3. **Adaptive Bitrate**: Configure multiple quality variants in nginx-vod-module
4. **DRM Support**: Add FairPlay/Widevine encryption
5. **Analytics**: Track playback metrics (startup time, buffer rate, quality switches)

## Resources

- [HLS Streaming Test Documentation](../docs/HLS_STREAMING_TEST.md)
- [nginx-vod-module Documentation](https://github.com/kaltura/nginx-vod-module)
- [HLS Specification (RFC 8216)](https://tools.ietf.org/html/rfc8216)
- [API Documentation](http://localhost:7000/docs#/Streaming)

## Support

If you encounter issues:

1. Check service logs:
   ```bash
   docker logs pokervod-nginx-1
   docker logs pokervod-api-1
   docker logs pokervod-postgres-1
   ```

2. Run diagnostic script:
   ```bash
   python scripts/example_hls_test.py
   ```

3. Review documentation:
   - `docs/HLS_STREAMING_TEST.md`
   - `scripts/README_HLS_TESTING.md` (this file)

---

**Version**: 1.0.0
**Last Updated**: 2025-11-27
**Issue**: #15 - HLS Streaming Test Suite POC-2
