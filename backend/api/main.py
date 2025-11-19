"""
FastAPI 메인 애플리케이션

포커 영상 분석 API 서버
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

load_dotenv()

# Import routes
from backend.api.routes import analyze, hands
from backend.api.websockets import progress

# Lifespan context manager for startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    애플리케이션 시작/종료 이벤트 관리
    """
    # Startup
    print("[*] Starting Poker Video Analysis API...")
    gemini_key_status = "Set" if os.getenv('GEMINI_API_KEY') else "Not Set"
    print(f"[*] Gemini API Key: {gemini_key_status}")
    print(f"[*] GCP Project: {os.getenv('GCP_PROJECT_ID', 'Not Set')}")

    yield

    # Shutdown
    print("[*] Shutting down Poker Video Analysis API...")


# Create FastAPI app
app = FastAPI(
    title="Poker Video Analysis API",
    description="AI-powered poker tournament video analysis using Gemini 2.5 Flash",
    version="0.2.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Root endpoint
@app.get("/")
async def root():
    """
    API 루트 엔드포인트
    """
    return {
        "service": "Poker Video Analysis API",
        "version": "0.2.0",
        "status": "running",
        "endpoints": {
            "docs": "/docs",
            "analyze": "POST /api/analyze",
            "jobs": "GET /api/jobs/{job_id}",
            "hands": "GET /api/hands/{video_id}",
            "websocket": "WS /ws/progress/{job_id}"
        }
    }

# Health check
@app.get("/health")
async def health():
    """
    헬스 체크 엔드포인트
    """
    return {
        "status": "healthy",
        "gemini_api": "configured" if os.getenv("GEMINI_API_KEY") else "not_configured"
    }

# Include routers
app.include_router(analyze.router, prefix="/api", tags=["Analysis"])
app.include_router(hands.router, prefix="/api", tags=["Hands"])
app.include_router(progress.router, prefix="/ws", tags=["WebSocket"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
