# NAS 병목 현상 해결 방안

## 문제 분석

### 병목 발생 시나리오
```
동시 접속자 10명 × 1080p 영상 (~10Mbps) = 100Mbps+
추가로 Seek 동작 시 랜덤 I/O 발생 → NAS 디스크 병목
```

### 주요 병목 지점
1. **네트워크**: NAS ↔ App Server 구간
2. **디스크 I/O**: NAS HDD의 랜덤 읽기 성능
3. **프로토콜 오버헤드**: SMB/NFS 메타데이터 처리

---

## 해결 방안

### Solution 1: NGINX Proxy Cache (SSD 티어링)

**개념**: App Server의 SSD에 자주 재생되는 영상을 캐싱

```
┌─────────────┐     ┌─────────────────────────────────┐     ┌─────────┐
│   Browser   │────▶│  NGINX (SSD Cache Layer)        │────▶│   NAS   │
│             │     │  /mnt/ssd/cache (500GB~1TB)     │     │  (HDD)  │
└─────────────┘     └─────────────────────────────────┘     └─────────┘
                              │
                              ▼
                    Cache HIT → SSD에서 직접 서빙
                    Cache MISS → NAS에서 읽고 캐싱
```

**NGINX 설정 예시:**
```nginx
# 캐시 경로 설정 (SSD)
proxy_cache_path /mnt/ssd/cache levels=1:2 keys_zone=video_cache:100m
                 max_size=500g inactive=7d use_temp_path=off;

# Byte-Range 캐싱 (Seek 지원)
slice 1m;
proxy_cache_key $uri$is_args$args$slice_range;
proxy_set_header Range $slice_range;
proxy_cache_valid 200 206 7d;

# 캐시 설정
location /stream/ {
    proxy_pass http://nas_backend/;
    proxy_cache video_cache;

    # Thundering Herd 방지
    proxy_cache_lock on;
    proxy_cache_lock_timeout 5s;
    proxy_cache_background_update on;
    proxy_cache_use_stale updating;

    # 대역폭 제한 (선택적)
    limit_rate_after 10m;
    limit_rate 2m;
}
```

