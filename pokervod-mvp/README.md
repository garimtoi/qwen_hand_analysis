# PokerVOD MVP - Docker Compose 인프라

## 개요

NAS 기반 포커 영상 스트리밍 플랫폼의 최소 기능 제품(MVP) Docker Compose 설정입니다.

### 주요 기능

- **HLS 스트리밍**: nginx-vod-module 기반 실시간 MP4 → HLS 변환
- **SSD 캐시**: 50GB 캐시로 반복 재생 최적화
- **핸드 타임라인**: 영상 내 핸드 위치 마커 및 점프 기능
- **고급 검색**: 플레이어명, 핸드 타입, 팟 크기 필터링
- **실시간 진행률**: WebSocket 기반 분석 진행률 표시

### 관련 이슈

- Issue #14: Jellyfin Docker 설치 및 NAS 마운트 (POC 완료)
- Issue #15: HLS 스트리밍 재생 테스트
- Issue #18: MVP Docker Compose 인프라 구축
- Issue #24: nginx-vod-module HLS 스트리밍 설정

---

## 아키텍처

```
┌─────────────────────────────────────────────────────────────────┐
│                       MVP Architecture                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  [NAS: GGPWSOP]                                                 │
│       │ SMB                                                     │
│       ▼                                                         │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ Docker Compose Stack                                      │  │
│  │                                                            │  │
│  │  Nginx (Port 80)                                          │  │
│  │    ├─ HLS Streaming (nginx-vod-module)                    │  │
│  │    ├─ SSD Cache (50GB)                                    │  │
│  │    ├─ Reverse Proxy                                       │  │
│  │    └─ WebSocket Proxy                                     │  │
│  │                                                            │  │
│  │  Backend (Port 7000)                                      │  │
│  │    ├─ FastAPI REST API                                    │  │
│  │    ├─ NAS 스캔 & 분석                                     │  │
│  │    └─ WebSocket 진행률                                    │  │
│  │                                                            │  │
│  │  Frontend (Port 3000)                                     │  │
│  │    ├─ Next.js (Netflix 스타일)                            │  │
│  │    ├─ Video.js Player                                     │  │
│  │    └─ 핸드 타임라인                                       │  │
│  │                                                            │  │
│  │  PostgreSQL (Port 5432)                                   │  │
│  │    ├─ 영상 메타데이터                                     │  │
│  │    └─ 핸드 데이터 (PHH)                                   │  │
│  │                                                            │  │
│  │  Redis (Port 6379)                                        │  │
│  │    ├─ 캐싱                                                │  │
│  │    └─ 작업 큐                                             │  │
│  │                                                            │  │
│  │  Jellyfin (Port 8096) [선택]                              │  │
│  │    └─ 대체 미디어 서버                                    │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 빠른 시작

### 1. 사전 요구사항

#### 필수
- Docker Desktop (Windows) 또는 Docker Engine (Linux)
- Docker Compose v3.8+
- 8GB+ RAM
- 50GB+ SSD 여유 공간
- NAS 접근 권한 (GGPWSOP)

#### 선택
- Gemini API Key (핸드 분석용)
- GCP Service Account (Firestore 연동용)

### 2. NAS 마운트 설정 (Windows)

#### 방법 1: Docker Desktop 파일 공유 (권장)

1. Docker Desktop 실행
2. **Settings** > **Resources** > **File Sharing**
3. **네트워크 드라이브 추가**:
   ```
   UNC Path: \\GGPWSOP\docker\GGPNAs\ARCHIVE
   Username: [NAS 사용자명]
   Password: [NAS 비밀번호]
   ```
4. **Apply & Restart**

#### 방법 2: 윈도우 네트워크 드라이브 매핑

```cmd
# 관리자 권한 명령 프롬프트
net use Z: \\GGPWSOP\docker\GGPNAs\ARCHIVE /user:[USERNAME] [PASSWORD] /persistent:yes
```

그 후 `docker-compose.yml`에서 수정:
```yaml
volumes:
  - Z:/:/media:ro  # UNC 경로 대신 드라이브 문자 사용
