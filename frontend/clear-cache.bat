@echo off
REM Frontend Cache Clear Script
REM Resolves React Router warnings and routing issues

echo ========================================
echo Frontend Cache Clear Script
echo ========================================
echo.

echo [1/4] Clearing Next.js build cache...
if exist .next (
    rmdir /s /q .next
    echo       [OK] .next folder deleted
) else (
    echo       [SKIP] .next folder not found
)

echo.
echo [2/4] Clearing node_modules cache (optional)...
echo       Press Ctrl+C to skip, or wait 5 seconds to continue...
timeout /t 5 /nobreak >nul 2>&1
if exist node_modules (
    echo       Deleting node_modules...
    rmdir /s /q node_modules
    echo       [OK] node_modules deleted
    echo       Running npm install...
    call npm install
    echo       [OK] Dependencies reinstalled
) else (
    echo       [SKIP] node_modules not found
)

echo.
echo [3/4] Checking for react-router-dom...
call npm ls react-router-dom >nul 2>&1
if %errorlevel% equ 0 (
    echo       [WARNING] react-router-dom found!
    echo       Run: npm uninstall react-router-dom
) else (
    echo       [OK] react-router-dom not installed
)

echo.
echo [4/4] Next steps:
echo       1. Close all browser tabs
echo       2. Clear browser cache (Ctrl+Shift+Delete)
echo       3. Run: npm run dev
echo       4. Visit: http://localhost:3000
echo.

echo ========================================
echo Cache Clear Complete!
echo ========================================
echo.
pause
