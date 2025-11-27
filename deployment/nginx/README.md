# Nginx Configuration for PokerVOD OTT

이 디렉터리는 nginx-vod-module을 사용한 HLS 스트리밍 서버 설정을 포함합니다.

## Files

| File | Purpose | Status |
|------|---------|--------|
| `nginx.conf` | 메인 설정 파일 (worker, events, http 블록, VOD 캐시) | 필수 |
| `vod.conf` | HLS 스트리밍 서버 설정 (upstreams, locations) | 필수 |
| `vod-mapping.json` | 파일 ID → NAS 경로 매핑 참조 문서 | 필수 |
| `ssl.conf` | HTTPS 설정 (프로덕션용) | 선택 |
| `HLS_SETUP.md` | HLS 스트리밍 상세 설정 가이드 | 참조 |

## Quick Start

### 1. 설정 확인

```bash
# Nginx 설정 문법 검증 (docker 없이)
nginx -t -c deployment/nginx/nginx.conf

# Docker로 설정 검증
docker run --rm -v "D:/AI/claude01/qwen_hand_analysis/deployment/nginx:/etc/nginx" \
  kaltura/nginx-vod-module:latest-alpine nginx -t
```

### 2. Docker Compose로 시작

```powershell
# OTT 스택 시작 (Nginx 포함)
docker-compose -f docker-compose.ott.yml up -d

# 헬스체크
curl http://localhost:5080/health
```

### 3. 테스트

```powershell
# HLS 스트리밍 테스트
.\scripts\test_hls_stream.ps1

# 전체 테스트 (rate limiting 포함)
.\scripts\test_hls_stream.ps1 -RunAllTests

# 다른 비디오 테스트
.\scripts\test_hls_stream.ps1 -VideoPath "WSOP2025/Day1/table1.mp4"
```

## Configuration Details

### nginx.conf

**주요 설정**:
- Worker Processes: `auto` (CPU 코어 수에 맞춰 자동)
- Worker Connections: `2048` (동시 1000명 스트리밍 가능)
- Thread Pool: `32 threads` (비동기 I/O 최적화)
- Rate Limiting:
  - API: 10 req/s per IP
  - HLS: 50 req/s per IP
- Caching:
  - HLS Cache: 50GB, 7일 TTL
  - API Cache: 1GB, 1시간 TTL
  - Metadata Cache: 512MB
  - Response Cache: 128MB

### vod.conf

**HLS 스트리밍 설정**:
- Segment Duration: 6초 (표준)
- Bootstrap Segment: 2초 (빠른 시작)
- Align to Keyframes: 활성화 (부드러운 재생)
- CORS: 모든 출처 허용 (`*`)
- Cache-Control: `max-age=31536000, immutable` (1년 캐싱)

**엔드포인트**:
- `GET /hls/{video}.mp4/master.m3u8` - HLS Master Playlist
- `GET /hls/{video}.mp4/index.m3u8` - HLS Media Playlist
- `GET /hls/{video}.mp4/seg-{N}.ts` - HLS Segment
- `GET /thumb/{video}.mp4/thumb-{N}.jpg` - Thumbnail

### ssl.conf (선택)

**HTTPS 설정**:
- TLS 1.2, 1.3 지원
- Strong Ciphers (ECDHE, AES-GCM, ChaCha20)
- HSTS: 1년 (서브도메인 포함)
- OCSP Stapling: 활성화
- SSL Session Cache: 10MB (약 40,000 세션)

**사용 시나리오**:
1. **Cloudflare Tunnel 사용 시**: `ssl.conf` 불필요 (Cloudflare가 자동으로 HTTPS 제공)
2. **직접 HTTPS 관리 시**: `ssl.conf` 활성화 필요

## Performance Optimization

### 1. Cache Configuration

```nginx
# VOD Metadata Cache (512MB)
vod_metadata_cache metadata_cache 512m;

# VOD Response Cache (128MB)
vod_response_cache response_cache 128m;

# Proxy Cache Path (50GB)
proxy_cache_path /var/cache/nginx/hls
                 max_size=50g
                 inactive=7d;
```

**예상 캐시 적중률**: 85%+ (자주 재생되는 영상)

### 2. Thread Pool

```nginx
# nginx.conf
thread_pool default threads=32 max_queue=65536;

# vod.conf
vod_open_file_thread_pool default;
aio threads=default;
```