```

#### 방법 3: Linux NFS 마운트

```bash
# /etc/fstab
GGPWSOP:/docker/GGPNAs/ARCHIVE /mnt/nas nfs defaults,ro 0 0

# 마운트
sudo mount -a
```

`docker-compose.yml` 수정:
```yaml
volumes:
  - /mnt/nas:/media:ro
```

### 3. 환경 변수 설정

```bash
# .env.example을 .env로 복사
cp .env.example .env

# .env 파일 편집
notepad .env
```

**필수 항목**:
```env
DB_PASSWORD=your_secure_password_here
GEMINI_API_KEY=your_gemini_api_key_here  # 핸드 분석 필요시
```

### 4. 서비스 시작

```bash
# 전체 서비스 시작
docker-compose up -d

# 로그 확인
docker-compose logs -f

# 특정 서비스만 시작 (Jellyfin 제외)
docker-compose up -d nginx backend frontend db redis
```

### 5. 서비스 접속

| 서비스 | URL | 용도 |
|--------|-----|------|
| **Frontend** | http://localhost:3000 | 메인 웹 UI |
| **Backend API** | http://localhost:7000/docs | API 문서 (Swagger) |
| **HLS 스트리밍** | http://localhost/hls/[파일경로]/master.m3u8 | HLS 스트림 |
| **Jellyfin** | http://localhost:8096 | 대체 미디어 서버 (선택) |
| **PostgreSQL** | localhost:5432 | DB (pokervod/[password]) |

### 6. 헬스체크

```bash
# 모든 컨테이너 상태 확인
docker-compose ps

# Nginx 헬스체크
curl http://localhost/health

# Backend 헬스체크
curl http://localhost:7000/health

# PostgreSQL 연결 테스트
docker exec -it pokervod-db psql -U pokervod -c "\dt"
```

---

## 디렉토리 구조

```
pokervod-mvp/
├── docker-compose.yml          # 메인 설정
├── .env.example                # 환경 변수 템플릿
├── .env                        # 실제 환경 변수 (Git 제외)
├── README.md                   # 이 문서
│
├── nginx/
│   ├── nginx.conf              # Nginx 메인 설정
│   ├── vod.conf                # HLS VOD 설정
│   └── cache/                  # SSD 캐시 디렉토리 (50GB)
│
├── db/
│   └── init.sql                # PostgreSQL 초기화 스크립트
│
├── jellyfin/                   # Jellyfin 설정 (선택)
│   ├── config/
│   └── cache/
│
└── docs/
    ├── NAS_MOUNT_GUIDE.md      # NAS 마운트 상세 가이드
    └── DEPLOYMENT.md           # 배포 가이드
```

---

## HLS 스트리밍 사용법

### 기본 스트리밍

```bash
# NAS 파일 경로: //GGPWSOP/docker/GGPNAs/ARCHIVE/WSOP2024/Day1/table1.mp4
# HLS URL:
http://localhost/hls/WSOP2024/Day1/table1.mp4/master.m3u8
```

### 캐싱된 스트리밍 (권장)

```bash
# 첫 재생 시 SSD에 캐싱, 이후 빠른 응답
http://localhost/cached/WSOP2024/Day1/table1.mp4/master.m3u8
```

### 썸네일 생성

```bash
# 특정 시간(초)의 썸네일 생성
http://localhost/thumb/WSOP2024/Day1/table1.mp4/thumb-3600.jpg
```

### Video.js 예제

```html
<video id="my-player" class="video-js" controls preload="auto">
  <source src="http://localhost/hls/WSOP2024/Day1/table1.mp4/master.m3u8" type="application/x-mpegURL">
</video>

<script>
  const player = videojs('my-player');
  player.play();
