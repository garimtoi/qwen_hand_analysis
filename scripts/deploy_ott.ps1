# PokerVOD OTT - Quick Deployment Script
# Windows PowerShell 배포 자동화 스크립트

param(
    [Parameter(Mandatory=$false)]
    [ValidateSet('start', 'stop', 'restart', 'status', 'logs', 'clean')]
    [string]$Action = 'start',

    [Parameter(Mandatory=$false)]
    [ValidateSet('local', 'external', 'monitoring', 'full')]
    [string]$Profile = 'local',

    [Parameter(Mandatory=$false)]
    [string]$EnvFile = '.env.ott'
)

# ============================================================
# Configuration
# ============================================================
$PROJECT_ROOT = "D:\AI\claude01\qwen_hand_analysis"
$COMPOSE_FILE = "docker-compose.ott.yml"
$LOG_FILE = "logs\deployment-$(Get-Date -Format 'yyyyMMdd-HHmmss').log"

# ============================================================
# Helper Functions
# ============================================================
function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logMessage = "[$timestamp] [$Level] $Message"
    Write-Host $logMessage
    Add-Content -Path (Join-Path $PROJECT_ROOT $LOG_FILE) -Value $logMessage
}

function Check-Prerequisites {
    Write-Log "Prerequisites 확인 중..."

    # Docker Desktop 확인
    try {
        $dockerVersion = docker --version
        Write-Log "Docker: $dockerVersion"
    } catch {
        Write-Log "Docker Desktop이 설치되지 않았습니다." "ERROR"
        exit 1
    }

    # Docker Compose 확인
    try {
        $composeVersion = docker-compose --version
        Write-Log "Docker Compose: $composeVersion"
    } catch {
        Write-Log "Docker Compose가 설치되지 않았습니다." "ERROR"
        exit 1
    }

    # .env 파일 확인
    $envPath = Join-Path $PROJECT_ROOT $EnvFile
    if (-not (Test-Path $envPath)) {
        Write-Log ".env 파일이 없습니다: $envPath" "ERROR"
        Write-Log "실행: cp .env.ott.example .env.ott" "ERROR"
        exit 1
    }

    # NAS 연결 확인
    $nasPath = "\\GGPWSOP\docker\GGPNAs\ARCHIVE"
    if (-not (Test-Path $nasPath)) {
        Write-Log "NAS 마운트 실패: $nasPath" "WARNING"
        Write-Log "실행: net use $nasPath" "WARNING"
    } else {
        Write-Log "NAS 연결 확인: $nasPath"
    }

    Write-Log "Prerequisites 확인 완료"
}

function Create-Directories {
    Write-Log "필수 디렉터리 생성 중..."

    $directories = @(
        "cache\nginx\hls",
        "cache\nginx\metadata",
        "data\postgres",
        "data\redis",
        "logs\nginx",
        "logs\backend",
        "logs\postgres",
        "logs\redis",
        "backups\postgres",
        "secrets"
    )

    foreach ($dir in $directories) {
        $fullPath = Join-Path $PROJECT_ROOT $dir
        if (-not (Test-Path $fullPath)) {
            New-Item -ItemType Directory -Path $fullPath -Force | Out-Null
            Write-Log "디렉터리 생성: $dir"
        }
    }

    Write-Log "디렉터리 생성 완료"
}

function Start-Stack {
    param([string]$Profile)

    Write-Log "Docker Compose 스택 시작 중 (Profile: $Profile)..."

    Set-Location $PROJECT_ROOT

    $composeCmd = "docker-compose -f $COMPOSE_FILE --env-file $EnvFile"

    switch ($Profile) {
        'local' {
            # 로컬만 (외부 접속 없음)
            & docker-compose -f $COMPOSE_FILE --env-file $EnvFile up -d
        }
        'external' {
            # 외부 접속 포함 (Cloudflare Tunnel)
            & docker-compose -f $COMPOSE_FILE --env-file $EnvFile --profile external up -d
        }
        'monitoring' {
            # 모니터링 포함
            & docker-compose -f $COMPOSE_FILE --env-file $EnvFile --profile monitoring up -d
        }
        'full' {
            # 모든 프로파일
            & docker-compose -f $COMPOSE_FILE --env-file $EnvFile --profile external --profile monitoring up -d
        }
    }

    if ($LASTEXITCODE -eq 0) {
        Write-Log "스택 시작 완료"
        Start-Sleep -Seconds 10
        Check-Health
    } else {
        Write-Log "스택 시작 실패" "ERROR"
        exit 1
    }
}

function Stop-Stack {
    Write-Log "Docker Compose 스택 중지 중..."

    Set-Location $PROJECT_ROOT
    & docker-compose -f $COMPOSE_FILE down

    if ($LASTEXITCODE -eq 0) {
        Write-Log "스택 중지 완료"
    } else {
        Write-Log "스택 중지 실패" "ERROR"
    }
}

function Restart-Stack {
    Stop-Stack
    Start-Sleep -Seconds 5
    Start-Stack -Profile $Profile
}

