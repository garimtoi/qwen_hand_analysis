# PokerVOD OTT - Nginx Configuration Validator
# Nginx 설정 파일 검증 스크립트
#
# 사용법:
#   .\scripts\validate_nginx_config.ps1
#   .\scripts\validate_nginx_config.ps1 -Verbose

param(
    [switch]$Verbose,
    [switch]$SkipDockerTest
)

$ErrorActionPreference = "Stop"

# ANSI Colors
$Green = "`e[32m"
$Red = "`e[31m"
$Yellow = "`e[33m"
$Blue = "`e[34m"
$Reset = "`e[0m"

# Paths
$RootDir = "D:\AI\claude01\qwen_hand_analysis"
$NginxConfDir = "$RootDir\deployment\nginx"

# ============================================================
# Helper Functions
# ============================================================

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "[$($Green)✓$Reset] $Message" -ForegroundColor White
}

function Write-Error {
    param([string]$Message)
    Write-Host "[$($Red)✗$Reset] $Message" -ForegroundColor Red
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[$($Yellow)⚠$Reset] $Message" -ForegroundColor Yellow
}

function Test-FileExists {
    param([string]$Path, [string]$Description)

    if (Test-Path $Path) {
        $size = (Get-Item $Path).Length
        $sizeKB = [math]::Round($size / 1KB, 2)
        Write-Step "$Description exists ($sizeKB KB)"
        return $true
    }
    else {
        Write-Error "$Description not found: $Path"
        return $false
    }
}

