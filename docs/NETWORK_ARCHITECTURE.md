# PokerVOD OTT - Network Architecture

## Overview

포커 OTT 플랫폼의 네트워크 아키텍처 설계 문서입니다. 외부 접속과 내부 NAS 연결을 모두 지원합니다.

---

## Network Topology (ASCII Diagram)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                               │
│                            EXTERNAL INTERNET                                  │
│                                                                               │
└─────────────────────┬───────────────────────────────────────────────────────┘
                      │
                      │ HTTPS (443)
                      │
          ┌───────────▼──────────────┐
          │  Cloudflare Tunnel       │
          │  (Automatic HTTPS)       │
          │  *.your-domain.com       │
          └───────────┬──────────────┘
                      │
                      │ HTTP (80)
                      │
┌─────────────────────┼───────────────────────────────────────────────────────┐
│                     │         DOCKER NETWORK (172.25.0.0/16)                 │
│                     │                                                         │
│         ┌───────────▼──────────────┐                                         │
│         │   Nginx Reverse Proxy    │                                         │
│         │   (kaltura/nginx-vod)    │                                         │
│         │   172.25.0.2:80          │                                         │
│         └───┬──────────┬──────┬────┘                                         │
│             │          │      │                                              │
│             │          │      │                                              │
│   ┌─────────▼───┐  ┌──▼──────▼────┐  ┌────────────┐                        │
│   │  Frontend   │  │   Backend     │  │   Redis    │                        │
│   │  (Next.js)  │  │   (FastAPI)   │  │  Cache/Q   │                        │
│   │ 172.25.0.3  │  │  172.25.0.4   │  │ 172.25.0.6 │                        │
│   └─────────────┘  └───────┬───────┘  └────────────┘                        │
│                            │                                                 │
│                    ┌───────▼──────────┐                                      │
│                    │   PostgreSQL     │                                      │
│                    │   (Database)     │                                      │
│                    │   172.25.0.5     │                                      │
│                    └──────────────────┘                                      │
│                                                                               │
└───────────────────────────────────────────────────────────────────────────────┘
                      │
                      │ SMB (445)
                      │
          ┌───────────▼──────────────┐
          │   Windows Host           │
          │   Docker Desktop         │
          │   App Server             │
          └───────────┬──────────────┘
                      │
                      │ SMB Mount
                      │ //GGPWSOP/docker/GGPNAs/ARCHIVE
                      │
          ┌───────────▼──────────────┐
          │   NAS (GGPWSOP)          │
          │   - SMB File Server      │
          │   - 1080p MP4 Videos     │
          │   - TB-scale Storage     │
          └──────────────────────────┘
```

---

## Component Breakdown

### 1. External Access Layer

#### Cloudflare Tunnel (권장)
- **장점**:
  - HTTPS 자동 설정 (Let's Encrypt)
  - DDoS 방어 (Cloudflare Network)
  - 포트포워딩 불필요
  - Zero Trust 보안
  - 무료 (5 concurrent connections)

- **설정 방법**:
  ```bash
  # 1. Cloudflare 대시보드에서 Tunnel 생성
  # https://one.dash.cloudflare.com/

  # 2. 토큰 복사 후 .env.ott 파일에 추가
  CLOUDFLARE_TUNNEL_TOKEN=your_token_here

  # 3. Docker Compose 실행
  docker-compose -f docker-compose.ott.yml --profile external up -d
  ```

#### 대안 1: VPN (OpenVPN / WireGuard)
- **장점**: 완전한 네트워크 액세스
- **단점**: 클라이언트 설정 필요, 복잡도 증가

#### 대안 2: 포트포워딩 + DDNS
- **장점**: 직접 제어 가능
- **단점**: 보안 취약, 포트포워딩 설정 필요

---

### 2. Internal Network (Docker Bridge)

#### Network Configuration
```yaml
networks:
  ott-network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.25.0.0/16
          gateway: 172.25.0.1
```

#### Service IP Allocation
| Service | IP Address | Purpose |
|---------|------------|---------|
| Nginx | 172.25.0.2 | Reverse Proxy + HLS |
| Frontend | 172.25.0.3 | Next.js Web UI |
| Backend | 172.25.0.4 | FastAPI + Gemini |
| PostgreSQL | 172.25.0.5 | Database |
| Redis | 172.25.0.6 | Cache + Queue |
| Cloudflared | 172.25.0.7 | Tunnel Connector |

---

### 3. Storage Layer

#### NAS Mount (SMB Protocol)

**Windows Docker Desktop 설정**:

1. **File Sharing 활성화**:
   ```
   Docker Desktop > Settings > Resources > File Sharing
   > Add: //GGPWSOP/docker/GGPNAs/ARCHIVE
   ```

2. **Docker Compose 볼륨 마운트**:
   ```yaml
   volumes:
     - //GGPWSOP/docker/GGPNAs/ARCHIVE:/media:ro
   ```

3. **트러블슈팅**:
   ```powershell
   # NAS 연결 테스트
   net use \\GGPWSOP\docker\GGPNAs\ARCHIVE

   # 마운트 확인
   docker exec pokervod-nginx-ott ls /media
   ```

#### SSD Cache Layer

**캐시 구조**:
```
D:\AI\claude01\qwen_hand_analysis\
├── cache/
│   ├── nginx/
│   │   ├── hls/           # HLS 세그먼트 캐시 (50GB)
│   │   └── metadata/      # VOD 메타데이터 캐시 (512MB)
│   └── redis/             # Redis 데이터 (1GB)
└── data/
    ├── postgres/          # PostgreSQL 데이터
    └── redis/             # Redis AOF/RDB
