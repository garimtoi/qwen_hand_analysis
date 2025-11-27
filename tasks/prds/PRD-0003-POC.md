# POC-0003: PokerVOD 개념 증명

## 1. 개요

### 1.1 목적
NAS 기반 사내 비디오 스트리밍의 **기술적 실현 가능성**을 검증합니다.

### 1.2 기간
**1주일** (5 영업일)

### 1.3 성공 기준

| 항목 | 기준 | 측정 방법 |
|------|------|----------|
| NAS 스트리밍 | 1080p 영상 버퍼링 없이 재생 | 수동 테스트 |
| HLS 변환 | MP4 → HLS 실시간 변환 | nginx-vod-module 로그 |
| 동시 접속 | 3명 이상 동시 재생 | 3개 브라우저 테스트 |
| Seek 성능 | 5초 이내 점프 | 수동 타이머 |
| **외부 접속** | NAS 미연결 장비에서 재생 | 외부 네트워크 테스트 |

---

## 2. POC 범위

### 2.1 In Scope (검증 대상)

- [x] NAS → Docker 마운트 (SMB)
- [x] Jellyfin Docker 설치 및 NAS 라이브러리 연동
- [x] 1080p MP4 HLS 스트리밍 재생
- [x] 3명 동시 접속 테스트
- [x] Seek (탐색) 성능 측정
- [x] **외부 접속 솔루션 검증** (NAS 미연결 환경)

### 2.2 Out of Scope (POC 제외)

- 커스텀 UI 개발
- 핸드 분석 기능
- PostgreSQL 연동
- P2P 스트리밍

---

## 2.3 핵심 요구사항: 외부 접속 지원

### 문제 정의
```
현재 상황:
- NAS (GGPWSOP)는 사내 네트워크에만 연결
- NAS 접속에는 별도 ID/PW 필요
- 외부 네트워크 또는 NAS 접근 권한 없는 장비에서도 시청 필요
```

### 솔루션 옵션

#### Option A: App Server를 Gateway로 활용 (권장)

```
┌─────────────────────────────────────────────────────────────────┐
│                    외부 접속 아키텍처                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  [외부 장비]          [App Server]              [NAS]           │
│  (NAS 미연결)         (Gateway)                 (SMB 인증)      │
│       │                    │                        │           │
│       │  HTTP/HTTPS        │   SMB (인증됨)         │           │
│       │ ──────────────────▶│ ──────────────────────▶│           │
│       │                    │                        │           │
│       │◀─── HLS Stream ────│◀─── Video Data ────────│           │
│                                                                 │
│  ✓ 외부 장비는 NAS ID/PW 불필요                                 │
│  ✓ App Server만 NAS 인증 보유                                   │
│  ✓ Jellyfin 자체 사용자 인증으로 접근 제어                      │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**장점:**
- NAS 자격증명이 App Server에만 저장됨
- 외부 장비는 Jellyfin 계정만 있으면 접속 가능
- 네트워크 레벨에서 NAS 직접 접근 차단 가능

**구현:**
```yaml
# docker-compose.poc.yml
services:
  jellyfin:
    volumes:
      # App Server가 NAS 인증 처리
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/media:ro
    environment:
      # NAS 자격증명 (App Server 전용)
      - NAS_USER=${NAS_USER}
      - NAS_PASS=${NAS_PASS}
```

#### Option B: Tailscale/ZeroTier (VPN Mesh)

```
┌─────────────────────────────────────────────────────────────────┐
│                    VPN Mesh 네트워크                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  [외부 장비] ──── Tailscale ──── [App Server] ──── [NAS]        │
│      │               │                │                         │
│      └───────────────┴────────────────┘                         │
│              가상 사설 네트워크 (100.x.x.x)                      │
│                                                                 │
│  ✓ 외부에서도 사내 네트워크처럼 접속                            │
│  ✓ End-to-End 암호화                                            │
│  ✓ 무료 (개인/소규모 팀)                                        │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### Option C: Cloudflare Tunnel (Zero Trust)

```
┌─────────────────────────────────────────────────────────────────┐
│                    Cloudflare Tunnel                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  [외부 장비] ─── HTTPS ─── [Cloudflare] ─── Tunnel ─── [App]    │
│                                                                 │
│  ✓ 포트 포워딩 불필요                                           │
│  ✓ DDoS 보호 포함                                               │
│  ✓ 도메인 필요 (pokervod.example.com)                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### POC 검증 항목

| 항목 | Option A | Option B | Option C |
|------|----------|----------|----------|
| 설정 난이도 | 쉬움 | 보통 | 보통 |
| 보안 수준 | 중 | 높음 | 높음 |
| 외부 접속 | △ (포트 필요) | ✓ | ✓ |
| 추가 비용 | 없음 | 무료 | 무료 |
| **POC 우선순위** | **1순위** | 2순위 | 3순위 |

---

## 3. 환경 구성

### 3.1 인프라 요구사항

```
┌─────────────────────────────────────────────────────────────┐
│                     POC 환경                                 │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  NAS Server                    App Server (POC)             │
│  ───────────                   ─────────────────            │
│  Host: GGPWSOP                 OS: Windows/Linux            │
│  Share: \\GGPWSOP\ARCHIVE      Docker: 필수                 │
│  Protocol: SMB3                RAM: 8GB+                    │
│  Test Videos: 3~5개            SSD: 50GB+ (캐시용)          │
│                                                             │
│               사내 네트워크 (1Gbps+)                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 테스트 영상