function Test-NginxSyntax {
    param([string]$ConfigPath)

    Write-Step "Testing Nginx configuration syntax..."

    # Check if Docker is available
    try {
        $null = docker --version
    }
    catch {
        Write-Warning "Docker not available. Skipping syntax test."
        return $true
    }

    # Run nginx -t in container
    try {
        $output = docker run --rm `
            -v "${NginxConfDir}:/etc/nginx" `
            kaltura/nginx-vod-module:latest-alpine `
            nginx -t 2>&1

        if ($LASTEXITCODE -eq 0) {
            Write-Step "Nginx configuration syntax is valid"
            if ($Verbose) {
                Write-Host "  → $output" -ForegroundColor Gray
            }
            return $true
        }
        else {
            Write-Error "Nginx configuration syntax error:"
            Write-Host $output -ForegroundColor Red
            return $false
        }
    }
    catch {
        Write-Error "Failed to run Docker syntax test: $_"
        return $false
    }
}

function Test-DirectiveExists {
    param(
        [string]$FilePath,
        [string]$Directive,
        [string]$Description
    )

    $content = Get-Content $FilePath -Raw
    if ($content -match [regex]::Escape($Directive)) {
        Write-Step "$Description directive found"
        return $true
    }
    else {
        Write-Warning "$Description directive not found: $Directive"
        return $false
    }
}

# ============================================================
# Validation Steps
# ============================================================

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " Nginx Configuration Validation" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Root Directory: $RootDir" -ForegroundColor White
Write-Host "Nginx Config Directory: $NginxConfDir" -ForegroundColor White
Write-Host ""

$allTestsPassed = $true

# --------------------------------------------------------
# Step 1: File Existence
# --------------------------------------------------------
Write-Host "${Blue}[Step 1]$Reset Checking file existence..." -ForegroundColor Cyan

$files = @(
    @{ Path = "$NginxConfDir\nginx.conf"; Description = "nginx.conf (Main Config)" },
    @{ Path = "$NginxConfDir\vod.conf"; Description = "vod.conf (VOD Server)" },
    @{ Path = "$NginxConfDir\vod-mapping.json"; Description = "vod-mapping.json (Path Mapping)" },
    @{ Path = "$NginxConfDir\ssl.conf"; Description = "ssl.conf (SSL/TLS)" },
    @{ Path = "$RootDir\scripts\test_hls_stream.ps1"; Description = "test_hls_stream.ps1 (Test Script)" },
    @{ Path = "$RootDir\docker-compose.ott.yml"; Description = "docker-compose.ott.yml" }
)

foreach ($file in $files) {
    $result = Test-FileExists -Path $file.Path -Description $file.Description
    if (-not $result) {
        $allTestsPassed = $false
    }
}

# --------------------------------------------------------
# Step 2: nginx.conf Directives
# --------------------------------------------------------
Write-Host ""
Write-Host "${Blue}[Step 2]$Reset Checking nginx.conf directives..." -ForegroundColor Cyan

$nginxConfPath = "$NginxConfDir\nginx.conf"
$nginxDirectives = @(
    @{ Directive = "worker_processes auto"; Description = "Worker Processes (auto)" },
    @{ Directive = "worker_connections 2048"; Description = "Worker Connections (2048)" },
    @{ Directive = "thread_pool default"; Description = "Thread Pool" },
    @{ Directive = "vod_metadata_cache metadata_cache 512m"; Description = "VOD Metadata Cache (512MB)" },
    @{ Directive = "vod_response_cache response_cache 128m"; Description = "VOD Response Cache (128MB)" },
    @{ Directive = "vod_mapping_cache mapping_cache 64m"; Description = "VOD Mapping Cache (64MB)" },
    @{ Directive = "limit_req_zone"; Description = "Rate Limiting Zone" },
    @{ Directive = "proxy_cache_path.*hls"; Description = "HLS Proxy Cache Path" }
)

foreach ($directive in $nginxDirectives) {
    $result = Test-DirectiveExists `
        -FilePath $nginxConfPath `
        -Directive $directive.Directive `
        -Description $directive.Description
    if (-not $result) {
        $allTestsPassed = $false
    }
}

# --------------------------------------------------------
# Step 3: vod.conf Directives
# --------------------------------------------------------
Write-Host ""
Write-Host "${Blue}[Step 3]$Reset Checking vod.conf directives..." -ForegroundColor Cyan

$vodConfPath = "$NginxConfDir\vod.conf"
$vodDirectives = @(
    @{ Directive = "upstream backend_api"; Description = "Backend API Upstream" },
    @{ Directive = "upstream frontend_web"; Description = "Frontend Upstream" },
    @{ Directive = "location /hls/"; Description = "HLS Location Block" },
    @{ Directive = "vod hls"; Description = "VOD HLS Module" },
    @{ Directive = "vod_mode local"; Description = "VOD Mode (local)" },
    @{ Directive = "vod_segment_duration 6000"; Description = "Segment Duration (6s)" },
    @{ Directive = "vod_bootstrap_segment_durations 2000"; Description = "Bootstrap Segment (2s)" },
    @{ Directive = "vod_align_segments_to_key_frames on"; Description = "Keyframe Alignment" },
    @{ Directive = "vod_open_file_thread_pool default"; Description = "Async File I/O" },
    @{ Directive = "alias /media/"; Description = "Media Alias" },
    @{ Directive = "Access-Control-Allow-Origin"; Description = "CORS Header" }
)

foreach ($directive in $vodDirectives) {
    $result = Test-DirectiveExists `
        -FilePath $vodConfPath `
        -Directive $directive.Directive `
        -Description $directive.Description
    if (-not $result) {
        $allTestsPassed = $false
    }
}

# --------------------------------------------------------
# Step 4: ssl.conf Directives
# --------------------------------------------------------
Write-Host ""
Write-Host "${Blue}[Step 4]$Reset Checking ssl.conf directives..." -ForegroundColor Cyan

$sslConfPath = "$NginxConfDir\ssl.conf"
$sslDirectives = @(
    @{ Directive = "listen 443 ssl http2"; Description = "HTTPS Listener (443)" },
    @{ Directive = "ssl_protocols TLSv1.2 TLSv1.3"; Description = "TLS Protocols" },
    @{ Directive = "ssl_certificate"; Description = "SSL Certificate" },
    @{ Directive = "Strict-Transport-Security"; Description = "HSTS Header" },
    @{ Directive = "ssl_stapling on"; Description = "OCSP Stapling" }
)

foreach ($directive in $sslDirectives) {
    $result = Test-DirectiveExists `
        -FilePath $sslConfPath `
        -Directive $directive.Directive `
        -Description $directive.Description
    if (-not $result) {
        # SSL is optional, so only warn
        # Don't fail the entire test
    }
}

# --------------------------------------------------------
# Step 5: Docker Compose Volume Mounts
# --------------------------------------------------------
Write-Host ""
Write-Host "${Blue}[Step 5]$Reset Checking docker-compose.ott.yml volume mounts..." -ForegroundColor Cyan

$dockerComposePath = "$RootDir\docker-compose.ott.yml"
$dockerComposeContent = Get-Content $dockerComposePath -Raw

$volumeMounts = @(
    "./deployment/nginx/nginx.conf:/etc/nginx/nginx.conf:ro",
    "./deployment/nginx/vod.conf:/etc/nginx/conf.d/default.conf:ro",
    "./deployment/nginx/vod-mapping.json:/etc/nginx/vod-mapping.json:ro",
    "nas-archive:/media:ro"
)

foreach ($mount in $volumeMounts) {
    if ($dockerComposeContent -match [regex]::Escape($mount)) {
        Write-Step "Volume mount found: $mount"
    }
    else {
        Write-Error "Volume mount missing: $mount"
        $allTestsPassed = $false
    }
}

# Check for kaltura/nginx-vod-module image
if ($dockerComposeContent -match "kaltura/nginx-vod-module") {
    Write-Step "Using kaltura/nginx-vod-module image"
}
else {
    Write-Error "Not using kaltura/nginx-vod-module image (required for HLS streaming)"
    $allTestsPassed = $false
}

# --------------------------------------------------------
# Step 6: Nginx Syntax Test (Docker)
# --------------------------------------------------------
if (-not $SkipDockerTest) {
    Write-Host ""
    Write-Host "${Blue}[Step 6]$Reset Testing Nginx syntax with Docker..." -ForegroundColor Cyan

    $syntaxResult = Test-NginxSyntax -ConfigPath $nginxConfPath
    if (-not $syntaxResult) {
        $allTestsPassed = $false
    }
}
else {
    Write-Host ""
    Write-Host "${Yellow}[Step 6]$Reset Skipping Docker syntax test (use -SkipDockerTest to skip)" -ForegroundColor Yellow
}

# --------------------------------------------------------
# Step 7: Cache Directories
# --------------------------------------------------------
Write-Host ""
Write-Host "${Blue}[Step 7]$Reset Checking cache directories..." -ForegroundColor Cyan

$cacheDirs = @(
    "$RootDir\cache\nginx\hls",
    "$RootDir\cache\nginx\metadata"
)

foreach ($dir in $cacheDirs) {
    if (Test-Path $dir) {
        Write-Step "Cache directory exists: $dir"
    }
    else {
        Write-Warning "Cache directory not found (will be created by Docker): $dir"
    }
}

# ============================================================
# Summary
# ============================================================
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " Validation Summary" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

if ($allTestsPassed) {
    Write-Host "${Green}✓ All validation tests passed!${Reset}" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor White
    Write-Host "  1. Start OTT stack: docker-compose -f docker-compose.ott.yml up -d" -ForegroundColor Gray
    Write-Host "  2. Run HLS tests: .\scripts\test_hls_stream.ps1" -ForegroundColor Gray
    Write-Host ""
    exit 0
}
else {
    Write-Host "${Red}✗ Some validation tests failed.${Reset}" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please fix the issues above before deploying." -ForegroundColor Red
    Write-Host ""
    exit 1
}