```

**캐시 정책**:
- HLS 세그먆트: 7일 inactive 후 삭제 (LRU)
- 메타데이터: 메모리 캐시 (512MB)
- Redis: allkeys-lru 정책

---

## Port Mapping

### External Ports (Cloudflare Tunnel)
| Protocol | Port | Service | Public Access |
|----------|------|---------|---------------|
| HTTPS | 443 | Cloudflare → Nginx | Yes |
| WSS | 443 | WebSocket (Progress) | Yes |

### Host Ports (Docker Desktop)
| Protocol | Port | Service | Access |
|----------|------|---------|--------|
| HTTP | 80 | Nginx | Localhost only |
| HTTP | 7000 | Backend API | Localhost only |
| HTTP | 3000 | Frontend | Localhost only |
| TCP | 5432 | PostgreSQL | Localhost only |
| TCP | 6379 | Redis | Localhost only |

### Container Network Ports
| Service | Port | Protocol |
|---------|------|----------|
| Nginx | 80/443 | HTTP/HTTPS |
| Backend | 7000 | HTTP |
| Frontend | 3000 | HTTP |
| PostgreSQL | 5432 | TCP |
| Redis | 6379 | TCP |

---

## Security Architecture

### 1. Network Security

```
┌─────────────────────────────────────────┐
│  Cloudflare Network (Layer 7)           │
│  - DDoS Protection                      │
│  - WAF (Web Application Firewall)      │
│  - Rate Limiting                        │
└───────────────┬─────────────────────────┘
                │
        ┌───────▼────────┐
        │  Nginx (L7)    │
        │  - Rate Limit  │
        │  - CORS        │
        │  - Auth Proxy  │
        └───────┬────────┘
                │
        ┌───────▼────────┐
        │  Backend Auth  │
        │  - JWT         │
        │  - API Keys    │
        └────────────────┘
```

### 2. Firewall Rules (Windows Defender)

```powershell
# Docker Desktop 포트만 허용
New-NetFirewallRule -DisplayName "PokerVOD Docker" `
    -Direction Inbound `
    -LocalPort 80,443,3000,7000 `
    -Protocol TCP `
    -Action Allow `
    -Profile Private
```

### 3. Secret Management

**환경변수 방식 (권장)**:
```bash
# .env.ott (Git ignore 필수)
DB_PASSWORD=***
API_KEY_SECRET=***
JWT_SECRET=***
GEMINI_API_KEY=***
CLOUDFLARE_TUNNEL_TOKEN=***
```

**Docker Secrets 방식 (고급)**:
```yaml
secrets:
  db_password:
    file: ./secrets/db_password.txt
  gemini_key:
    file: ./secrets/gemini_key.txt
```

---

## Performance Optimization

### 1. Connection Pooling

```
Client → Nginx (keepalive 32) → Backend (workers 4)
                              → PostgreSQL (pool 20)
                              → Redis (pool 10)
```

### 2. Caching Strategy

| Layer | Type | TTL | Size |
|-------|------|-----|------|
| Cloudflare | Edge Cache | 7d | Unlimited |
| Nginx | Proxy Cache | 5m - 1y | 50GB |
| Redis | Application Cache | Variable | 1GB |
| PostgreSQL | Query Cache | N/A | Auto |

### 3. Resource Limits

```yaml
deploy:
  resources:
    limits:
      cpus: '2.0'
      memory: 4G
    reservations:
      cpus: '1.0'
      memory: 2G
```

**권장 호스트 사양**:
- CPU: 6 cores (Intel i5/i7 or AMD Ryzen 5/7)
- RAM: 12GB (Docker에 8GB 할당)
- Storage: 100GB SSD (50GB cache + 50GB DB/logs)
- Network: 100Mbps+ (동시 5명 스트리밍)

---

## Monitoring & Logging

### Log Aggregation

```
D:\AI\claude01\qwen_hand_analysis\logs\
├── nginx/
│   ├── access.log       # HTTP 요청
│   ├── error.log        # 에러
│   └── hls-access.log   # HLS 스트리밍
├── backend/
│   ├── access.log       # API 요청
│   └── error.log        # 애플리케이션 에러
└── postgres/
    └── postgresql.log   # DB 쿼리
```

### Metrics (Prometheus + Grafana)

```bash
# 모니터링 스택 시작
docker-compose -f docker-compose.ott.yml --profile monitoring up -d

# Grafana 접속: http://localhost:3001
# Username: admin
# Password: (환경변수 GRAFANA_ADMIN_PASSWORD)
```

---

## Troubleshooting

### 1. NAS 마운트 실패
```powershell
# 연결 테스트
net use \\GGPWSOP\docker\GGPNAs\ARCHIVE

# Docker 볼륨 확인
docker exec pokervod-nginx-ott ls /media
```

### 2. Cloudflare Tunnel 연결 실패
```bash
# 로그 확인
docker logs pokervod-tunnel

# 토큰 확인
echo $CLOUDFLARE_TUNNEL_TOKEN
```

### 3. HLS 스트리밍 404
```bash
# Nginx 로그 확인
docker exec pokervod-nginx-ott tail -f /var/log/nginx/hls-access.log

# 파일 경로 확인
docker exec pokervod-nginx-ott ls /media
```

---

## References

- [nginx-vod-module Documentation](https://github.com/kaltura/nginx-vod-module)
- [Cloudflare Tunnel Guide](https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/)
- [Docker Networking](https://docs.docker.com/network/)
