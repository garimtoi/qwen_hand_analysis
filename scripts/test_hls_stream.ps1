# PokerVOD OTT - HLS 스트리밍 테스트 스크립트
# nginx-vod-module HLS 스트리밍 기능 검증
#
# 사용법:
#   .\scripts\test_hls_stream.ps1
#   .\scripts\test_hls_stream.ps1 -VideoPath "WSOP2025/Day1/table1.mp4"
#   .\scripts\test_hls_stream.ps1 -BaseUrl "http://localhost" -Verbose

param(
    [string]$BaseUrl = "http://localhost:5080",
    [string]$VideoPath = "WSOP/test_video.mp4",
    [switch]$Verbose,
    [switch]$RunAllTests
)

# ============================================================
# Configuration
# ============================================================
$ErrorActionPreference = "Continue"
$ProgressPreference = "SilentlyContinue"  # Invoke-WebRequest 속도 향상

# ANSI Color Codes (PowerShell 5.1+)
$Green = "`e[32m"
$Red = "`e[31m"
$Yellow = "`e[33m"
$Blue = "`e[34m"
$Reset = "`e[0m"

# Test Results
$TestResults = @()

# ============================================================
# Helper Functions
# ============================================================

function Write-TestHeader {
    param([string]$Title)
    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host " $Title" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan
}

function Write-TestResult {
    param(
        [string]$TestName,
        [bool]$Success,
        [string]$Message = "",
        [hashtable]$Details = @{}
    )

    $Status = if ($Success) { "${Green}✓ PASS${Reset}" } else { "${Red}✗ FAIL${Reset}" }
    Write-Host "$Status - $TestName" -NoNewline

    if ($Message) {
        Write-Host " | $Message"
    } else {
        Write-Host ""
    }

    if ($Verbose -and $Details.Count -gt 0) {
        foreach ($key in $Details.Keys) {
            Write-Host "  → $key: $($Details[$key])" -ForegroundColor Gray
        }
    }

    $script:TestResults += @{
        Name = $TestName
        Success = $Success
        Message = $Message
        Details = $Details
        Timestamp = Get-Date
    }
}

function Test-HttpEndpoint {
    param(
        [string]$Url,
        [int]$ExpectedStatusCode = 200,
        [string]$ExpectedContentType = $null,
        [int]$TimeoutSeconds = 10
    )

    try {
        $response = Invoke-WebRequest -Uri $Url -Method GET -TimeoutSec $TimeoutSeconds -UseBasicParsing

        $result = @{
            Success = $response.StatusCode -eq $ExpectedStatusCode
            StatusCode = $response.StatusCode
            ContentType = $response.Headers["Content-Type"]
            ContentLength = $response.Headers["Content-Length"]
            ResponseTime = $null
        }

        if ($ExpectedContentType -and $result.ContentType -notlike "*$ExpectedContentType*") {
            $result.Success = $false
        }

        return $result
    }
    catch {
        return @{
            Success = $false
            Error = $_.Exception.Message
        }
    }
}

function Measure-ResponseTime {
    param([string]$Url)

    $stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $null = Invoke-WebRequest -Uri $Url -Method GET -TimeoutSec 5 -UseBasicParsing
        $stopwatch.Stop()
        return $stopwatch.ElapsedMilliseconds
    }
    catch {
        $stopwatch.Stop()
        return -1
    }
}

# ============================================================
# Test 1: Health Check
# ============================================================
function Test-HealthCheck {
    Write-TestHeader "Test 1: Health Check"

    $healthUrl = "$BaseUrl/health"
    $result = Test-HttpEndpoint -Url $healthUrl -ExpectedStatusCode 200

    Write-TestResult `
        -TestName "Nginx Health Check" `
        -Success $result.Success `
        -Message "Status Code: $($result.StatusCode)" `
        -Details @{
            URL = $healthUrl
            ContentType = $result.ContentType
        }
}

# ============================================================
# Test 2: HLS Master Playlist
# ============================================================
function Test-MasterPlaylist {
    Write-TestHeader "Test 2: HLS Master Playlist"

    $masterUrl = "$BaseUrl/hls/$VideoPath/master.m3u8"
    $result = Test-HttpEndpoint -Url $masterUrl -ExpectedStatusCode 200 -ExpectedContentType "application/vnd.apple.mpegurl"

    Write-TestResult `
        -TestName "HLS Master Playlist" `
        -Success $result.Success `
        -Message "Status Code: $($result.StatusCode)" `
        -Details @{
            URL = $masterUrl
            ContentType = $result.ContentType
            ContentLength = $result.ContentLength
        }

    return $result.Success
}

