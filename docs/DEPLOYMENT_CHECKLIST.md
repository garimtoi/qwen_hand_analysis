# PokerVOD OTT - Deployment Checklist

포커 OTT 플랫폼 배포를 위한 완전한 체크리스트입니다.

---

## Pre-Deployment Checklist

### 1. 시스템 요구사항 확인

#### 하드웨어
- [ ] CPU: 6 cores 이상 (Intel i5/i7 or AMD Ryzen 5/7)
- [ ] RAM: 16GB 이상 (Docker에 최소 8GB 할당)
- [ ] Storage:
  - [ ] OS/앱: 50GB SSD
  - [ ] 캐시: 50GB SSD (nginx HLS cache)
  - [ ] 데이터: 20GB SSD (PostgreSQL + Redis)
- [ ] Network: 100Mbps 이상 (동시 5명 1080p 스트리밍)

#### 소프트웨어
- [ ] Windows 10/11 Pro (Docker Desktop 지원)
- [ ] Docker Desktop 4.25+ 설치 확인
  ```powershell
  docker --version
  docker-compose --version
  ```
- [ ] WSL 2 백엔드 활성화 (Docker Desktop > Settings > General)
- [ ] Hyper-V 활성화 (Windows 기능)

#### NAS 연결
- [ ] NAS (GGPWSOP) 네트워크 연결 확인
  ```powershell
  net use \\GGPWSOP\docker\GGPNAs\ARCHIVE
  ```
- [ ] Docker Desktop > Settings > Resources > File Sharing 추가
  ```
  \\GGPWSOP\docker\GGPNAs\ARCHIVE
  ```
- [ ] 읽기 권한 확인 (쓰기 불필요)

---

### 2. 환경변수 설정

#### .env.ott 파일 생성
```bash
cd D:\AI\claude01\qwen_hand_analysis
cp .env.ott.example .env.ott
```

#### 필수 환경변수 설정
- [ ] `DB_PASSWORD` (강력한 비밀번호 생성)
  ```powershell
  # PowerShell로 랜덤 비밀번호 생성
  -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 32 | % {[char]$_})
  ```
- [ ] `GEMINI_API_KEY` (Google AI Studio에서 발급)
  - 발급: https://aistudio.google.com/app/apikey
- [ ] `API_KEY_SECRET` (백엔드 인증용)
  ```powershell
  openssl rand -hex 32
  ```
- [ ] `JWT_SECRET` (세션 관리용)
  ```powershell
  openssl rand -hex 32
  ```
- [ ] `CLOUDFLARE_TUNNEL_TOKEN` (외부 접속용)
  - 생성: https://one.dash.cloudflare.com/

#### 선택 환경변수
- [ ] `GRAFANA_ADMIN_PASSWORD` (모니터링 사용시)
- [ ] `GCP_PROJECT_ID` (Firestore 사용시)

---

### 3. 디렉터리 구조 생성

```bash
cd D:\AI\claude01\qwen_hand_analysis

# 캐시 디렉터리
mkdir -p cache/nginx/hls
mkdir -p cache/nginx/metadata

# 데이터 디렉터리
mkdir -p data/postgres
mkdir -p data/redis

# 로그 디렉터리
mkdir -p logs/nginx
mkdir -p logs/backend
mkdir -p logs/postgres
mkdir -p logs/redis

# 백업 디렉터리
mkdir -p backups/postgres

# SSL 인증서 (Cloudflare Tunnel 사용시 불필요)
mkdir -p deployment/nginx/certs

# Secrets
mkdir -p secrets
```

권한 설정:
```powershell
icacls data /grant Everyone:(OI)(CI)F
icacls logs /grant Everyone:(OI)(CI)F
icacls cache /grant Everyone:(OI)(CI)F
```

---

### 4. GCP 서비스 계정 설정 (Firestore 사용시)

- [ ] GCP Console에서 서비스 계정 생성
  - 역할: `Firestore User`, `Storage Object Viewer`
- [ ] JSON 키 다운로드
- [ ] 키 파일 복사
  ```bash
  cp path/to/key.json secrets/gcp-service-account.json
  ```
- [ ] 환경변수 확인 (.env.ott)
  ```bash
  GOOGLE_APPLICATION_CREDENTIALS=/app/secrets/gcp-service-account.json
  ```

---

## Deployment Steps

### Phase 1: 로컬 테스트 (필수)

#### 1.1 Docker Compose 빌드
```bash
cd D:\AI\claude01\qwen_hand_analysis
docker-compose -f docker-compose.ott.yml build --no-cache
```

체크:
- [ ] 빌드 에러 없음
- [ ] 모든 이미지 생성 완료

#### 1.2 로컬 스택 시작 (외부 접속 없이)
```bash
docker-compose -f docker-compose.ott.yml --env-file .env.ott up -d
```

