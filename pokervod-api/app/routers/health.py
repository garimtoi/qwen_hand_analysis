"""Health check endpoints"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import time
from datetime import datetime

from app.database import get_db

router = APIRouter()


@router.get("/health")
async def health_check():
    """Basic health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "pokervod-api"
    }


@router.get("/health/detailed")
async def detailed_health_check(db: AsyncSession = Depends(get_db)):
    """Detailed health check with database connection"""
    start_time = time.time()

    # Check database connection
    db_status = "unknown"
    db_latency = None

    try:
        db_start = time.time()
        await db.execute(text("SELECT 1"))
        db_latency = round((time.time() - db_start) * 1000, 2)
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    elapsed_time = round((time.time() - start_time) * 1000, 2)

    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "pokervod-api",
        "checks": {
            "database": {
                "status": db_status,
                "latency_ms": db_latency
            }
        },
        "response_time_ms": elapsed_time
    }