</script>
```

---

## 데이터베이스 스키마

### 주요 테이블

#### 1. `files` - 영상 파일 메타데이터

```sql
id              VARCHAR(200) PRIMARY KEY
nas_path        TEXT UNIQUE          -- NAS 파일 경로
filename        VARCHAR(500)
folder_path     TEXT
duration_sec    FLOAT
resolution      VARCHAR(20)          -- 1920x1080
analysis_status VARCHAR(20)          -- pending, analyzing, completed, failed
hands_count     INT
```

#### 2. `hands` - 핸드 데이터

```sql
id              VARCHAR(200) PRIMARY KEY
file_id         VARCHAR(200) REFERENCES files(id)
hand_number     INT
start_sec       FLOAT                -- 핸드 시작 시간
end_sec         FLOAT                -- 핸드 종료 시간
winner          VARCHAR(100)
pot_size_bb     FLOAT
is_highlight    BOOLEAN
phh_data        JSONB                -- PHH 전체 데이터
players         TEXT[]               -- 플레이어 목록 (검색용)
```

#### 3. `players` - 플레이어 통계

```sql
name            VARCHAR(100) UNIQUE
total_hands     INT
total_won       INT
avg_pot_bb      FLOAT
biggest_pot_bb  FLOAT
```

### 자동 트리거

- **파일 통계 자동 갱신**: 핸드 추가/삭제 시 `files.hands_count` 자동 업데이트
- **플레이어 통계 갱신**: 핸드 추가 시 `players` 통계 자동 계산
- **`updated_at` 자동 갱신**: 레코드 수정 시 타임스탬프 자동 업데이트

---

## 성능 최적화

### Nginx 캐싱

```nginx
# SSD 캐시 설정 (nginx/nginx.conf)
proxy_cache_path /var/cache/nginx/hls
    max_size=50g          # 최대 50GB
    inactive=7d           # 7일간 미사용 시 삭제
    use_temp_path=off;    # 직접 쓰기 (빠름)
```

### HLS 세그먼트 설정

```nginx
# nginx/vod.conf
vod_segment_duration 6000;           # 6초 세그먼트
vod_align_segments_to_key_frames on; # 키프레임 정렬 (Seek 성능)
```

### PostgreSQL 인덱스

```sql
-- 전문 검색 (플레이어명, 파일명)
CREATE INDEX idx_players_name ON players USING gin (name gin_trgm_ops);

-- JSONB 검색 (PHH 데이터)
CREATE INDEX idx_hands_phh ON hands USING gin (phh_data);

-- 배열 검색 (플레이어 목록)
CREATE INDEX idx_hands_players ON hands USING gin (players);
```

### Rate Limiting

```nginx
# API: 10 req/sec
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;

# HLS: 50 req/sec
limit_req_zone $binary_remote_addr zone=hls_limit:10m rate=50r/s;
```

---

## 트러블슈팅

### 1. NAS 마운트 실패

#### 증상
```
Error response from daemon: invalid mount config for type "bind": bind source path does not exist: //GGPWSOP/...
```

#### 해결
```bash
# Docker Desktop > Settings > Resources > File Sharing 확인
# 네트워크 드라이브 추가 또는 윈도우 net use 명령 사용

# 테스트: 컨테이너 내부에서 확인
docker exec -it pokervod-nginx ls /media
```

### 2. HLS 재생 안됨

#### 증상
```
Failed to load resource: the server responded with a status of 404 (Not Found)
```

#### 해결
```bash
# Nginx 로그 확인
docker logs pokervod-nginx

# 파일 경로 확인 (컨테이너 내부)
docker exec -it pokervod-nginx ls -lh /media/WSOP2024/Day1/

# 파일 권한 확인 (읽기 권한 필요)
docker exec -it pokervod-nginx cat /media/WSOP2024/Day1/table1.mp4 | head -c 100
```

### 3. PostgreSQL 연결 실패

#### 증상
```
could not connect to server: Connection refused
```

#### 해결
```bash
# 컨테이너 상태 확인
docker-compose ps db

