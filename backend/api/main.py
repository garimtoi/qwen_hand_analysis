"""
FastAPI 메인 애플리케이션

포커 영상 분석 API 서버
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Import routes
from backend.api.routes import analyze, hands, videos, firestore, queue, ott, streaming
from backend.api.websockets import progress
from backend.api.database import init_db, close_db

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

    # Initialize OTT database
    try:
        await init_db()
        print("[*] OTT Database initialized")
    except Exception as e:
        print(f"[!] OTT Database initialization failed: {e}")

    yield

    # Shutdown
    print("[*] Shutting down Poker Video Analysis API...")
    await close_db()


# Create FastAPI app
app = FastAPI(
    title="Poker Video Analysis API",
    description="AI-powered poker tournament video analysis using Gemini 2.5 Flash + GCS Video Management (PRD-0002)",
    version="0.4.0",  # OTT Platform Integration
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

# Static files
STATIC_DIR = Path(__file__).parent.parent.parent / "frontend" / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Root endpoint - serve web UI
@app.get("/")
async def root():
    """
    웹 UI 제공
    """
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    else:
        # Fallback to JSON response if UI not found
        return {
            "service": "Poker Video Analysis API",
            "version": "0.4.0",
            "status": "running",
            "endpoints": {
                "web_ui": "/",
                "docs": "/docs",
                "videos_gcs": "GET /api/videos/gcs",
                "analyze": "POST /api/analyze",
                "batch_analyze": "POST /api/analyze/batch",
                "jobs": "GET /api/jobs/{job_id}",
                "hands": "GET /api/hands/{video_id}",
                "websocket": "WS /ws/progress/{job_id}",
                "ott_catalogs": "GET /ott/catalogs",
                "ott_highlights": "GET /ott/highlights",
                "ott_players": "GET /ott/players"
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
app.include_router(videos.router, prefix="/api", tags=["Videos"])
app.include_router(firestore.router, prefix="/api", tags=["Firestore"])
app.include_router(queue.router, tags=["Queue"])  # PRD-0002: GCS Video Management
app.include_router(progress.router, prefix="/ws", tags=["WebSocket"])
app.include_router(ott.router, tags=["OTT"])  # OTT Platform APIs
app.include_router(streaming.router, tags=["Streaming"])  # HLS Streaming APIs


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=5000,
        reload=True
    )