**참고**: [Smart Byte-Range Caching with NGINX](https://blog.nginx.org/blog/smart-efficient-byte-range-caching-nginx)

---

### Solution 2: HLS Adaptive Streaming (nginx-vod-module)

**개념**: MP4를 실시간으로 HLS 세그먼트로 변환, 적응형 비트레이트 지원

```
┌─────────────┐     ┌─────────────────────────────────┐     ┌─────────┐
│   Browser   │────▶│  nginx-vod-module               │────▶│   NAS   │
│ (Video.js)  │     │  MP4 → HLS (on-the-fly)         │     │  (.mp4) │
└─────────────┘     └─────────────────────────────────┘     └─────────┘
                              │
                    .m3u8 playlist + .ts segments
```

**장점:**
- 적응형 비트레이트: 네트워크 상황에 따라 품질 자동 조절
- Seek 최적화: 6초 단위 세그먼트로 빠른 탐색
- 캐싱 효율: 세그먼트 단위 캐싱 가능

**Docker 설정:**
```yaml
services:
  nginx-vod:
    image: kaltura/nginx-vod-module
    volumes:
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/mnt/archive:ro
      - ./cache:/var/cache/nginx
    ports:
      - "80:80"
```

**참고**: [kaltura/nginx-vod-module](https://github.com/kaltura/nginx-vod-module)

---

### Solution 3: Tiered Storage (Hot/Cold)

**개념**: 최근/인기 영상은 SSD에, 나머지는 NAS에 저장

```
┌─────────────────────────────────────────────────────────┐
│                    Storage Tiers                         │
├─────────────────────────────────────────────────────────┤
│  HOT (SSD 1TB)     │  최근 7일 + 조회수 Top 100         │
│  ─────────────────────────────────────────────────────  │
│  COLD (NAS 1PB)    │  나머지 전체 아카이브              │
└─────────────────────────────────────────────────────────┘
```

**자동 티어링 로직:**
```python
def auto_tier_video(file_id: str):
    stats = get_video_stats(file_id)

    # HOT 조건: 최근 7일 내 3회 이상 재생
    is_hot = (
        stats['last_played'] > now() - timedelta(days=7) and
        stats['play_count_7d'] >= 3
    )

    if is_hot and not is_on_ssd(file_id):
        copy_to_ssd(file_id)  # NAS → SSD 복사
    elif not is_hot and is_on_ssd(file_id):
        remove_from_ssd(file_id)  # SSD에서 삭제 (NAS 유지)
```

---

### Solution 4: SMB → NFS 프로토콜 변경

**벤치마크 결과:**
| 프로토콜 | 대용량 순차 읽기 | 소용량 랜덤 읽기 |
|---------|-----------------|-----------------|
| SMB3 | 90-100 Mbps | 느림 |
| NFS v4.2 | 90-100 Mbps | 빠름 |

**NFS가 더 나은 경우:**
- Linux 기반 서버 (Docker)
- 소용량 파일 많은 경우 (썸네일, 메타데이터)

**NFS 마운트 최적화:**
```bash
mount -t nfs4 GGPWSOP:/archive /mnt/archive \
    -o rsize=1048576,wsize=1048576,hard,intr,noatime
```

**참고**: [NFS vs SMB Performance](https://blog.ja-ke.tech/2019/08/27/nas-performance-sshfs-nfs-smb.html)

---

### Solution 5: Hardware Transcoding (선택적)

**개념**: 4K 원본을 1080p/720p로 실시간 트랜스코딩

```
┌─────────────┐     ┌─────────────────────────────────┐     ┌─────────┐
│   Browser   │────▶│  Jellyfin / FFmpeg              │────▶│   NAS   │
│             │     │  + GPU (Intel QSV / NVIDIA)     │     │  (4K)   │
└─────────────┘     └─────────────────────────────────┘     └─────────┘
                              │
                         1080p/720p 변환
```

**장점:**
- 대역폭 절감: 4K(~25Mbps) → 1080p(~8Mbps)
- 더 많은 동시 접속 가능

**참고**: [Jellyfin Hardware Acceleration](https://jellyfin.org/docs/general/administration/hardware-selection/)

---

## 추천 아키텍처

### Phase 1 MVP: NGINX Cache + Slice

```
┌─────────────────────────────────────────────────────────────────────┐
│                         App Server                                   │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │                    NGINX                                       │ │
│  │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐        │ │
│  │  │ SSD Cache   │    │ Slice 1MB   │    │ Byte-Range  │        │ │
│  │  │ 500GB       │    │ Segments    │    │ Support     │        │ │
│  │  └─────────────┘    └─────────────┘    └─────────────┘        │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│                              ▼                                      │
│                    ┌─────────────────┐                             │
│                    │ NAS (SMB/NFS)   │                             │
│                    │ Read-only Mount │                             │
│                    └─────────────────┘                             │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Phase 2: HLS + Tiered Storage

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │                 nginx-vod-module                               │ │
│  │  - HLS Adaptive Streaming                                      │ │
│  │  - Multi-bitrate support                                       │ │
│  │  - Segment caching                                             │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│              ┌───────────────┴───────────────┐                     │
│              ▼                               ▼                     │
│     ┌─────────────────┐            ┌─────────────────┐            │
│     │   SSD (HOT)     │            │   NAS (COLD)    │            │
│     │   1TB           │            │   1PB           │            │
│     │   Popular       │            │   Archive       │            │
│     └─────────────────┘            └─────────────────┘            │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 예상 성능 개선

| 시나리오 | 개선 전 | 개선 후 |
|---------|--------|--------|
| 첫 재생 (Cache Miss) | 3-5초 버퍼링 | 1-2초 |
| 재생 중 Seek | 2-3초 대기 | 즉시 (<0.5초) |
| 동시 접속자 (같은 영상) | 5명 | 20명+ |
| 동시 접속자 (다른 영상) | 5명 | 10명 |

---

## 참고 자료

- [NGINX Byte-Range Caching](https://blog.nginx.org/blog/smart-efficient-byte-range-caching-nginx)
- [NGINX Cache Placement Strategies](https://blog.nginx.org/blog/cache-placement-strategies-nginx-plus)
- [kaltura/nginx-vod-module](https://github.com/kaltura/nginx-vod-module)
- [NFS vs SMB Performance](https://blog.ja-ke.tech/2019/08/27/nas-performance-sshfs-nfs-smb.html)
- [Jellyfin Hardware Selection](https://jellyfin.org/docs/general/administration/hardware-selection/)
- [Jellyfin Performance Optimization](https://toxigon.com/optimizing-jellyfin-performance-on-your-nas)