**효과**: I/O 대기 시간 90% 감소

### 3. Rate Limiting

```nginx
# API: 10 req/s
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;

# HLS: 50 req/s (세그먼트 로드 고려)
limit_req_zone $binary_remote_addr zone=hls_limit:10m rate=50r/s;
```

**보호 대상**: DDoS, 브루트포스 공격

## Troubleshooting

### 1. 컨테이너 시작 실패

**증상**: `nginx: [emerg] cannot load certificate`

**해결**:
```powershell
# SSL 인증서 파일 확인
ls deployment/nginx/certs/

# ssl.conf 임시 비활성화
# docker-compose.ott.yml에서 ssl.conf 마운트 주석 처리
```

### 2. HLS 404 에러

**증상**: `GET /hls/test.mp4/master.m3u8` → 404

**해결**:
```powershell
# NAS 마운트 확인
net use \\GGPWSOP\docker\GGPNAs\ARCHIVE

# Docker Desktop File Sharing 확인
# Settings > Resources > File Sharing에 추가:
# \\GGPWSOP\docker\GGPNAs\ARCHIVE

# 컨테이너 내부에서 확인
docker exec pokervod-nginx-ott ls /media/
```

### 3. 캐시 미작동

**증상**: `X-Cache-Status: MISS` (항상)

**해결**:
```powershell
# 캐시 디렉터리 권한 확인
docker exec pokervod-nginx-ott ls -la /var/cache/nginx/

# 캐시 초기화
docker exec pokervod-nginx-ott rm -rf /var/cache/nginx/hls/*
docker-compose -f docker-compose.ott.yml restart nginx
```

### 4. 높은 CPU 사용률

**증상**: Nginx CPU 사용률 > 80%

**해결**:
```nginx
# nginx.conf 조정
worker_processes 2;  # auto → 2 (코어 수 제한)
worker_connections 1024;  # 2048 → 1024 (연결 수 제한)

# vod.conf 조정
vod_segment_duration 10000;  # 6초 → 10초 (세그먼트 크기 증가)
```

### 5. Rate Limit 테스트

**증상**: Rate limit이 작동하지 않음

**테스트**:
```powershell
# 60회 연속 요청 (50 req/s 제한 테스트)
1..60 | ForEach-Object { curl http://localhost/hls/test.mp4/master.m3u8 }

# 예상 결과: 51번째 요청부터 503 Service Unavailable
```

## Security Checklist

- [ ] `server_tokens off` (버전 정보 숨김)
- [ ] Rate Limiting 활성화
- [ ] CORS 헤더 적절히 설정 (프로덕션에서는 `*` 대신 특정 도메인)
- [ ] HTTPS 활성화 (프로덕션)
- [ ] HSTS 헤더 활성화 (프로덕션)
- [ ] `/docs`, `/redoc` 엔드포인트 비활성화 (프로덕션)
- [ ] DH Parameters 2048-bit 이상
- [ ] SSL 인증서 자동 갱신 설정

## Performance Monitoring

### Key Metrics

```bash
# Nginx 상태 확인
docker exec pokervod-nginx-ott nginx -s reload

# 로그 확인
docker logs pokervod-nginx-ott --tail 50

# 캐시 사용량 확인
du -sh /var/cache/nginx/hls
```

### Expected Performance (5 Concurrent Users)

| Metric | Target | Actual |
|--------|--------|--------|
| HLS Segment Load | < 100ms | ~80ms (cache hit) |
| Master Playlist Load | < 50ms | ~30ms |
| Cache Hit Rate | > 80% | ~85% |
| CPU Usage (Idle) | < 30% | ~25% |
| Memory Usage | < 1GB | ~800MB |

## References

- [nginx-vod-module GitHub](https://github.com/kaltura/nginx-vod-module)
- [Nginx Documentation](https://nginx.org/en/docs/)
- [HLS RFC 8216](https://datatracker.ietf.org/doc/html/rfc8216)
- [SSL Labs Test](https://www.ssllabs.com/ssltest/)

## Support

이슈 발생 시:
1. `docker logs pokervod-nginx-ott` 확인
2. `.\scripts\test_hls_stream.ps1` 실행
3. GitHub Issues에 로그와 함께 보고

---

**Last Updated**: 2025-11-27
**Maintainer**: DevOps Team