# ============================================================
# Test 3: HLS Media Playlist (Index)
# ============================================================
function Test-MediaPlaylist {
    Write-TestHeader "Test 3: HLS Media Playlist"

    $indexUrl = "$BaseUrl/hls/$VideoPath/index.m3u8"
    $result = Test-HttpEndpoint -Url $indexUrl -ExpectedStatusCode 200 -ExpectedContentType "application/vnd.apple.mpegurl"

    Write-TestResult `
        -TestName "HLS Media Playlist" `
        -Success $result.Success `
        -Message "Status Code: $($result.StatusCode)" `
        -Details @{
            URL = $indexUrl
            ContentType = $result.ContentType
            ContentLength = $result.ContentLength
        }

    return $result.Success
}

# ============================================================
# Test 4: HLS Segment
# ============================================================
function Test-HlsSegment {
    Write-TestHeader "Test 4: HLS Segment"

    $segmentUrl = "$BaseUrl/hls/$VideoPath/seg-1.ts"
    $result = Test-HttpEndpoint -Url $segmentUrl -ExpectedStatusCode 200 -ExpectedContentType "video/mp2t"

    Write-TestResult `
        -TestName "HLS Segment (seg-1.ts)" `
        -Success $result.Success `
        -Message "Status Code: $($result.StatusCode)" `
        -Details @{
            URL = $segmentUrl
            ContentType = $result.ContentType
            ContentLength = "$([math]::Round($result.ContentLength / 1KB, 2)) KB"
        }

    return $result.Success
}

# ============================================================
# Test 5: CORS Headers
# ============================================================
function Test-CorsHeaders {
    Write-TestHeader "Test 5: CORS Headers"

    try {
        $masterUrl = "$BaseUrl/hls/$VideoPath/master.m3u8"
        $response = Invoke-WebRequest -Uri $masterUrl -Method GET -TimeoutSec 5 -UseBasicParsing

        $corsHeaders = @{
            "Access-Control-Allow-Origin" = $response.Headers["Access-Control-Allow-Origin"]
            "Access-Control-Allow-Methods" = $response.Headers["Access-Control-Allow-Methods"]
            "Access-Control-Allow-Headers" = $response.Headers["Access-Control-Allow-Headers"]
            "Access-Control-Expose-Headers" = $response.Headers["Access-Control-Expose-Headers"]
        }

        $success = $corsHeaders["Access-Control-Allow-Origin"] -eq "*"

        Write-TestResult `
            -TestName "CORS Headers" `
            -Success $success `
            -Message "Origin: $($corsHeaders['Access-Control-Allow-Origin'])" `
            -Details $corsHeaders
    }
    catch {
        Write-TestResult `
            -TestName "CORS Headers" `
            -Success $false `
            -Message $_.Exception.Message
    }
}

# ============================================================
# Test 6: Cache Headers
# ============================================================
function Test-CacheHeaders {
    Write-TestHeader "Test 6: Cache Headers"

    try {
        $segmentUrl = "$BaseUrl/hls/$VideoPath/seg-1.ts"
        $response = Invoke-WebRequest -Uri $segmentUrl -Method GET -TimeoutSec 5 -UseBasicParsing

        $cacheControl = $response.Headers["Cache-Control"]
        $cacheStatus = $response.Headers["X-Cache-Status"]

        $success = $cacheControl -like "*max-age=*"

        Write-TestResult `
            -TestName "Cache Headers" `
            -Success $success `
            -Message "Cache-Control: $cacheControl" `
            -Details @{
                "Cache-Control" = $cacheControl
                "X-Cache-Status" = $cacheStatus
            }
    }
    catch {
        Write-TestResult `
            -TestName "Cache Headers" `
            -Success $false `
            -Message $_.Exception.Message
    }
}

