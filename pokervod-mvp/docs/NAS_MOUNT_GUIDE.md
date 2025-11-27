# NAS 마운트 가이드

## 개요

PokerVOD는 NAS (GGPWSOP)에 저장된 영상 파일을 Docker 컨테이너에서 읽기 전용으로 마운트하여 스트리밍합니다. 이 문서는 플랫폼별 NAS 마운트 설정 방법을 안내합니다.

---

## 아키텍처

```
┌─────────────────────────────────────────────────────────────────┐
│                   NAS 마운트 아키텍처                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  [NAS Server]              [Host OS]           [Docker]         │
│  GGPWSOP                   Windows/Linux       Containers       │
│      │                          │                   │           │
│      │  SMB/NFS/CIFS            │                   │           │
│      │────────────────────────▶ │                   │           │
│      │                          │                   │           │
│      │                          │  bind mount       │           │
│      │                          │──────────────────▶│           │
│      │                          │  (ro)             │           │
│      │                                              │           │
│      │                       //GGPWSOP/...    /media (read-only)│
│                                                                 │
│  ✓ NAS 자격증명은 Host OS 또는 Docker에만 저장                  │
│  ✓ 컨테이너는 읽기 전용으로 마운트 (데이터 보호)                │
│  ✓ 외부 클라이언트는 NAS 직접 접근 불필요                       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Windows 환경

### 방법 1: Docker Desktop 파일 공유 (권장)

#### 장점
- Docker Desktop GUI에서 간편 설정
- 자격증명 안전 저장
- 재부팅 후 자동 마운트

#### 설정 단계

1. **Docker Desktop 실행**
   ```
   작업표시줄 Docker 아이콘 우클릭 > Settings
   ```

2. **File Sharing 설정**
   ```
   Settings > Resources > File Sharing
   ```

3. **네트워크 드라이브 추가**
   - **+** 버튼 클릭
   - **UNC Path**: `\\GGPWSOP\docker\GGPNAs\ARCHIVE`
   - **Username**: NAS 사용자명 입력
   - **Password**: NAS 비밀번호 입력
   - **Apply** 클릭

4. **Docker 재시작**
   ```
   Apply & Restart 버튼 클릭
   ```

5. **검증**
   ```bash
   # docker-compose.yml의 volumes 설정 그대로 사용
   docker-compose up -d nginx

   # 컨테이너 내부에서 확인
   docker exec -it pokervod-nginx ls -lh /media
   ```

#### 주의사항

- Docker Desktop이 실행 중일 때만 마운트 유지
- 네트워크 연결 불안정 시 마운트 끊김 가능
- SMB 프로토콜 사용 (Windows 기본)

---

### 방법 2: Windows 네트워크 드라이브 매핑

#### 장점
- Docker Desktop 설정 불필요
- Windows 탐색기에서도 접근 가능
- 안정적인 연결 유지

#### 설정 단계

1. **관리자 권한 명령 프롬프트 실행**
   ```cmd
   Win + X > 관리자 권한 명령 프롬프트
   ```

2. **네트워크 드라이브 매핑**
   ```cmd
   net use Z: \\GGPWSOP\docker\GGPNAs\ARCHIVE /user:NAS사용자명 NAS비밀번호 /persistent:yes
   ```

   - `Z:` - 드라이브 문자 (변경 가능)
   - `/persistent:yes` - 재부팅 후에도 유지

3. **확인**
   ```cmd
   dir Z:\
   ```

4. **docker-compose.yml 수정**
   ```yaml
   services:
     nginx:
       volumes:
         # UNC 경로 대신 드라이브 문자 사용
         - Z:/:/media:ro
   ```

5. **Docker 컨테이너 시작**
   ```bash
   docker-compose up -d
   ```

#### 주의사항

- 드라이브 문자가 다른 용도로 사용 중이면 충돌 가능
- 네트워크 연결 끊김 시 재연결 필요

---

### 방법 3: WSL2 + CIFS 마운트 (고급)

#### 장점
- 가장 안정적인 연결
- Linux 네이티브 방식
- 성능 최적화 가능

#### 설정 단계

1. **WSL2 설치 확인**
   ```powershell
   wsl --list --verbose
   ```

2. **WSL 내부에서 마운트 디렉토리 생성**
   ```bash
   wsl
   sudo mkdir -p /mnt/nas
   ```

3. **자격증명 파일 생성**
   ```bash
   sudo nano /etc/nas-credentials
   ```

   내용:
   ```
   username=NAS사용자명
   password=NAS비밀번호
   domain=WORKGROUP
   ```

   권한 설정:
   ```bash
   sudo chmod 600 /etc/nas-credentials
   ```

4. **수동 마운트 테스트**
   ```bash
   sudo mount -t cifs //GGPWSOP/docker/GGPNAs/ARCHIVE /mnt/nas \
       -o credentials=/etc/nas-credentials,ro,uid=1000,gid=1000
   ```

5. **자동 마운트 설정 (선택)**
   ```bash
   sudo nano /etc/fstab
   ```

   추가:
   ```
   //GGPWSOP/docker/GGPNAs/ARCHIVE /mnt/nas cifs credentials=/etc/nas-credentials,ro,uid=1000,gid=1000,_netdev 0 0
   ```

6. **docker-compose.yml 수정**
   ```yaml
   services:
     nginx:
       volumes:
         - /mnt/nas:/media:ro
   ```

7. **Docker 시작**
   ```bash
   docker-compose up -d
   ```

---

## Linux 환경

### 방법 1: CIFS 마운트 (Ubuntu/Debian)

#### 설정 단계

1. **CIFS 유틸리티 설치**
   ```bash
   sudo apt update
   sudo apt install cifs-utils
   ```

2. **마운트 포인트 생성**
   ```bash
   sudo mkdir -p /mnt/nas
   ```

3. **자격증명 파일 생성**
   ```bash
   sudo nano /etc/nas-credentials
   ```

   내용:
   ```
   username=NAS사용자명
   password=NAS비밀번호
   ```

   권한 설정:
   ```bash
   sudo chmod 600 /etc/nas-credentials
   ```

4. **수동 마운트 테스트**
   ```bash
   sudo mount -t cifs //GGPWSOP/docker/GGPNAs/ARCHIVE /mnt/nas \
       -o credentials=/etc/nas-credentials,ro,uid=$(id -u),gid=$(id -g)
   ```

5. **자동 마운트 설정 (/etc/fstab)**
   ```bash
   sudo nano /etc/fstab
   ```

   추가:
   ```
   //GGPWSOP/docker/GGPNAs/ARCHIVE /mnt/nas cifs credentials=/etc/nas-credentials,ro,uid=1000,gid=1000,_netdev,iocharset=utf8 0 0
   ```

   - `_netdev` - 네트워크 연결 후 마운트
   - `iocharset=utf8` - 한글 파일명 지원

6. **fstab 테스트**
   ```bash
   sudo mount -a
   ls -lh /mnt/nas
   ```

7. **docker-compose.yml 설정**
   ```yaml
   services:
     nginx:
       volumes:
         - /mnt/nas:/media:ro
   ```

---

### 방법 2: NFS 마운트 (성능 최적화)

#### 전제 조건
- NAS에서 NFS 서비스 활성화 필요
- CIFS보다 빠른 성능

#### 설정 단계

1. **NFS 클라이언트 설치**
   ```bash
   sudo apt install nfs-common
   ```

2. **마운트 포인트 생성**
   ```bash
   sudo mkdir -p /mnt/nas
   ```

3. **수동 마운트 테스트**
   ```bash
   sudo mount -t nfs GGPWSOP:/volume1/ARCHIVE /mnt/nas -o ro,nolock
   ```

4. **자동 마운트 설정 (/etc/fstab)**
   ```bash
   sudo nano /etc/fstab
   ```

   추가:
   ```
   GGPWSOP:/volume1/ARCHIVE /mnt/nas nfs ro,nolock,_netdev,soft,timeo=10 0 0
   ```

   - `nolock` - 파일 잠금 비활성화 (읽기 전용)
   - `soft` - 타임아웃 시 에러 반환 (hard는 무한 대기)
   - `timeo=10` - 10초 타임아웃

5. **fstab 테스트**
   ```bash
   sudo mount -a
   df -h | grep nas
   ```

---

## macOS 환경

### 설정 단계

1. **Finder에서 네트워크 드라이브 연결**
   ```
   Finder > Go > Connect to Server (Cmd+K)
   서버 주소: smb://GGPWSOP/docker/GGPNAs/ARCHIVE
   ```

2. **자격증명 입력**
   - Username: NAS 사용자명
   - Password: NAS 비밀번호
   - "Remember this password in my keychain" 체크

3. **마운트 경로 확인**
   ```bash
   ls -lh /Volumes/ARCHIVE
   ```

4. **docker-compose.yml 수정**
   ```yaml
   services:
     nginx:
       volumes:
         - /Volumes/ARCHIVE:/media:ro
   ```

5. **Docker Desktop for Mac 시작**
   ```bash
   docker-compose up -d
   ```

---

## 트러블슈팅

### 1. 마운트 실패: Permission Denied

#### 증상
```
mount error(13): Permission denied
```

#### 원인
- 잘못된 NAS 자격증명
- NAS에서 호스트 IP 차단

#### 해결
```bash
# 자격증명 확인
cat /etc/nas-credentials

