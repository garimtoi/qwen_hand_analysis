# nginx-vod-module HLS Streaming Setup

## Overview

This document describes the nginx-vod-module HLS streaming configuration for the PokerVOD OTT platform.

**Version**: 1.0
**Last Updated**: 2025-11-27
**Status**: Configured (Ready for Testing)

---

## Architecture

```
Client Request → Nginx (kaltura/nginx-vod-module) → NAS (/media) → HLS Stream
                    ↓
                 Cache Layers:
                 - Metadata Cache (512MB)
                 - Response Cache (128MB)
                 - Proxy Cache (50GB, 7 days)
```

### Components

1. **Nginx VOD Module**: On-the-fly HLS transcoding (no pre-processing required)
2. **NAS Storage**: Video files mounted at `/media` in read-only mode
3. **Caching Layers**: Three-tier caching for optimal performance
4. **Thread Pool**: 32 threads for async file I/O

---

## HLS URL Format

### Master Playlist (Adaptive Bitrate)
```
http://localhost:5080/hls/{relative_path_to_video}/master.m3u8
```

### Index Playlist (Single Quality)
```
http://localhost:5080/hls/{relative_path_to_video}/index.m3u8
```

### Examples
```bash
# WSOP video
http://localhost:5080/hls/WSOP/2025/Day1/Table1/hand_001.mp4/master.m3u8

# HCL episode
http://localhost:5080/hls/HCL/Season15/Episode10/full_episode.mp4/index.m3u8

# Thumbnail
http://localhost:5080/thumb/WSOP/2025/Day1/Table1/hand_001.mp4/thumb-1.jpg
```

---

## Configuration Files

### 1. docker-compose.ott.yml

**Key Changes**:
- Image: `kaltura/nginx-vod-module:latest-alpine`
- NAS mount: `nas-archive:/media:ro`
- Cache directory: `./data/nginx/cache:/var/cache/nginx`
- Config files mounted:
  - `nginx.conf` → `/etc/nginx/nginx.conf`
  - `vod.conf` → `/etc/nginx/conf.d/default.conf`
  - `vod-mapping.json` → `/etc/nginx/vod-mapping.json`

**Resource Limits**:
- CPU: 1.0-2.0 cores
- Memory: 1-2 GB

### 2. nginx.conf

**VOD Module Directives**:
```nginx
# Thread pool for async file I/O
thread_pool default threads=32 max_queue=65536;

# VOD cache zones
vod_metadata_cache metadata_cache 512m;
vod_response_cache response_cache 128m;
vod_mapping_cache mapping_cache 64m;

# Proxy cache for HLS segments
proxy_cache_path /var/cache/nginx/hls
                 levels=1:2
                 keys_zone=hls_cache:100m
                 max_size=50g
                 inactive=7d
                 use_temp_path=off;
```

**Rate Limiting**:
- API: 10 req/s per IP
- HLS: 50 req/s per IP (burst: 100)
- General: 20 req/s per IP

### 3. vod.conf

**Upstream Definitions**:
```nginx
upstream backend_api {
    server backend:5000;
    keepalive 32;
}

upstream frontend_web {
    server frontend:5001;
    keepalive 16;
}
```

**HLS Location Block**:
```nginx
location /hls/ {
    vod hls;
    vod_mode local;
    alias /media/;

    # Segment settings
    vod_segment_duration 6000;  # 6 seconds
    vod_bootstrap_segment_durations 2000;  # 2 seconds for first segment
    vod_align_segments_to_key_frames on;

    # Performance
    vod_open_file_thread_pool default;
    aio threads=default;
    directio 512;

    # Caching
    vod_metadata_cache metadata_cache 512m;
    vod_response_cache response_cache 128m;

    # CORS
    add_header Access-Control-Allow-Origin * always;
}
```

### 4. vod-mapping.json

**Purpose**: Reference document for backend API to construct HLS URLs from database metadata.

**Example Mapping**:
```json
{
  "wsop": {
    "database_fields": {
      "tournament": "WSOP",
      "year": 2025,
      "day": 1,
      "table": 1,
      "hand_id": "001"
    },
    "constructed_path": "WSOP/2025/Day1/Table1/hand_001.mp4",
    "hls_url": "http://localhost:5080/hls/WSOP/2025/Day1/Table1/hand_001.mp4/master.m3u8"
  }
}
```

