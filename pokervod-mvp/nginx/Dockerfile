# PokerVOD Nginx Custom Dockerfile (Optional)
# 기본적으로 kaltura/nginx-vod-module 이미지를 사용하지만,
# 커스텀 빌드가 필요한 경우 이 파일을 사용할 수 있습니다.

FROM kaltura/nginx-vod-module:latest

# 메타데이터
LABEL maintainer="PokerVOD Team"
LABEL version="1.0.0"
LABEL description="Custom Nginx with VOD Module for PokerVOD MVP"

# 타임존 설정
ENV TZ=Asia/Seoul
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# nginx 사용자 권한 (NAS 파일 읽기용)
RUN usermod -u 1000 nginx && groupmod -g 1000 nginx

# 캐시 디렉토리 생성 및 권한 설정
RUN mkdir -p /var/cache/nginx/hls /var/cache/nginx/general && \
    chown -R nginx:nginx /var/cache/nginx

# 설정 파일 복사 (docker-compose.yml의 volumes로 덮어쓰기 가능)
COPY nginx.conf /etc/nginx/nginx.conf
COPY vod.conf /etc/nginx/conf.d/vod.conf

# 헬스체크
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost/health || exit 1

# 포트 노출
EXPOSE 80 443

# nginx 실행 (포그라운드)
CMD ["nginx", "-g", "daemon off;"]