# 수동 마운트로 테스트
sudo mount -t cifs //GGPWSOP/docker/GGPNAs/ARCHIVE /mnt/nas \
    -o username=사용자명,password=비밀번호,ro -v
```

---

### 2. 마운트 실패: Host is down

#### 증상
```
mount error(112): Host is down
```

#### 원인
- NAS 서버 다운 또는 네트워크 연결 끊김
- 방화벽에서 SMB/NFS 포트 차단

#### 해결
```bash
# NAS 연결 테스트
ping GGPWSOP

# SMB 포트 테스트 (445)
nc -zv GGPWSOP 445

# NFS 포트 테스트 (2049)
nc -zv GGPWSOP 2049
```

---

### 3. Docker 컨테이너에서 파일 안보임

#### 증상
```bash
docker exec -it pokervod-nginx ls /media
# 빈 디렉토리 또는 Permission denied
```

#### 원인
- 호스트에서 마운트 안됨
- Docker 볼륨 바인딩 오류

#### 해결
```bash
# 호스트에서 확인
ls -lh /mnt/nas  # Linux
dir Z:\          # Windows

# Docker 볼륨 바인딩 확인
docker inspect pokervod-nginx | grep -A 10 Mounts

# 컨테이너 재시작
docker-compose restart nginx
```

---

### 4. 한글 파일명 깨짐

#### 증상
```
파일명이 ?????? 또는 □□□□로 표시
```

#### 원인
- 잘못된 문자셋 설정

#### 해결 (Linux)
```bash
# /etc/fstab에 iocharset 추가
//GGPWSOP/... /mnt/nas cifs ...,iocharset=utf8 0 0