체크:
- [ ] 모든 컨테이너 실행 중
  ```bash
  docker ps
  ```
- [ ] 헬스체크 통과
  ```bash
  docker ps --filter "health=unhealthy"  # 결과가 없어야 함
  ```

#### 1.3 서비스 헬스체크
```powershell
# Nginx
curl http://localhost/health

# Backend API
curl http://localhost:7000/health

# Frontend
curl http://localhost:3000

# PostgreSQL
docker exec pokervod-db-ott pg_isready -U pokervod

# Redis
docker exec pokervod-redis-ott redis-cli ping
```

모든 응답이 정상이어야 함.

#### 1.4 NAS 마운트 확인
```bash
# Nginx 컨테이너에서 NAS 파일 확인
docker exec pokervod-nginx-ott ls /media

# Backend 컨테이너에서 확인
docker exec pokervod-api-ott ls /media
```

체크:
- [ ] NAS 디렉터리 목록 표시됨
- [ ] 영상 파일 접근 가능

#### 1.5 HLS 스트리밍 테스트
```bash
# 샘플 영상으로 HLS 테스트 (NAS에 sample.mp4 있다고 가정)
curl http://localhost/hls/sample.mp4/master.m3u8
```

응답:
- [ ] m3u8 플레이리스트 반환됨
- [ ] 404 에러 없음

#### 1.6 로그 확인
```bash
# 에러 로그 확인
docker logs pokervod-nginx-ott
docker logs pokervod-api-ott
docker logs pokervod-db-ott
docker logs pokervod-redis-ott
```

체크:
- [ ] 치명적 에러(ERROR/CRITICAL) 없음
- [ ] 경고(WARNING)만 있다면 검토 후 진행

---

### Phase 2: 외부 접속 설정 (Cloudflare Tunnel)

#### 2.1 Cloudflare Tunnel 생성

1. Cloudflare Zero Trust 대시보드 접속
   - https://one.dash.cloudflare.com/

2. Tunnel 생성
   - **Networks** > **Tunnels** > **Create a tunnel**
   - Tunnel 이름: `pokervod-ott`
   - Connector 타입: `Cloudflared`

3. Public Hostname 설정
   | Subdomain | Domain | Service | Path |
   |-----------|--------|---------|------|
   | poker-ott | your-domain.com | http://nginx:80 | / |

4. 토큰 복사
   - `.env.ott` 파일에 추가
     ```
     CLOUDFLARE_TUNNEL_TOKEN=your_token_here
     ```

#### 2.2 Cloudflared 컨테이너 시작
```bash
docker-compose -f docker-compose.ott.yml --env-file .env.ott --profile external up -d cloudflared
```

체크:
- [ ] cloudflared 컨테이너 실행 중
- [ ] Cloudflare 대시보드에서 "Healthy" 상태

#### 2.3 외부 접속 테스트
```bash
curl https://poker-ott.your-domain.com/health
```

응답:
- [ ] `{"status": "healthy"}` 반환
- [ ] HTTPS 인증서 유효

#### 2.4 브라우저 테스트
- [ ] https://poker-ott.your-domain.com 접속
- [ ] 프론트엔드 로딩
- [ ] HLS 스트리밍 재생 테스트

---

### Phase 3: 모니터링 설정 (선택)

#### 3.1 Prometheus + Grafana 시작
```bash
docker-compose -f docker-compose.ott.yml --env-file .env.ott --profile monitoring up -d
```

#### 3.2 Grafana 접속
- URL: http://localhost:3001
- Username: `admin`
- Password: `.env.ott`의 `GRAFANA_ADMIN_PASSWORD`

#### 3.3 대시보드 추가
1. **Configuration** > **Data Sources** > **Add data source**
   - Type: Prometheus
   - URL: http://prometheus:9090

2. **Dashboards** > **Import**
   - Dashboard ID: `1860` (Node Exporter)
   - Dashboard ID: `9628` (PostgreSQL)

---

## Post-Deployment Verification

### 1. 기능 테스트 체크리스트

#### Frontend
- [ ] 홈페이지 로딩
- [ ] 영상 목록 표시
- [ ] 영상 클릭 시 플레이어 로딩
- [ ] HLS 스트리밍 재생
- [ ] Seek 동작
- [ ] 전체화면 모드

#### Backend API
- [ ] `/api/health` 응답
- [ ] `/api/videos/gcs` - 영상 목록 조회
- [ ] `/api/analyze` - 영상 분석 요청 (Gemini)
- [ ] `/api/hands/{video_id}` - 핸드 데이터 조회
- [ ] WebSocket `/ws/progress/{job_id}` - 실시간 진행률

