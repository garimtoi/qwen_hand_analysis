# PokerVOD OTT - Backend API Dockerfile
# Single-stage build for simplicity and reliability

ARG PYTHON_VERSION=3.11

FROM python:${PYTHON_VERSION}-slim

WORKDIR /app

# 시스템 의존성 설치 (빌드 도구 + 런타임)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Python 의존성 설치
COPY requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 비root 사용자 생성 (보안)
RUN groupadd -r pokervod && useradd -r -g pokervod pokervod

# 애플리케이션 코드 복사
COPY backend/ ./backend/
COPY scripts/ ./scripts/

# 로그 디렉터리 생성
RUN mkdir -p /app/logs && chown -R pokervod:pokervod /app/logs

# 권한 설정
RUN chown -R pokervod:pokervod /app

# 비root 사용자로 전환
USER pokervod

# 헬스체크 (5000 포트)
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# 포트 노출 (5000번대)
EXPOSE 5000

# 환경변수
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

# 시작 명령 (Gunicorn with Uvicorn workers - 5000 포트)
CMD ["gunicorn", \
     "backend.api.main:app", \
     "--bind", "0.0.0.0:5000", \
     "--workers", "4", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--access-logfile", "/app/logs/access.log", \
     "--error-logfile", "/app/logs/error.log", \
     "--log-level", "info", \
     "--timeout", "300", \
     "--keep-alive", "5"]