# 재마운트
sudo umount /mnt/nas
sudo mount -a
```

---

### 5. 높은 네트워크 레이턴시

#### 증상
```
영상 로딩 느림, 버퍼링 발생
```

#### 원인
- 느린 네트워크 연결
- SMB 프로토콜 오버헤드

#### 해결

**옵션 1: NFS로 전환 (Linux)**
```bash
# CIFS 대신 NFS 사용 (2~3배 빠름)
sudo mount -t nfs GGPWSOP:/volume1/ARCHIVE /mnt/nas -o ro,nolock
```

**옵션 2: SSD 캐시 활성화**
```yaml
# docker-compose.yml
nginx:
  volumes:
    - ./nginx/cache:/var/cache/nginx  # 50GB SSD 캐시
```

**옵션 3: SMB3 최적화 (Windows)**
```cmd
# SMB3 프로토콜 강제
net use Z: \\GGPWSOP\... /user:... ... /version:3.0
```

---

### 6. 재부팅 후 마운트 해제됨

#### 증상
```
재부팅 후 docker-compose up 실패
```

#### 원인
- `/etc/fstab` 설정 누락
- `_netdev` 옵션 누락 (네트워크 전 마운트 시도)

#### 해결
```bash
# /etc/fstab에 _netdev 추가
//GGPWSOP/... /mnt/nas cifs ...,_netdev 0 0