#### Streaming
- [ ] HLS master playlist 접근
- [ ] Segment 다운로드
- [ ] 캐시 동작 확인 (2번째 요청 시 빠른 응답)
- [ ] 동시 5명 스트리밍 부하 테스트

### 2. 성능 메트릭 확인

```bash
# Docker 리소스 사용량
docker stats

# Nginx 응답 시간
docker exec pokervod-nginx-ott tail -f /var/log/nginx/vod-access.log | grep "rt="

# PostgreSQL 쿼리 성능
docker exec pokervod-db-ott psql -U pokervod -c "SELECT * FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 10;"
```

기준:
- [ ] CPU 사용률 < 70% (평상시)
- [ ] 메모리 사용률 < 80%
- [ ] Nginx 응답시간 < 100ms
- [ ] DB 쿼리 < 50ms (평균)

### 3. 캐시 효율성 확인

```bash
# Nginx 캐시 히트율
docker exec pokervod-nginx-ott tail -f /var/log/nginx/hls-access.log | grep "X-Cache-Status"

# Redis 캐시 통계
docker exec pokervod-redis-ott redis-cli INFO stats
```

목표:
- [ ] 캐시 히트율 > 80%
- [ ] Redis 메모리 사용 < 1GB

---

## Rollback Procedures

### 시나리오 1: 컨테이너 재시작 실패

```bash
# 이전 버전으로 롤백
cd D:\AI\claude01\qwen_hand_analysis
git log --oneline -n 5
git checkout <previous_commit_hash>

# 재배포
docker-compose -f docker-compose.ott.yml --env-file .env.ott down
docker-compose -f docker-compose.ott.yml --env-file .env.ott up -d
```

### 시나리오 2: 데이터베이스 마이그레이션 실패

```bash
# 백업에서 복원
docker exec pokervod-db-ott psql -U pokervod -d pokervod < /backups/postgres/backup-YYYYMMDD-HHMMSS.sql
```

### 시나리오 3: 전체 스택 다운

```bash
# 안전 모드로 재시작 (외부 접속 없이)
docker-compose -f docker-compose.ott.yml --env-file .env.ott down
docker-compose -f docker-compose.ott.yml --env-file .env.ott up -d db redis
sleep 10
docker-compose -f docker-compose.ott.yml --env-file .env.ott up -d backend
sleep 10
docker-compose -f docker-compose.ott.yml --env-file .env.ott up -d nginx frontend
```

---

## Maintenance Tasks

### 일일 점검
- [ ] 헬스체크 자동화
  ```bash
  # cron job 추가 (Windows Task Scheduler)
  curl -f http://localhost/health || echo "ALERT: Service Down" | mail -s "OTT Alert" admin@example.com
  ```
- [ ] 로그 확인 (에러/경고)
- [ ] 디스크 사용률 < 80%

### 주간 점검
- [ ] Docker 이미지 업데이트
  ```bash
  docker-compose -f docker-compose.ott.yml pull
  ```
- [ ] 로그 로테이션 (자동화 권장)
  ```bash
  # 7일 이상 된 로그 압축
  find logs/ -name "*.log" -mtime +7 -exec gzip {} \;
  ```
- [ ] 백업 확인 (PostgreSQL)
  ```bash
  docker exec pokervod-db-ott pg_dump -U pokervod pokervod | gzip > backups/postgres/backup-$(date +%Y%m%d).sql.gz
  ```

### 월간 점검
- [ ] 캐시 디렉터리 정리
  ```bash
  docker exec pokervod-nginx-ott find /var/cache/nginx/hls -type f -mtime +30 -delete
  ```
- [ ] 보안 패치 적용
  ```bash
  docker-compose -f docker-compose.ott.yml pull
  docker-compose -f docker-compose.ott.yml up -d
  ```