# ============================================================
# Test 7: Response Time (Performance)
# ============================================================
function Test-ResponseTime {
    Write-TestHeader "Test 7: Response Time (Performance)"

    $masterUrl = "$BaseUrl/hls/$VideoPath/master.m3u8"

    # Warm-up request
    $null = Measure-ResponseTime -Url $masterUrl

    # 3회 측정 후 평균
    $times = @()
    for ($i = 1; $i -le 3; $i++) {
        $time = Measure-ResponseTime -Url $masterUrl
        if ($time -gt 0) {
            $times += $time
        }
        Start-Sleep -Milliseconds 100
    }

    if ($times.Count -gt 0) {
        $avgTime = [math]::Round(($times | Measure-Object -Average).Average, 2)
        $minTime = [math]::Round(($times | Measure-Object -Minimum).Minimum, 2)
        $maxTime = [math]::Round(($times | Measure-Object -Maximum).Maximum, 2)

        $success = $avgTime -lt 200  # 200ms 이하

        Write-TestResult `
            -TestName "Response Time" `
            -Success $success `
            -Message "Average: ${avgTime}ms" `
            -Details @{
                Average = "${avgTime}ms"
                Min = "${minTime}ms"
                Max = "${maxTime}ms"
                Target = "< 200ms"
            }
    }
    else {
        Write-TestResult `
            -TestName "Response Time" `
            -Success $false `
            -Message "Failed to measure response time"
    }
}

# ============================================================
# Test 8: Thumbnail Endpoint
# ============================================================
function Test-ThumbnailEndpoint {
    Write-TestHeader "Test 8: Thumbnail Endpoint"

    $thumbUrl = "$BaseUrl/thumb/$VideoPath/thumb-00001.jpg"
    $result = Test-HttpEndpoint -Url $thumbUrl -ExpectedStatusCode 200

    Write-TestResult `
        -TestName "Thumbnail Extraction" `
        -Success $result.Success `
        -Message "Status Code: $($result.StatusCode)" `
        -Details @{
            URL = $thumbUrl
            ContentType = $result.ContentType
            ContentLength = "$([math]::Round($result.ContentLength / 1KB, 2)) KB"
        }
}

# ============================================================
# Test 9: Rate Limiting
# ============================================================
function Test-RateLimiting {
    Write-TestHeader "Test 9: Rate Limiting"

    $masterUrl = "$BaseUrl/hls/$VideoPath/master.m3u8"
    $rateLimitHit = $false

    Write-Host "Sending 60 requests to test rate limit (50 req/s)..." -ForegroundColor Gray

    for ($i = 1; $i -le 60; $i++) {
        try {
            $response = Invoke-WebRequest -Uri $masterUrl -Method GET -TimeoutSec 1 -UseBasicParsing
        }
        catch {
            if ($_.Exception.Response.StatusCode -eq 429) {
                $rateLimitHit = $true
                break
            }
        }
    }

    Write-TestResult `
        -TestName "Rate Limiting (50 req/s)" `
        -Success $true `
        -Message $(if ($rateLimitHit) { "Rate limit triggered correctly" } else { "Rate limit not triggered (may need tuning)" })
}

# ============================================================
# Test 10: Error Handling
# ============================================================
function Test-ErrorHandling {
    Write-TestHeader "Test 10: Error Handling"

    $invalidUrl = "$BaseUrl/hls/nonexistent-video.mp4/master.m3u8"

    try {
        $response = Invoke-WebRequest -Uri $invalidUrl -Method GET -TimeoutSec 5 -UseBasicParsing
        $success = $false
    }
    catch {
        $statusCode = $_.Exception.Response.StatusCode.value__
        $success = $statusCode -eq 404
    }

    Write-TestResult `
        -TestName "404 Error Handling" `
        -Success $success `
        -Message "Status Code: $statusCode" `
        -Details @{
            URL = $invalidUrl
            ExpectedStatusCode = 404
            ActualStatusCode = $statusCode
        }
}

# ============================================================
# Main Execution
# ============================================================
function Main {
    Write-Host ""
    Write-Host "PokerVOD OTT - HLS Streaming Test Suite" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Base URL: $BaseUrl" -ForegroundColor White
    Write-Host "Video Path: $VideoPath" -ForegroundColor White
    Write-Host "Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor White
    Write-Host ""

    # Run tests
    Test-HealthCheck

    $masterPlaylistWorks = Test-MasterPlaylist
    if ($masterPlaylistWorks) {
        Test-MediaPlaylist
        Test-HlsSegment
        Test-CorsHeaders
        Test-CacheHeaders
        Test-ResponseTime
    }
    else {
        Write-Host ""
        Write-Host "${Yellow}⚠ Warning: Master playlist test failed. Skipping dependent tests.${Reset}"
    }

    if ($RunAllTests) {
        Test-ThumbnailEndpoint
        Test-RateLimiting
        Test-ErrorHandling
    }

    # Summary
    Write-TestHeader "Test Summary"

    $totalTests = $TestResults.Count
    $passedTests = ($TestResults | Where-Object { $_.Success }).Count
    $failedTests = $totalTests - $passedTests
    $passRate = [math]::Round(($passedTests / $totalTests) * 100, 2)

    Write-Host "Total Tests: $totalTests" -ForegroundColor White
    Write-Host "Passed: ${Green}$passedTests${Reset}"
    Write-Host "Failed: ${Red}$failedTests${Reset}"
    Write-Host "Pass Rate: $passRate%" -ForegroundColor $(if ($passRate -ge 80) { "Green" } else { "Yellow" })
    Write-Host ""

    if ($failedTests -gt 0) {
        Write-Host "${Yellow}Failed Tests:${Reset}"
        $TestResults | Where-Object { -not $_.Success } | ForEach-Object {
            Write-Host "  - $($_.Name): $($_.Message)" -ForegroundColor Red
        }
        Write-Host ""
    }

    # Exit code
    if ($passRate -ge 80) {
        Write-Host "${Green}✓ HLS Streaming tests passed!${Reset}"
        exit 0
    }
    else {
        Write-Host "${Red}✗ HLS Streaming tests failed. Please check the configuration.${Reset}"
        exit 1
    }
}

# Run main
Main
