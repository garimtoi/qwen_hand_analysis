#!/bin/bash
# Frontend Cache Clear Script
# Resolves React Router warnings and routing issues

echo "========================================"
echo "Frontend Cache Clear Script"
echo "========================================"
echo ""

echo "[1/4] Clearing Next.js build cache..."
if [ -d ".next" ]; then
    rm -rf .next
    echo "      [OK] .next folder deleted"
else
    echo "      [SKIP] .next folder not found"
fi

echo ""
echo "[2/4] Clearing node_modules cache (optional)..."
echo "      Press Ctrl+C to skip, or wait 5 seconds to continue..."
sleep 5
if [ -d "node_modules" ]; then
    echo "      Deleting node_modules..."
    rm -rf node_modules
    echo "      [OK] node_modules deleted"
    echo "      Running npm install..."
    npm install
    echo "      [OK] Dependencies reinstalled"
else
    echo "      [SKIP] node_modules not found"
fi

echo ""
echo "[3/4] Checking for react-router-dom..."
if npm ls react-router-dom >/dev/null 2>&1; then
    echo "      [WARNING] react-router-dom found!"
    echo "      Run: npm uninstall react-router-dom"
else
    echo "      [OK] react-router-dom not installed"
fi

echo ""
echo "[4/4] Next steps:"
echo "      1. Close all browser tabs"
echo "      2. Clear browser cache (Ctrl+Shift+Delete)"
echo "      3. Run: npm run dev"
echo "      4. Visit: http://localhost:3000"
echo ""

echo "========================================"
echo "Cache Clear Complete!"
echo "========================================"
echo ""