| 파일명 | 크기 | 해상도 | 용도 |
|--------|------|--------|------|
| test_1080p_short.mp4 | ~500MB | 1080p | 기본 재생 |
| test_1080p_long.mp4 | ~5GB | 1080p | Seek 테스트 |
| test_4k_sample.mp4 | ~2GB | 4K | 고해상도 테스트 |

---

## 4. 설치 가이드

### 4.1 Docker Compose 설정

```yaml
# docker-compose.poc.yml
version: '3.8'

services:
  jellyfin:
    image: jellyfin/jellyfin:latest
    container_name: pokervod-poc
    ports:
      - "8096:8096"
    volumes:
      # NAS 마운트 (Windows)
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/media:ro
      # 로컬 설정
      - ./jellyfin/config:/config
      - ./jellyfin/cache:/cache
    environment:
      - TZ=Asia/Seoul
    restart: unless-stopped

  # 옵션: nginx-vod-module 테스트
  nginx-vod:
    image: kaltura/nginx-vod-module
    container_name: pokervod-nginx
    ports:
      - "8080:80"
    volumes:
      - //GGPWSOP/docker/GGPNAs/ARCHIVE:/mnt/archive:ro
      - ./nginx/cache:/var/cache/nginx
    profiles:
      - nginx  # docker-compose --profile nginx up
```

### 4.2 실행 명령

```bash
# 1. 디렉토리 생성
mkdir -p jellyfin/{config,cache} nginx/cache

# 2. Jellyfin 시작
docker-compose -f docker-compose.poc.yml up -d

# 3. 접속 확인
# http://localhost:8096

# 4. (선택) nginx-vod-module 테스트
docker-compose -f docker-compose.poc.yml --profile nginx up -d
```

### 4.3 Jellyfin 초기 설정

1. `http://localhost:8096` 접속
2. 언어 선택: 한국어
3. 사용자 생성 (admin / password)
4. 라이브러리 추가:
   - 유형: 영화 또는 홈 비디오
   - 폴더: `/media` (NAS 마운트 경로)
5. 메타데이터 스캔 시작

---

## 5. 테스트 시나리오

### 5.1 기본 재생 테스트

```
테스트 ID: POC-T01
목적: NAS 영상 기본 스트리밍 확인

단계:
1. Jellyfin 웹 UI 접속
2. 라이브러리에서 테스트 영상 선택
3. 재생 버튼 클릭
4. 영상 품질 확인 (1080p)

예상 결과:
- 3초 이내 재생 시작
- 버퍼링 없이 지속 재생
- 영상/오디오 동기화 정상
```

### 5.2 Seek 테스트

```
테스트 ID: POC-T02
목적: 영상 탐색 성능 확인

단계:
1. 1시간 이상 영상 재생
2. 진행바에서 30분 지점 클릭
3. 응답 시간 측정

예상 결과:
- 5초 이내 해당 지점 재생 시작
- 버퍼링 최소화
```

### 5.3 동시 접속 테스트

```
테스트 ID: POC-T03
목적: 다중 사용자 동시 재생 확인

단계:
1. 3개의 다른 브라우저/기기에서 Jellyfin 접속
2. 동시에 같은 영상 재생
3. 각 기기에서 재생 품질 확인

예상 결과:
- 3명 모두 1080p 재생 가능
- 심각한 버퍼링 없음
```

### 5.4 네트워크 부하 측정

```
테스트 ID: POC-T04
목적: NAS/네트워크 부하 측정

도구: Windows Task Manager, iftop

측정 항목:
- NAS → App Server 네트워크 트래픽 (Mbps)
- App Server CPU 사용률
- 메모리 사용량

기대치:
- 1080p: ~8-10 Mbps per stream
- 3 streams: ~30 Mbps total
```

### 5.5 외부 접속 테스트 (핵심)

```
테스트 ID: POC-T05
목적: NAS 미연결 환경에서 스트리밍 확인

전제 조건:
- 테스트 장비는 NAS(GGPWSOP)에 직접 접근 불가
- NAS ID/PW 없는 상태

단계:
1. App Server에서 Jellyfin 실행 (NAS 마운트 완료)
2. 외부 장비에서 App Server IP로 접속 (http://<AppServer>:8096)
3. Jellyfin 계정으로 로그인 (NAS 계정 아님)
4. 영상 재생 시도

예상 결과:
- 외부 장비에서 영상 정상 재생
- NAS 자격증명 입력 요구 없음
- Jellyfin 계정만으로 접근 제어 가능
```

