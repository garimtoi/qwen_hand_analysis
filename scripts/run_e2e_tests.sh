#!/bin/bash
# Quick Start Script for E2E Tests (Linux/Mac)
#
# This script helps you run E2E tests easily
#

echo "========================================"
echo "Poker Video Analysis - E2E Test Runner"
echo "========================================"
echo ""

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "[!] Dependencies not installed"
    echo "[*] Installing dependencies..."
    npm install
    echo ""
fi

# Check if Playwright browsers installed
if [ ! -d "node_modules/.playwright" ]; then
    echo "[!] Playwright browsers not installed"
    echo "[*] Installing Chromium browser..."
    npx playwright install chromium
    echo ""
fi

# Menu
echo "Choose test execution mode:"
echo ""
echo "1. Run all E2E tests (auto-start backend)"
echo "2. Run health check only"
echo "3. Run upload tests only"
echo "4. Run WebSocket tests only"
echo "5. Run status polling tests only"
echo "6. Run hand results tests only"
echo "7. Run Firestore tests (requires ENABLE_FIRESTORE=true)"
echo "8. Open interactive UI mode"
echo "9. View last test report"
echo "0. Exit"
echo ""

read -p "Enter your choice (0-9): " choice

case $choice in
    1)
        echo ""
        echo "[*] Running all E2E tests..."
        npm run test:e2e
        ;;
    2)
        echo ""
        echo "[*] Running health check tests..."
        npx playwright test e2e/test_api_health.spec.ts
        ;;
    3)
        echo ""
        echo "[*] Running upload tests..."
        npx playwright test e2e/test_video_upload_success.spec.ts
        ;;
    4)
        echo ""
        echo "[*] Running WebSocket tests..."
        npx playwright test e2e/test_job_progress_websocket.spec.ts
        ;;
    5)
        echo ""
        echo "[*] Running status polling tests..."
        npx playwright test e2e/test_get_job_status.spec.ts
        ;;
    6)
        echo ""
        echo "[*] Running hand results tests..."
        npx playwright test e2e/test_retrieve_hand_results.spec.ts
        ;;
    7)
        echo ""
        echo "[*] Running Firestore persistence tests..."
        ENABLE_FIRESTORE=true npx playwright test e2e/test_firestore_persistence.spec.ts
        ;;
    8)
        echo ""
        echo "[*] Opening interactive UI mode..."
        npm run test:e2e:ui
        ;;
    9)
        echo ""
        echo "[*] Opening test report..."
        npm run test:report
        ;;
    0)
        echo ""
        echo "[*] Exiting..."
        exit 0
        ;;
    *)
        echo ""
        echo "[!] Invalid choice. Please run again."
        exit 1
        ;;
esac

echo ""