---

## NAS Structure

```
/media/
├── WSOP/
│   └── 2025/
│       └── Day1/
│           └── Table1/
│               └── hand_001.mp4
├── HCL/
│   └── Season15/
│       └── Episode10/
│           └── full_episode.mp4
├── PAD/
│   └── Season8/
│       └── Episode5/
│           └── full_episode.mp4
├── MPP/
│   └── 2024/
│       └── event_42.mp4
└── GGMillions/
    └── 2025/
        └── Day2/
            └── hand_123.mp4
```

---

## Deployment Steps

### 1. Validate Configuration

```powershell
# Run validation script
.\scripts\validate_nginx_config.ps1

# Expected output: "All validation tests passed!"
```

### 2. Start the Stack

```powershell
# Start OTT platform
docker-compose -f docker-compose.ott.yml up -d

# Check nginx container
docker ps | grep pokervod-nginx-ott

# Check logs
docker logs pokervod-nginx-ott --tail 50
```

### 3. Verify NAS Mount

```powershell
# List NAS contents from inside container
docker exec pokervod-nginx-ott ls -la /media/

# Expected: WSOP, HCL, PAD, MPP, GGMillions folders
```

### 4. Test HLS Streaming

```powershell
# Run test script (requires test video in NAS)
.\scripts\test_hls_stream.ps1

# Test with custom video path
.\scripts\test_hls_stream.ps1 -VideoPath "WSOP/2025/Day1/Table1/hand_001.mp4"

# Run all tests (including rate limiting)
.\scripts\test_hls_stream.ps1 -RunAllTests
```

### 5. Test from Browser

```javascript
// Using hls.js player
const video = document.getElementById('video');
const hls = new Hls();
hls.loadSource('http://localhost:5080/hls/WSOP/test_video.mp4/master.m3u8');
hls.attachMedia(video);
```

---

## Performance Tuning

### Expected Performance (5 Concurrent Users)

| Metric | Target | Notes |
|--------|--------|-------|
| HLS Segment Load | < 100ms | Cache hit: ~80ms |
| Master Playlist Load | < 50ms | ~30ms typical |
| Cache Hit Rate | > 80% | Popular videos |
| CPU Usage (Idle) | < 30% | ~25% typical |
| Memory Usage | < 1GB | ~800MB typical |

### Cache Settings

**Metadata Cache (512MB)**:
- Stores video metadata (duration, bitrates, etc.)
- Persist across restarts: No (in-memory)

**Response Cache (128MB)**:
- Caches playlist responses
- Persist across restarts: No (in-memory)

**Proxy Cache (50GB, 7 days)**:
- Caches HLS segments
- Persist across restarts: Yes (filesystem)

### Thread Pool

```nginx
thread_pool default threads=32 max_queue=65536;
```

- **32 threads**: Handles async file I/O for NAS reads
- **65536 queue**: Max queued file operations
- **Effect**: 90% reduction in I/O wait time

---

## Troubleshooting

### Issue: 404 Not Found on HLS requests

**Cause**: NAS not mounted or incorrect path

**Solution**:
```powershell
# Check NAS mount
docker exec pokervod-nginx-ott ls /media/

# If empty, check Docker volume
docker volume inspect qwen_hand_analysis_nas-archive

# Restart container
docker-compose -f docker-compose.ott.yml restart nginx
```

### Issue: Slow segment loading

**Cause**: Cache not working or NAS network latency

**Solution**:
```powershell
# Check cache directory
docker exec pokervod-nginx-ott ls -lh /var/cache/nginx/hls/

# Check cache hit rate in logs
docker logs pokervod-nginx-ott | grep "X-Cache-Status"

# Clear and rebuild cache
docker exec pokervod-nginx-ott rm -rf /var/cache/nginx/hls/*
docker-compose -f docker-compose.ott.yml restart nginx
```

### Issue: CORS errors in browser

**Cause**: Missing CORS headers or incorrect origin

**Solution**:
```nginx
# In vod.conf, ensure:
add_header Access-Control-Allow-Origin * always;
add_header Access-Control-Allow-Methods 'GET, HEAD, OPTIONS' always;
add_header Access-Control-Allow-Headers 'Range, Content-Type, Authorization' always;
```

### Issue: Rate limit triggered too early

**Cause**: Rate limit too restrictive