- [ ] SSL 인증서 갱신 (Let's Encrypt - Cloudflare Tunnel은 자동)

---

## Troubleshooting Guide

### 문제 1: 컨테이너가 시작되지 않음

#### 증상
```bash
docker ps  # 컨테이너가 목록에 없음
```

#### 진단
```bash
docker-compose -f docker-compose.ott.yml logs <service-name>
```

#### 해결
- **포트 충돌**: 다른 프로세스가 포트 사용 중
  ```powershell
  netstat -ano | findstr :80
  taskkill /PID <PID> /F
  ```
- **볼륨 마운트 실패**: NAS 연결 확인
  ```powershell
  net use \\GGPWSOP\docker\GGPNAs\ARCHIVE
  ```
- **환경변수 누락**: `.env.ott` 파일 확인

---

### 문제 2: HLS 스트리밍 404 에러

#### 증상
```bash
curl http://localhost/hls/sample.mp4/master.m3u8
# 404 Not Found
```

#### 진단
```bash
# Nginx 컨테이너 진입
docker exec -it pokervod-nginx-ott sh

# 파일 경로 확인
ls /media
ls /media/<video-path>
```

#### 해결
- **NAS 마운트 실패**
  ```bash
  # Docker Desktop 재시작
  # File Sharing 재설정
  ```
- **nginx-vod-module 설정 오류**
  ```bash
  # 로그 확인
  docker logs pokervod-nginx-ott | grep -i error
  ```

---

### 문제 3: Cloudflare Tunnel 연결 안 됨

#### 증상
```bash
docker logs pokervod-tunnel
# Error: failed to authenticate with Cloudflare
```

#### 진단
```bash
# 토큰 확인
echo $CLOUDFLARE_TUNNEL_TOKEN

# Cloudflare 대시보드 상태 확인
```

#### 해결
- **토큰 만료**: 새 토큰 생성
- **네트워크 차단**: 방화벽 확인
  ```powershell
  # Cloudflared 허용
  New-NetFirewallRule -DisplayName "Cloudflared" -Direction Outbound -Action Allow
  ```

---

### 문제 4: 높은 CPU/메모리 사용률

#### 증상
```bash
docker stats
# CPU > 90%, Memory > 90%
```

#### 진단
```bash
# 컨테이너별 리소스 확인
docker stats --no-stream

# Nginx 프로세스 확인
docker exec pokervod-nginx-ott top
```

#### 해결
- **Nginx 워커 조정**
  ```nginx
  # nginx.conf
  worker_processes auto;  # CPU 코어 수에 맞춤
  ```
- **Redis 메모리 정리**
  ```bash
  docker exec pokervod-redis-ott redis-cli MEMORY PURGE
  ```
- **캐시 크기 조정**
  ```bash
  # .env.ott
  VOD_CACHE_SIZE=30g  # 50g -> 30g로 축소
  ```

---

## Security Hardening

### 1. 방화벽 설정 (Windows Defender)

```powershell
# 내부 네트워크만 허용
New-NetFirewallRule -DisplayName "PokerVOD OTT" `
    -Direction Inbound `
    -LocalPort 80,443,7000,3000 `
    -Protocol TCP `
    -Action Allow `
    -Profile Private

# 외부 직접 접근 차단 (Cloudflare Tunnel만 사용)
New-NetFirewallRule -DisplayName "Block OTT External" `
    -Direction Inbound `
    -LocalPort 80,443 `
    -Protocol TCP `
    -Action Block `
    -Profile Public
```

### 2. Docker 보안 설정

```yaml
# docker-compose.ott.yml 추가
security_opt:
  - no-new-privileges:true
read_only: true
tmpfs:
  - /tmp
```

### 3. 환경변수 보안

```bash
# .env.ott 파일 권한 제한
icacls .env.ott /inheritance:r /grant:r "%USERNAME%:(R)"
```

### 4. HTTPS 강제 (Cloudflare)

Cloudflare Dashboard:
- **SSL/TLS** > **Overview** > **Full (strict)**
- **SSL/TLS** > **Edge Certificates** > **Always Use HTTPS** ON

---

## Performance Tuning

### 1. Nginx 최적화

```nginx
# deployment/nginx/nginx.conf
worker_processes auto;
worker_rlimit_nofile 65535;

events {
    worker_connections 4096;
    use epoll;
    multi_accept on;
}

http {
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    keepalive_requests 1000;
}
```

### 2. PostgreSQL 튜닝

```sql
-- docker exec -it pokervod-db-ott psql -U pokervod

ALTER SYSTEM SET shared_buffers = '2GB';
ALTER SYSTEM SET effective_cache_size = '6GB';
ALTER SYSTEM SET maintenance_work_mem = '512MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;
ALTER SYSTEM SET random_page_cost = 1.1;
ALTER SYSTEM SET effective_io_concurrency = 200;
ALTER SYSTEM SET work_mem = '10MB';
ALTER SYSTEM SET min_wal_size = '1GB';
ALTER SYSTEM SET max_wal_size = '4GB';

-- 재시작 필요
```

### 3. Redis 최적화

```bash
# deployment/redis/redis.conf
maxmemory-policy allkeys-lru
maxmemory-samples 10
lazyfree-lazy-eviction yes
io-threads 4
```

---

## Contact & Support

### 문제 보고
- GitHub Issues: https://github.com/your-repo/issues
- Email: support@your-domain.com

### 긴급 연락처
- DevOps: +82-10-XXXX-XXXX
- Slack: #pokervod-alerts

### 참고 자료
- [Docker Documentation](https://docs.docker.com/)
- [nginx-vod-module GitHub](https://github.com/kaltura/nginx-vod-module)
- [Cloudflare Tunnel Guide](https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/)
