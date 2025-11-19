"""
Phase 5 Import Test

모든 Phase 5 모듈이 정상적으로 import되는지 확인
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

print("=== Phase 5 Import Test ===\n")

test_results = []

# Test 1: Main app
try:
    from backend.api.main import app
    test_results.append(("backend.api.main.app", True, None))
    print("[OK] backend.api.main.app")
except Exception as e:
    test_results.append(("backend.api.main.app", False, str(e)))
    print(f"[FAIL] backend.api.main.app: {e}")

# Test 2: WebSocket components
try:
    from backend.api.websockets.connection_manager import ConnectionManager, get_connection_manager
    test_results.append(("backend.api.websockets.connection_manager", True, None))
    print("[OK] backend.api.websockets.connection_manager")
except Exception as e:
    test_results.append(("backend.api.websockets.connection_manager", False, str(e)))
    print(f"[FAIL] backend.api.websockets.connection_manager: {e}")

try:
    from backend.api.websockets.progress import router as ws_router
    test_results.append(("backend.api.websockets.progress", True, None))
    print("[OK] backend.api.websockets.progress")
except Exception as e:
    test_results.append(("backend.api.websockets.progress", False, str(e)))
    print(f"[FAIL] backend.api.websockets.progress: {e}")

# Test 3: Services
try:
    from backend.api.services.job_service import JobService, get_job_service
    test_results.append(("backend.api.services.job_service", True, None))
    print("[OK] backend.api.services.job_service")
except Exception as e:
    test_results.append(("backend.api.services.job_service", False, str(e)))
    print(f"[FAIL] backend.api.services.job_service: {e}")

try:
    from backend.api.services.gemini_service import GeminiService, get_gemini_service
    test_results.append(("backend.api.services.gemini_service", True, None))
    print("[OK] backend.api.services.gemini_service")
except Exception as e:
    test_results.append(("backend.api.services.gemini_service", False, str(e)))
    print(f"[FAIL] backend.api.services.gemini_service: {e}")

# Test 4: Routes
try:
    from backend.api.routes.analyze import router as analyze_router
    test_results.append(("backend.api.routes.analyze", True, None))
    print("[OK] backend.api.routes.analyze")
except Exception as e:
    test_results.append(("backend.api.routes.analyze", False, str(e)))
    print(f"[FAIL] backend.api.routes.analyze: {e}")

try:
    from backend.api.routes.hands import router as hands_router
    test_results.append(("backend.api.routes.hands", True, None))
    print("[OK] backend.api.routes.hands")
except Exception as e:
    test_results.append(("backend.api.routes.hands", False, str(e)))
    print(f"[FAIL] backend.api.routes.hands: {e}")

# Test 5: Schemas
try:
    from backend.api.schemas import (
        AnalyzeVideoRequest,
        AnalyzeVideoResponse,
        JobStatusResponse,
        ProgressMessage,
        ErrorResponse
    )
    test_results.append(("backend.api.schemas", True, None))
    print("[OK] backend.api.schemas")
except Exception as e:
    test_results.append(("backend.api.schemas", False, str(e)))
    print(f"[FAIL] backend.api.schemas: {e}")

# Summary
print("\n=== Test Summary ===")
passed = sum(1 for _, success, _ in test_results if success)
failed = sum(1 for _, success, _ in test_results if not success)
total = len(test_results)

print(f"Total: {total}")
print(f"Passed: {passed}")
print(f"Failed: {failed}")

if failed > 0:
    print("\n=== Failed Tests ===")
    for module, success, error in test_results:
        if not success:
            print(f"- {module}: {error}")
    sys.exit(1)
else:
    print("\n[SUCCESS] All imports successful!")
    sys.exit(0)
