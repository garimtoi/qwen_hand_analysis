"""
FastAPI 서버 시작 스크립트

Usage:
    python scripts/start_api_server.py
"""

import os
import sys
from pathlib import Path

# 프로젝트 루트를 PYTHONPATH에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 환경 변수 확인
if not os.getenv("GEMINI_API_KEY"):
    print("[WARNING] GEMINI_API_KEY not set")
    print("Please set it in .env file or environment")
    print()

if __name__ == "__main__":
    import uvicorn

    print("=" * 60)
    print("Starting Poker Video Analysis API Server")
    print("=" * 60)
    print()
    print("[*] Server URL: http://localhost:8000")
    print("[*] API Docs: http://localhost:8000/docs")
    print("[*] WebSocket: ws://localhost:8000/ws/progress/{job_id}")
    print()
    print("Press Ctrl+C to stop")
    print("=" * 60)
    print()

    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
