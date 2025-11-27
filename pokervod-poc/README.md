# PokerVOD POC

POC-0003: NAS 기반 사내 비디오 스트리밍 검증

## 빠른 시작

```bash
# 1. 디렉토리 이동
cd pokervod-poc

# 2. Jellyfin 시작
docker-compose -f docker-compose.poc.yml up -d

# 3. 웹 UI 접속
# http://localhost:8096
```

## 초기 설정

1. `http://localhost:8096` 접속
2. 언어 선택: **한국어**
3. 사용자 생성: `admin` / `password` (원하는 비밀번호)
4. 라이브러리 추가:
   - 유형: **영화** 또는 **홈 비디오**
   - 폴더: `/media` (NAS 마운트 경로)
5. 메타데이터 스캔 완료 대기

## NAS 연결 (실제 환경)

### Windows에서 Docker Desktop 설정

1. Docker Desktop > Settings > Resources > **File Sharing**
2. 네트워크 경로 추가: `\\GGPWSOP\docker\GGPNAs\ARCHIVE`

### docker-compose.yml 수정

```yaml
volumes:
  # 로컬 테스트 (주석 처리)
  # - ./test-media:/media:ro

  # NAS 마운트 (활성화)
  - //GGPWSOP/docker/GGPNAs/ARCHIVE:/media:ro
```

## 디렉토리 구조

```
pokervod-poc/
├── docker-compose.poc.yml
├── README.md
├── jellyfin/
│   ├── config/     # Jellyfin 설정
│   └── cache/      # 트랜스코딩 캐시
├── nginx/
│   └── cache/      # HLS 캐시 (옵션)
└── test-media/     # 로컬 테스트 영상
```

## 테스트 시나리오

### POC-T01: 기본 재생 테스트
- [ ] 영상 선택 후 3초 이내 재생 시작
- [ ] 버퍼링 없이 지속 재생
- [ ] 영상/오디오 동기화 정상

### POC-T02: Seek 테스트
- [ ] 1시간+ 영상에서 30분 지점 클릭
- [ ] 5초 이내 해당 지점 재생

### POC-T03: 동시 접속 테스트
- [ ] 3개 브라우저에서 동시 재생
- [ ] 모두 1080p 품질 유지

### POC-T04: 네트워크 부하 측정
- [ ] 1080p: ~8-10 Mbps per stream
- [ ] 3 streams: ~30 Mbps total

## 문제 해결

### NAS 마운트 실패
```bash
# Windows에서 네트워크 드라이브 확인
net use

# Docker Desktop에서 File Sharing 설정 확인
```

### 버퍼링 발생
1. Jellyfin > 설정 > 재생 > 트랜스코딩 품질 낮추기
2. 하드웨어 가속 활성화 (Intel QSV / NVIDIA)

### 높은 CPU 사용률
```
Jellyfin > 설정 > 재생 > 트랜스코딩
하드웨어 가속: Intel QuickSync (QSV) 또는 NVIDIA NVENC
```

## 현재 상태

### 프로젝트 상태 (2025-11-27)

```
POC Phase (완료)
├─ [완료] Issue #14: Jellyfin Docker 설치 및 NAS 마운트
│   └─ 컨테이너 실행 중 (pokervod-poc), 헬스체크 통과
├─ [테스트 필요] Issue #15: HLS 스트리밍 재생 테스트
├─ [테스트 필요] Issue #16: 동시 접속 테스트
└─ [테스트 필요] Issue #17: 외부 접속 솔루션 검증

구성 완료
├─ docker-compose.poc.yml (Jellyfin + nginx-vod-module)
├─ README.md (이 파일)
├─ 디렉토리 구조 (jellyfin/, nginx/)
└─ MVP 인프라 구축 완료 (pokervod-mvp/)

다음 단계
├─ POC 테스트 시나리오 실행 (Issue #15-17)
└─ MVP 개발 착수 (Backend API + Frontend)
```

### 테스트 시나리오 진행 상황

| 테스트 ID | 테스트 내용 | 상태 | 비고 |
|-----------|-------------|------|------|
| POC-T01 | 기본 재생 테스트 | 대기 | Issue #15 |
| POC-T02 | Seek 테스트 | 대기 | Issue #15 |
| POC-T03 | 동시 접속 테스트 | 대기 | Issue #16 |
| POC-T04 | 네트워크 부하 측정 | 대기 | Issue #16 |
| POC-T05 | 외부 접속 테스트 | 대기 | Issue #17 |
| POC-T06 | Tailscale 외부 접속 (선택) | 대기 | Issue #17 |

---

## 트러블슈팅 추가

### 포트 충돌

**문제**: `Bind for 0.0.0.0:8096 failed: port is already allocated`

**해결**:
```bash
# 1. 실행 중인 컨테이너 확인
docker ps

# 2. 기존 Jellyfin 컨테이너 중지
docker stop pokervod-poc

# 3. 또는 포트 변경
# docker-compose.poc.yml에서 "8097:8096"으로 변경
```

### 볼륨 마운트 권한 오류

**문제**: `Permission denied` 또는 볼륨 접근 불가

**해결**:
```yaml
# docker-compose.poc.yml에서 user 설정 추가
services:
  jellyfin:
    user: "${UID}:${GID}"
    # 또는 Windows에서는 제거
```

### 메타데이터 스캔 실패

**문제**: Jellyfin이 NAS 영상을 인식하지 못함

**해결**:
1. Jellyfin > 대시보드 > 라이브러리 > 스캔
2. 로그 확인: `docker logs pokervod-poc`
3. 볼륨 마운트 확인: `docker exec pokervod-poc ls /media`

### 트랜스코딩 성능 저하

**문제**: 영상 재생 시 버퍼링 또는 높은 CPU 사용률

**해결**:
```yaml
# docker-compose.poc.yml에 하드웨어 가속 추가 (Intel QSV)
services:
  jellyfin:
    devices:
      - /dev/dri:/dev/dri
    environment:
      - JELLYFIN_EnableHardwareEncoding=true
```

**참고**: Windows에서는 GPU 가속 설정이 다를 수 있음. [Jellyfin 문서](https://jellyfin.org/docs/general/administration/hardware-acceleration/) 참조.

### NAS 연결 끊김

**문제**: 재생 중 "Unable to find the file" 오류

**해결**:
```bash
# 1. NAS 연결 상태 확인
ping GGPWSOP

# 2. Docker 볼륨 재마운트
docker-compose -f docker-compose.poc.yml down
docker-compose -f docker-compose.poc.yml up -d

# 3. Windows 네트워크 드라이브 재연결
net use \\GGPWSOP\docker\GGPNAs\ARCHIVE /user:USERNAME PASSWORD
```

---

## 참조

- PRD: `tasks/prds/PRD-0003-POC.md`
- Issues: #14 (설치), #15 (재생), #16 (동시접속), #17 (외부접속)
- NAS 최적화 가이드: `issue_13_nas_optimization.md`
- Jellyfin 공식 문서: https://jellyfin.org/docs/