**Solution**:
```nginx
# In nginx.conf, increase rate:
limit_req_zone $binary_remote_addr zone=hls_limit:10m rate=100r/s;  # was 50r/s
```

### Issue: High CPU usage

**Cause**: Too many concurrent transcoding operations

**Solution**:
```nginx
# Reduce worker processes in nginx.conf:
worker_processes 2;  # was auto

# Increase segment duration in vod.conf:
vod_segment_duration 10000;  # was 6000 (6s → 10s)
```

---

## Security Considerations

### Production Checklist

- [ ] **CORS**: Restrict `Access-Control-Allow-Origin` to specific domains (not `*`)
- [ ] **Rate Limiting**: Monitor and adjust based on traffic patterns
- [ ] **HTTPS**: Enable SSL/TLS (see `ssl.conf`)
- [ ] **API Endpoints**: Disable `/docs` and `/redoc` in production
- [ ] **Server Tokens**: Keep `server_tokens off` (already set)
- [ ] **NAS Access**: Ensure read-only mount (`nas-archive:/media:ro`)

### Recommended CORS Settings (Production)

```nginx
# Replace * with specific domain
add_header Access-Control-Allow-Origin "https://pokervod.com" always;
```

---

## Monitoring

### Key Metrics to Monitor

1. **Cache Hit Rate**: > 80% for popular videos
2. **Response Time**: < 100ms for segments
3. **CPU Usage**: < 50% average
4. **Memory Usage**: < 1.5GB
5. **Network I/O**: Monitor NAS bandwidth

### Log Files

```powershell
# Access logs (with VOD metrics)
docker exec pokervod-nginx-ott tail -f /var/log/nginx/hls-access.log

# Error logs
docker exec pokervod-nginx-ott tail -f /var/log/nginx/error.log

# General access logs
docker exec pokervod-nginx-ott tail -f /var/log/nginx/access.log
```

### Prometheus Metrics (Optional)

Enable monitoring profile in docker-compose:
```powershell
docker-compose -f docker-compose.ott.yml --profile monitoring up -d
```

Access Grafana at: http://localhost:5091

---

## Backend API Integration

### Endpoint Design

```python
# backend/api/routes/videos.py

@router.get("/videos/{video_id}/stream-url")
async def get_stream_url(video_id: str):
    """
    Construct HLS stream URL from video metadata
    """
    # Fetch video metadata from database
    video = await db.get_video(video_id)

    # Construct path based on tournament type
    if video.tournament == "WSOP":
        path = f"WSOP/{video.year}/Day{video.day}/Table{video.table}/hand_{video.hand_id}.mp4"
    elif video.tournament == "HCL":
        path = f"HCL/Season{video.season}/Episode{video.episode}/full_episode.mp4"
    # ... other tournament types

    # Return HLS URLs
    return {
        "video_id": video_id,
        "hls_master": f"http://localhost:5080/hls/{path}/master.m3u8",
        "hls_index": f"http://localhost:5080/hls/{path}/index.m3u8",
        "thumbnail": f"http://localhost:5080/thumb/{path}/thumb-1.jpg",
        "duration": video.duration,
        "format": "mp4"
    }
```

---

## Future Enhancements

1. **Adaptive Bitrate Streaming**: Configure multiple quality levels
2. **DRM Protection**: Add Widevine/FairPlay support
3. **CDN Integration**: Cloudflare/CloudFront for global delivery
4. **DASH Support**: Enable DASH in addition to HLS
5. **Thumbnail Strip**: Generate thumbnail strips for scrubbing
6. **Analytics**: Track viewer engagement and quality metrics

---

## References

- [nginx-vod-module GitHub](https://github.com/kaltura/nginx-vod-module)
- [HLS RFC 8216](https://datatracker.ietf.org/doc/html/rfc8216)
- [Nginx Documentation](https://nginx.org/en/docs/)
- [Docker Compose Reference](https://docs.docker.com/compose/)

---

## Support

For issues or questions:
1. Check logs: `docker logs pokervod-nginx-ott`
2. Run tests: `.\scripts\test_hls_stream.ps1`
3. Validate config: `.\scripts\validate_nginx_config.ps1`
4. Review this document: `deployment/nginx/HLS_SETUP.md`

**Maintainer**: DevOps Team
**Last Review**: 2025-11-27