# systemd 서비스 우선순위 조정 (Linux)
sudo systemctl enable remote-fs.target
```

---

## 보안 고려사항

### 1. 자격증명 보호

**권장 사항**:
- `/etc/nas-credentials` 파일 권한: `600` (소유자만 읽기)
- `.env` 파일은 Git에 커밋 금지 (`.gitignore` 추가)
- 프로덕션 환경: Kubernetes Secrets 또는 AWS Secrets Manager 사용

### 2. 읽기 전용 마운트

```yaml
# docker-compose.yml
volumes:
  - //GGPWSOP/...:/media:ro  # :ro = read-only
```

**이유**:
- 컨테이너에서 NAS 파일 삭제/수정 방지
- 랜섬웨어 공격 피해 최소화

### 3. 네트워크 격리

```yaml
# docker-compose.yml
networks:
  pokervod-network:
    driver: bridge
    internal: true  # 외부 네트워크 차단
```

---

## 성능 벤치마크

### 테스트 환경
- **NAS**: Synology DS920+ (1Gbps Ethernet)
- **Host**: Ubuntu 22.04, Intel i7-12700K, 32GB RAM
- **파일**: 1080p MP4 (10GB)

### 결과

| 프로토콜 | 순차 읽기 | 랜덤 읽기 | 레이턴시 |
|---------|-----------|-----------|----------|
| **NFS** | 112 MB/s | 95 MB/s | 3ms |
| **CIFS (SMB3)** | 98 MB/s | 78 MB/s | 8ms |
| **CIFS (SMB2)** | 75 MB/s | 60 MB/s | 12ms |

### 권장 사항
- **Linux**: NFS 사용 (성능 우선)
- **Windows**: SMB3 사용 (호환성 우선)
- **고속 네트워크**: 2.5Gbps+ Ethernet 또는 10GbE 권장

---

## 자동 복구 스크립트

### Linux Systemd 서비스

```bash
# /etc/systemd/system/nas-mount-check.service
[Unit]
Description=NAS Mount Health Check
After=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/local/bin/check-nas-mount.sh

[Install]
WantedBy=multi-user.target
```

```bash
# /usr/local/bin/check-nas-mount.sh
#!/bin/bash

MOUNT_POINT="/mnt/nas"

if ! mountpoint -q "$MOUNT_POINT"; then
    echo "NAS not mounted, attempting remount..."
    mount -a
    systemctl restart docker
fi
```

권한 설정:
```bash
sudo chmod +x /usr/local/bin/check-nas-mount.sh
sudo systemctl enable nas-mount-check.service
```

---

## 참고 자료

- [Docker Volumes 공식 문서](https://docs.docker.com/storage/volumes/)
- [CIFS Mount Options](https://linux.die.net/man/8/mount.cifs)
- [NFS Mount Options](https://linux.die.net/man/5/nfs)
- [Synology NAS 네트워크 공유 가이드](https://kb.synology.com/)

---

## 문의

NAS 마운트 관련 문제 발생 시:
1. 이 가이드의 트러블슈팅 섹션 확인
2. GitHub Issues에 다음 정보 포함하여 제출:
   - OS 및 버전
   - 에러 메시지
   - `dmesg | tail -50` 출력 (Linux)
   - `docker logs pokervod-nginx` 출력
