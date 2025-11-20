@echo off
REM Quick Start Script for E2E Tests (Windows)
REM
REM This script helps you run E2E tests easily
REM

echo ========================================
echo Poker Video Analysis - E2E Test Runner
echo ========================================
echo.

REM Check if node_modules exists
if not exist "node_modules\" (
    echo [!] Dependencies not installed
    echo [*] Installing dependencies...
    call npm install
    echo.
)

REM Check if Playwright browsers installed
if not exist "node_modules\.playwright\" (
    echo [!] Playwright browsers not installed
    echo [*] Installing Chromium browser...
    call npx playwright install chromium
    echo.
)

REM Menu
echo Choose test execution mode:
echo.
echo 1. Run all E2E tests (auto-start backend)
echo 2. Run health check only
echo 3. Run upload tests only
echo 4. Run WebSocket tests only
echo 5. Run status polling tests only
echo 6. Run hand results tests only
echo 7. Run Firestore tests (requires ENABLE_FIRESTORE=true)
echo 8. Open interactive UI mode
echo 9. View last test report
echo 0. Exit
echo.

set /p choice="Enter your choice (0-9): "

if "%choice%"=="1" (
    echo.
    echo [*] Running all E2E tests...
    call npm run test:e2e
    goto :end
)

if "%choice%"=="2" (
    echo.
    echo [*] Running health check tests...
    call npx playwright test e2e/test_api_health.spec.ts
    goto :end
)

if "%choice%"=="3" (
    echo.
    echo [*] Running upload tests...
    call npx playwright test e2e/test_video_upload_success.spec.ts
    goto :end
)

if "%choice%"=="4" (
    echo.
    echo [*] Running WebSocket tests...
    call npx playwright test e2e/test_job_progress_websocket.spec.ts
    goto :end
)

if "%choice%"=="5" (
    echo.
    echo [*] Running status polling tests...
    call npx playwright test e2e/test_get_job_status.spec.ts
    goto :end
)

if "%choice%"=="6" (
    echo.
    echo [*] Running hand results tests...
    call npx playwright test e2e/test_retrieve_hand_results.spec.ts
    goto :end
)

if "%choice%"=="7" (
    echo.
    echo [*] Running Firestore persistence tests...
    set ENABLE_FIRESTORE=true
    call npx playwright test e2e/test_firestore_persistence.spec.ts
    goto :end
)

if "%choice%"=="8" (
    echo.
    echo [*] Opening interactive UI mode...
    call npm run test:e2e:ui
    goto :end
)

if "%choice%"=="9" (
    echo.
    echo [*] Opening test report...
    call npm run test:report
    goto :end
)

if "%choice%"=="0" (
    echo.
    echo [*] Exiting...
    goto :end
)

echo.
echo [!] Invalid choice. Please run again.
goto :end

:end
echo.
pause
