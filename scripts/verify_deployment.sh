#!/bin/bash
# Deployment verification script
# Validates Docker configuration before deployment

set -e

echo "==================================="
echo "Deployment Configuration Validator"
echo "==================================="

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Validation counters
PASSED=0
FAILED=0

# Function to check file exists
check_file() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}✓${NC} $1 exists"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}✗${NC} $1 missing"
        ((FAILED++))
        return 1
    fi
}

# Function to check required content in file
check_content() {
    if grep -q "$2" "$1"; then
        echo -e "${GREEN}✓${NC} $1 contains '$2'"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}✗${NC} $1 missing '$2'"
        ((FAILED++))
        return 1
    fi
}

echo ""
echo "1. Checking Docker files..."
echo "----------------------------"
check_file "Dockerfile"
check_file "docker-compose.yml"
check_file "docker-compose.prod.yml"
check_file ".dockerignore"

echo ""
echo "2. Checking Dockerfile configuration..."
echo "---------------------------------------"
check_content "Dockerfile" "FROM python:3.12-slim"
check_content "Dockerfile" "USER appuser"
check_content "Dockerfile" "HEALTHCHECK"
check_content "Dockerfile" "EXPOSE 8000"

echo ""
echo "3. Checking docker-compose.yml..."
echo "---------------------------------"
check_content "docker-compose.yml" "GEMINI_API_KEY"
check_content "docker-compose.yml" "healthcheck:"
check_content "docker-compose.yml" "8000:8000"

echo ""
echo "4. Checking CI/CD pipeline..."
echo "-----------------------------"
check_file ".github/workflows/deploy.yml"
if [ -f ".github/workflows/deploy.yml" ]; then
    check_content ".github/workflows/deploy.yml" "pytest"
    check_content ".github/workflows/deploy.yml" "docker/build-push-action"
fi

echo ""
echo "5. Checking nginx configuration..."
echo "----------------------------------"
check_file "nginx.conf"
if [ -f "nginx.conf" ]; then
    check_content "nginx.conf" "upstream backend"
    check_content "nginx.conf" "proxy_pass"
    check_content "nginx.conf" "client_max_body_size"
fi

echo ""
echo "6. Checking documentation..."
echo "---------------------------"
check_file "docs/DEPLOYMENT.md"
check_file ".env.example"

echo ""
echo "7. Checking .dockerignore..."
echo "---------------------------"
if [ -f ".dockerignore" ]; then
    check_content ".dockerignore" "__pycache__"
    check_content ".dockerignore" ".env"
    check_content ".dockerignore" "node_modules"
fi

echo ""
echo "8. Checking security..."
echo "----------------------"
# Check that secrets are not in Dockerfile
if [ -f "Dockerfile" ]; then
    if grep -qi "api_key.*=" "Dockerfile"; then
        echo -e "${RED}✗${NC} Found potential hardcoded API key in Dockerfile"
        ((FAILED++))
    else
        echo -e "${GREEN}✓${NC} No hardcoded secrets in Dockerfile"
        ((PASSED++))
    fi
fi

# Check .env is in .gitignore
if [ -f ".gitignore" ]; then
    if grep -q "^.env$" ".gitignore"; then
        echo -e "${GREEN}✓${NC} .env is in .gitignore"
        ((PASSED++))
    else
        echo -e "${YELLOW}⚠${NC}  .env should be in .gitignore"
        ((FAILED++))
    fi
fi

echo ""
echo "==================================="
echo "Validation Summary"
echo "==================================="
echo -e "${GREEN}Passed:${NC} $PASSED"
echo -e "${RED}Failed:${NC} $FAILED"

if [ $FAILED -eq 0 ]; then
    echo -e "\n${GREEN}✓ All validations passed! Ready for deployment.${NC}"
    exit 0
else
    echo -e "\n${RED}✗ Some validations failed. Please fix issues before deploying.${NC}"
    exit 1
fi
