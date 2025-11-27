# OTT Platform Phase 1 Integration Test
# 5000번대 포트 사용

param(
    [switch]$SkipDocker,
    [switch]$Verbose
)

$ErrorActionPreference = "Stop"
$Host.UI.RawUI.WindowTitle = "OTT Integration Test"

Write-Host "`n" -NoNewline
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "   OTT Platform Phase 1 - Integration Test" -ForegroundColor Cyan
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host ""

# Port Configuration (5000번대)
$PORTS = @{
    Backend = 5000
    Frontend = 5001
    Nginx = 5080
    PostgreSQL = 5432
    Redis = 5379
}

$results = @()

function Test-Port {
    param([int]$Port, [string]$ServiceName)

    Write-Host "  Testing $ServiceName (port $Port)... " -NoNewline

    try {
        $tcp = New-Object System.Net.Sockets.TcpClient
        $tcp.Connect("localhost", $Port)
        $tcp.Close()
        Write-Host "OK" -ForegroundColor Green
        return $true
    }
    catch {
        Write-Host "FAILED" -ForegroundColor Red
        return $false
    }
}

function Test-HttpEndpoint {
    param([string]$Url, [string]$Name, [int]$TimeoutSec = 5)

    Write-Host "  Testing $Name... " -NoNewline

    try {
        $response = Invoke-WebRequest -Uri $Url -TimeoutSec $TimeoutSec -UseBasicParsing -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            Write-Host "OK ($($response.StatusCode))" -ForegroundColor Green
            return @{ Success = $true; Status = $response.StatusCode }
        } else {
            Write-Host "WARN ($($response.StatusCode))" -ForegroundColor Yellow
            return @{ Success = $true; Status = $response.StatusCode }
        }
    }
    catch {
        Write-Host "FAILED" -ForegroundColor Red
        if ($Verbose) {
            Write-Host "    Error: $($_.Exception.Message)" -ForegroundColor DarkGray
        }
        return @{ Success = $false; Error = $_.Exception.Message }
    }
}

# ============================================================
# Test 1: Port Availability Check
# ============================================================
Write-Host "`n[1/5] Port Availability Check" -ForegroundColor Yellow
Write-Host "-" * 40

$portResults = @{}
foreach ($service in $PORTS.GetEnumerator()) {
    $portResults[$service.Key] = Test-Port -Port $service.Value -ServiceName $service.Key
}

# ============================================================
# Test 2: Backend API Health Check
# ============================================================
Write-Host "`n[2/5] Backend API Health Check" -ForegroundColor Yellow
Write-Host "-" * 40

$backendTests = @(
    @{ Url = "http://localhost:$($PORTS.Backend)/health"; Name = "Health Endpoint" }
    @{ Url = "http://localhost:$($PORTS.Backend)/docs"; Name = "OpenAPI Docs" }
    @{ Url = "http://localhost:$($PORTS.Backend)/api/v1/catalogs"; Name = "Catalogs API" }
)

foreach ($test in $backendTests) {
    $result = Test-HttpEndpoint -Url $test.Url -Name $test.Name
    $results += @{ Test = "Backend: $($test.Name)"; Success = $result.Success }
}

# ============================================================
# Test 3: Frontend Check
# ============================================================
Write-Host "`n[3/5] Frontend Check" -ForegroundColor Yellow
Write-Host "-" * 40

$frontendTests = @(
    @{ Url = "http://localhost:$($PORTS.Frontend)"; Name = "Homepage" }
    @{ Url = "http://localhost:$($PORTS.Frontend)/catalogs"; Name = "Catalogs Page" }
)

foreach ($test in $frontendTests) {
    $result = Test-HttpEndpoint -Url $test.Url -Name $test.Name
    $results += @{ Test = "Frontend: $($test.Name)"; Success = $result.Success }
}

# ============================================================
# Test 4: Nginx HLS Check
# ============================================================
Write-Host "`n[4/5] Nginx HLS Streaming Check" -ForegroundColor Yellow
Write-Host "-" * 40

$nginxTests = @(
    @{ Url = "http://localhost:$($PORTS.Nginx)/health"; Name = "Nginx Health" }
)

foreach ($test in $nginxTests) {
    $result = Test-HttpEndpoint -Url $test.Url -Name $test.Name
    $results += @{ Test = "Nginx: $($test.Name)"; Success = $result.Success }
}

# ============================================================
# Test 5: Database Connectivity
# ============================================================
Write-Host "`n[5/5] Database Connectivity" -ForegroundColor Yellow
Write-Host "-" * 40

# PostgreSQL via psql or TCP check
Write-Host "  Testing PostgreSQL... " -NoNewline
if ($portResults["PostgreSQL"]) {
    Write-Host "OK (port open)" -ForegroundColor Green
    $results += @{ Test = "PostgreSQL"; Success = $true }
} else {
    Write-Host "FAILED" -ForegroundColor Red
    $results += @{ Test = "PostgreSQL"; Success = $false }
}

# Redis via TCP check
Write-Host "  Testing Redis... " -NoNewline
if ($portResults["Redis"]) {
    Write-Host "OK (port open)" -ForegroundColor Green
    $results += @{ Test = "Redis"; Success = $true }
} else {
    Write-Host "FAILED" -ForegroundColor Red
    $results += @{ Test = "Redis"; Success = $false }
}

# ============================================================
# Summary
# ============================================================
Write-Host "`n" -NoNewline
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "   Test Summary" -ForegroundColor Cyan
Write-Host "=" * 60 -ForegroundColor Cyan

$passed = ($results | Where-Object { $_.Success }).Count
$total = $results.Count

Write-Host ""
foreach ($r in $results) {
    $status = if ($r.Success) { "[PASS]" } else { "[FAIL]" }
    $color = if ($r.Success) { "Green" } else { "Red" }
    Write-Host "  $status $($r.Test)" -ForegroundColor $color
}

Write-Host ""
Write-Host "-" * 40

if ($passed -eq $total) {
    Write-Host "  All tests passed! ($passed/$total)" -ForegroundColor Green
    Write-Host ""
    Write-Host "  OTT Platform URLs:" -ForegroundColor Cyan
    Write-Host "    - Frontend:  http://localhost:$($PORTS.Frontend)"
    Write-Host "    - Backend:   http://localhost:$($PORTS.Backend)"
    Write-Host "    - API Docs:  http://localhost:$($PORTS.Backend)/docs"
    Write-Host "    - HLS:       http://localhost:$($PORTS.Nginx)/hls/{video_id}/master.m3u8"
    exit 0
} else {
    Write-Host "  Some tests failed ($passed/$total)" -ForegroundColor Red
    Write-Host ""
    Write-Host "  Troubleshooting:" -ForegroundColor Yellow
    Write-Host "    1. Start services: docker-compose -f docker-compose.ott.yml up -d"
    Write-Host "    2. Check logs: docker-compose -f docker-compose.ott.yml logs -f"
    Write-Host "    3. Verify ports: netstat -an | findstr '5000 5001 5080'"
    exit 1
}