# 헬스체크 확인
docker inspect pokervod-db | grep Health -A 10

# 로그 확인
docker logs pokervod-db

# 수동 연결 테스트
docker exec -it pokervod-db psql -U pokervod -d pokervod -c "SELECT version();"
```

### 4. 높은 CPU 사용률

#### 원인
실시간 트랜스코딩 (nginx-vod-module)

#### 해결
```yaml
# docker-compose.yml - 하드웨어 가속 활성화 (Intel QSV)
nginx:
  devices:
    - /dev/dri:/dev/dri  # Linux
  environment:
    - LIBVA_DRIVER_NAME=i965  # Intel GPU
```

---

## 보안

### 1. NAS 자격증명 보호

```yaml
# docker-compose.yml
# NAS 인증은 App Server에만 저장
environment:
  - NAS_USER=${NAS_USER}  # .env에서 로드
  - NAS_PASS=${NAS_PASS}  # Git에 커밋 금지
```

### 2. PostgreSQL 비밀번호

```bash
# .env
DB_PASSWORD=$(openssl rand -base64 32)  # 강력한 비밀번호 생성
```

### 3. CORS 설정

```nginx
# nginx/vod.conf
# localhost만 허용
map $http_origin $cors_origin {
    default "";
    "~^https?://localhost(:[0-9]+)?$" $http_origin;
}
```

### 4. Rate Limiting

```nginx
# DDoS 방지
limit_req zone=api_limit burst=20 nodelay;
limit_req zone=hls_limit burst=100 nodelay;
```

---

## 모니터링

### 로그 확인

```bash
# 모든 서비스 로그
docker-compose logs -f

# 특정 서비스 로그
docker-compose logs -f nginx
docker-compose logs -f backend

# 에러 로그만
docker-compose logs | grep ERROR
```

### 캐시 사용량 확인

```bash
# SSD 캐시 크기
du -sh nginx/cache/

# 상위 10개 캐시 파일
find nginx/cache/ -type f -exec du -h {} + | sort -rh | head -10
```

### 데이터베이스 통계

```sql
-- 총 파일 수
SELECT COUNT(*) FROM files;

-- 분석 완료율
SELECT
    analysis_status,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM files), 2) as percent
FROM files
GROUP BY analysis_status;

-- 상위 10개 대형 팟
SELECT
    f.filename,
    h.hand_number,
    h.pot_size_bb,
    h.winner
FROM hands h
JOIN files f ON h.file_id = f.id
ORDER BY h.pot_size_bb DESC
LIMIT 10;
```

---

## 다음 단계

MVP 완료 후 추가 기능:

1. **P2P 스트리밍** (Peer5 또는 Streamroot)
   - 서버 부하 90% 감소
   - 동시 접속자 확장성 향상

2. **하이라이트 자동 추출**
   - AI 기반 팟 크기, 액션 분석
   - 자동 하이라이트 릴 생성

3. **사용자 인증**
   - LDAP/AD 연동
   - 역할 기반 접근 제어

4. **클립 생성**
   - 핸드 단위 클립 다운로드
   - SNS 공유 기능

5. **모바일 최적화**
   - React Native 앱
   - Adaptive Bitrate Streaming

---

## 참고 자료

- [nginx-vod-module 문서](https://github.com/kaltura/nginx-vod-module)
- [Video.js 가이드](https://videojs.com/guides/)
- [PostgreSQL 전문 검색](https://www.postgresql.org/docs/current/textsearch.html)
- [Docker Compose 네트워킹](https://docs.docker.com/compose/networking/)

---

## 라이선스

MIT License

---

## 문의

- 이슈: [GitHub Issues](https://github.com/your-repo/issues)
- PRD: `tasks/prds/PRD-0003-MVP.md`
- 관련 문서: `docs/DOCS.md`