function Check-Health {
    Write-Log "헬스체크 수행 중..."

    # Nginx
    try {
        $response = Invoke-WebRequest -Uri "http://localhost/health" -TimeoutSec 5 -ErrorAction Stop
        Write-Log "Nginx: OK ($($response.StatusCode))"
    } catch {
        Write-Log "Nginx: FAIL" "ERROR"
    }

    # Backend
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:7000/health" -TimeoutSec 5 -ErrorAction Stop
        Write-Log "Backend: OK ($($response.StatusCode))"
    } catch {
        Write-Log "Backend: FAIL" "ERROR"
    }

    # Frontend
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:3000" -TimeoutSec 5 -ErrorAction Stop
        Write-Log "Frontend: OK ($($response.StatusCode))"
    } catch {
        Write-Log "Frontend: FAIL" "ERROR"
    }

    # PostgreSQL
    try {
        $result = docker exec pokervod-db-ott pg_isready -U pokervod 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Log "PostgreSQL: OK"
        } else {
            Write-Log "PostgreSQL: FAIL" "ERROR"
        }
    } catch {
        Write-Log "PostgreSQL: FAIL" "ERROR"
    }

    # Redis
    try {
        $result = docker exec pokervod-redis-ott redis-cli ping 2>&1
        if ($result -eq "PONG") {
            Write-Log "Redis: OK"
        } else {
            Write-Log "Redis: FAIL" "ERROR"
        }
    } catch {
        Write-Log "Redis: FAIL" "ERROR"
    }

    Write-Log "헬스체크 완료"
}

function Show-Status {
    Write-Host "`n============================================================"
    Write-Host "PokerVOD OTT - Status"
    Write-Host "============================================================`n"

    # 컨테이너 상태
    docker ps --filter "name=pokervod" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

    Write-Host "`n"

    # 리소스 사용량
    docker stats --no-stream --filter "name=pokervod" --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"

    Write-Host "`n"

    # 디스크 사용량
    Write-Host "Disk Usage:"
    $cacheSize = (Get-ChildItem -Path (Join-Path $PROJECT_ROOT "cache") -Recurse | Measure-Object -Property Length -Sum).Sum / 1GB
    $dataSize = (Get-ChildItem -Path (Join-Path $PROJECT_ROOT "data") -Recurse | Measure-Object -Property Length -Sum).Sum / 1GB
    Write-Host "Cache: $([math]::Round($cacheSize, 2)) GB"
    Write-Host "Data: $([math]::Round($dataSize, 2)) GB"

    Write-Host "`n============================================================`n"
}

function Show-Logs {
    param([string]$Service = "")

    Write-Log "로그 확인 중..."

    Set-Location $PROJECT_ROOT

    if ($Service) {
        & docker-compose -f $COMPOSE_FILE logs -f --tail=100 $Service
    } else {
        & docker-compose -f $COMPOSE_FILE logs -f --tail=50
    }
}

function Clean-Resources {
    Write-Log "리소스 정리 중..."

    # 미사용 컨테이너 제거
    Write-Log "미사용 컨테이너 제거..."
    docker container prune -f

    # 미사용 이미지 제거
    Write-Log "미사용 이미지 제거..."
    docker image prune -f

    # 미사용 볼륨 제거 (주의!)
    Write-Log "미사용 볼륨 제거 (데이터 손실 주의)..."
    docker volume prune -f

    # 오래된 로그 압축 (7일 이상)
    Write-Log "오래된 로그 압축 중..."
    Get-ChildItem -Path (Join-Path $PROJECT_ROOT "logs") -Recurse -Filter "*.log" |
        Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-7) } |
        ForEach-Object {
            $zipPath = "$($_.FullName).gz"
            if (-not (Test-Path $zipPath)) {
                Compress-Archive -Path $_.FullName -DestinationPath $zipPath
                Remove-Item $_.FullName
                Write-Log "압축: $($_.Name)"
            }
        }

    # 오래된 캐시 삭제 (30일 이상)
    Write-Log "오래된 캐시 삭제 중..."
    Get-ChildItem -Path (Join-Path $PROJECT_ROOT "cache\nginx\hls") -Recurse -File |
        Where-Object { $_.LastAccessTime -lt (Get-Date).AddDays(-30) } |
        Remove-Item -Force

    Write-Log "리소스 정리 완료"
}

# ============================================================
# Main Execution
# ============================================================
Write-Host @"
============================================================
  PokerVOD OTT Platform - Deployment Script
  Action: $Action
  Profile: $Profile
============================================================
"@

switch ($Action) {
    'start' {
        Check-Prerequisites
        Create-Directories
        Start-Stack -Profile $Profile
        Show-Status
    }
    'stop' {
        Stop-Stack
    }
    'restart' {
        Restart-Stack
    }
    'status' {
        Show-Status
    }
    'logs' {
        Show-Logs
    }
    'clean' {
        Clean-Resources
    }
    default {
        Write-Host "사용법: .\deploy_ott.ps1 -Action [start|stop|restart|status|logs|clean] -Profile [local|external|monitoring|full]"
        exit 1
    }
}

Write-Log "작업 완료: $Action"
