#!/bin/bash
#
# Phase 1.5 Validation Script
# Validates Firestore Dual-write Pattern Implementation
#
# Usage: bash scripts/validate-phase-1.5.sh
#
# Exit codes:
#   0 - All validations passed
#   1 - Validation failures detected
#   2 - Firestore not enabled or connection error
#   3 - Script execution error

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "====================================="
echo "Phase 1.5 Validation: Firestore Dual-write"
echo "====================================="
echo ""

# Color codes for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if .env file exists
if [ ! -f "$PROJECT_ROOT/.env" ]; then
    echo -e "${RED}ERROR: .env file not found${NC}"
    echo "Please create .env file with ENABLE_FIRESTORE and FIREBASE_CREDENTIALS_PATH"
    exit 3
fi

# Source environment variables
set -a
source "$PROJECT_ROOT/.env"
set +a

# Check if Firestore is enabled
if [ "${ENABLE_FIRESTORE}" != "true" ]; then
    echo -e "${YELLOW}WARNING: ENABLE_FIRESTORE is not set to 'true'${NC}"
    echo "Skipping Firestore validation (in-memory mode only)"
    echo ""
    echo "To enable Firestore validation:"
    echo "1. Set ENABLE_FIRESTORE=true in .env"
    echo "2. Set FIREBASE_CREDENTIALS_PATH in .env"
    echo ""
    exit 2
fi

# Check if credentials file exists
if [ -z "${FIREBASE_CREDENTIALS_PATH}" ]; then
    echo -e "${RED}ERROR: FIREBASE_CREDENTIALS_PATH not set${NC}"
    exit 3
fi

if [ ! -f "${FIREBASE_CREDENTIALS_PATH}" ]; then
    echo -e "${RED}ERROR: Firebase credentials file not found: ${FIREBASE_CREDENTIALS_PATH}${NC}"
    exit 3
fi

echo -e "${GREEN}✓${NC} Firestore enabled"
echo -e "${GREEN}✓${NC} Credentials file found: ${FIREBASE_CREDENTIALS_PATH}"
echo ""

# Check if Python is available
if ! command -v python &> /dev/null; then
    echo -e "${RED}ERROR: Python not found${NC}"
    echo "Please install Python 3.8+ to run validation script"
    exit 3
fi

# Check if required Python packages are installed
echo "Checking Python dependencies..."
python -c "import firebase_admin" 2>/dev/null || {
    echo -e "${RED}ERROR: firebase-admin package not installed${NC}"
    echo "Run: pip install firebase-admin"
    exit 3
}

python -c "import pydantic" 2>/dev/null || {
    echo -e "${RED}ERROR: pydantic package not installed${NC}"
    echo "Run: pip install pydantic"
    exit 3
}

echo -e "${GREEN}✓${NC} Python dependencies installed"
echo ""

# Run validation script
echo "Running Firestore consistency validation..."
echo ""

cd "$PROJECT_ROOT"

if python scripts/validate_firestore_consistency.py --all; then
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}Phase 1.5 Validation: PASSED ✓${NC}"
    echo -e "${GREEN}========================================${NC}"
    exit 0
else
    EXIT_CODE=$?
    echo ""

    if [ $EXIT_CODE -eq 2 ]; then
        echo -e "${YELLOW}========================================${NC}"
        echo -e "${YELLOW}Phase 1.5 Validation: SKIPPED${NC}"
        echo -e "${YELLOW}========================================${NC}"
        echo "Firestore is not properly configured"
    else
        echo -e "${RED}========================================${NC}"
        echo -e "${RED}Phase 1.5 Validation: FAILED ✗${NC}"
        echo -e "${RED}========================================${NC}"
        echo "Data consistency issues detected"
        echo ""
        echo "To debug:"
        echo "1. Check validation report above"
        echo "2. Run: python scripts/validate_firestore_consistency.py --all --output report.json"
        echo "3. Review Firestore data in Firebase Console"
    fi

    exit $EXIT_CODE
fi