### 5.6 Tailscale 외부 접속 테스트 (선택)

```
테스트 ID: POC-T06
목적: VPN Mesh를 통한 외부 접속 확인

단계:
1. App Server에 Tailscale 설치 및 로그인
2. 외부 장비(모바일 등)에도 Tailscale 설치
3. Tailscale IP (100.x.x.x)로 Jellyfin 접속
4. 외부 네트워크(LTE/다른 WiFi)에서 테스트

예상 결과:
- 외부 네트워크에서도 사내처럼 접속
- End-to-End 암호화 적용
- 추가 포트 포워딩 불필요
```

---

## 6. 예상 이슈 및 해결책

### 6.1 NAS 마운트 실패

```
문제: Docker에서 SMB 마운트 인식 안됨

해결:
# Windows: Docker Desktop > Settings > Resources > File Sharing
# 네트워크 드라이브 추가

# Linux: /etc/fstab 설정
//GGPWSOP/ARCHIVE /mnt/archive cifs username=GGP,password=xxx,ro 0 0
```

### 6.2 재생 시 버퍼링

```
문제: 영상 재생 중 잦은 버퍼링

원인: 네트워크 대역폭 부족 또는 SMB 오버헤드

해결:
1. NFS로 프로토콜 변경 (Linux)
2. Jellyfin 트랜스코딩 품질 낮추기
3. SSD 캐시 활성화
```

### 6.3 높은 CPU 사용률

```
문제: 실시간 트랜스코딩으로 CPU 100%

원인: 하드웨어 가속 미설정

해결:
# Jellyfin > 설정 > 재생 > 트랜스코딩
# 하드웨어 가속: Intel QuickSync (QSV) 또는 NVIDIA NVENC
```

---

## 7. 결과 기록 템플릿

### 7.1 테스트 결과

| 테스트 ID | 결과 | 비고 |
|-----------|------|------|
| POC-T01 | PASS/FAIL | |
| POC-T02 | PASS/FAIL | Seek 시간: ___초 |
| POC-T03 | PASS/FAIL | 동시 접속: ___명 |
| POC-T04 | PASS/FAIL | 트래픽: ___Mbps |
| **POC-T05** | PASS/FAIL | 외부 접속 (NAS 미연결) |
| POC-T06 | PASS/FAIL | Tailscale 외부 접속 (선택) |

### 7.2 성능 측정

| 항목 | 측정값 | 목표 | 상태 |
|------|--------|------|------|
| 재생 시작 시간 | ___초 | <3초 | |
| Seek 응답 시간 | ___초 | <5초 | |
| 1080p 스트림 대역폭 | ___Mbps | ~10Mbps | |
| 동시 접속 가능 수 | ___명 | ≥3명 | |

### 7.3 결론 및 권고사항

```
[ ] POC 성공 - MVP 진행 권고
[ ] POC 실패 - 추가 조사 필요
[ ] POC 부분 성공 - 조건부 진행

주요 발견사항:
1.
2.
3.

MVP 진행 시 고려사항:
1.
2.
3.
```

---

## 8. 진행 상황

### Issue 생성 완료 (2024-11-27)

- [x] Issue #14: [POC-1] Jellyfin Docker 설치 및 NAS 마운트
- [x] Issue #15: [POC-2] HLS 스트리밍 재생 테스트
- [x] Issue #16: [POC-3] 동시 접속 테스트
- [x] Issue #17: [POC-4] 외부 접속 솔루션 검증 (NAS 미연결 환경)

### 구성 완료
- [x] `pokervod-poc/` 디렉토리 구조 생성
- [x] `docker-compose.poc.yml` 작성
- [x] `README.md` 작성 (빠른 시작 가이드)
- [x] NAS 최적화 가이드 작성 (`issue_13_nas_optimization.md`)

### 다음 단계

POC 테스트 진행:
1. Jellyfin 컨테이너 실행 및 NAS 마운트 테스트 (Issue #14)
2. HLS 스트리밍 재생 검증 (Issue #15)
3. 동시 접속자 테스트 (Issue #16)
4. 외부 접속 솔루션 검증 (Issue #17)

POC 성공 시:
1. MVP 개발 착수 (PRD-0003-MVP.md → Issue #18-25)
2. PostgreSQL 스키마 설계
3. 커스텀 UI 와이어프레임 작성

POC 실패 시:
1. 병목 구간 상세 분석
2. 대안 기술 검토 (예: Plex, Emby)
3. 하드웨어 업그레이드 검토
