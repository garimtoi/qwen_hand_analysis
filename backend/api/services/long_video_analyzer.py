"""
LongVideoAnalyzer - 10시간+ 영상 분석 모듈 (REST API + videoMetadata 기반)

Gemini API의 90분 제한을 우회하여 긴 영상을 분석합니다.

핵심 전략:
- GCS 영상: REST API의 videoMetadata.startOffset/endOffset으로 **다운로드 없이** 청크 분석
- 로컬 영상: FFmpeg로 청킹 후 genai SDK로 분석

Usage:
    from backend.api.services.long_video_analyzer import analyze_long_video

    # GCS 영상 - 다운로드 없이 직접 분석!
    hands = await analyze_long_video(
        "gs://bucket/10hour_tournament.mp4",
        tournament_id="WSOP2025",
        day=1,
        table=1
    )

Note:
    - GCS 영상: Vertex AI REST API 사용 (videoMetadata로 시간 범위 지정)
    - 로컬 영상: genai SDK 사용 (FFmpeg 청킹 필요)
"""

import os
import time
import asyncio
import subprocess
import shutil
import json
from pathlib import Path
from typing import List, Optional, Callable
from dataclasses import dataclass
import logging
import requests

from google.auth import default
from google.auth.transport.requests import Request

from backend.models.schemas import Hand
from backend.prompts.master_prompt import get_prompt
from backend.parsers.json_parser import parse_json_response

logger = logging.getLogger(__name__)


class VideoRangeExceededError(Exception):
    """영상 범위 초과 오류 (400 INVALID_ARGUMENT)"""
    pass


@dataclass
class ChunkInfo:
    """청크 메타데이터"""
    index: int
    start_sec: float
    end_sec: float
    file_path: Optional[str] = None  # 로컬 청크 파일 경로 (로컬 영상 전용)

    @property
    def duration(self) -> float:
        return self.end_sec - self.start_sec

    def __repr__(self) -> str:
        return f"Chunk({self.index}: {self.start_sec:.0f}s ~ {self.end_sec:.0f}s)"


class LongVideoAnalyzer:
    """
    10시간+ 영상 분석기 (REST API + videoMetadata)

    GCS 영상: REST API videoMetadata.startOffset/endOffset 사용 - **다운로드 없이** 청크 분석
    로컬 영상: genai SDK 사용 - FFmpeg 청킹 후 업로드

    Args:
        chunk_minutes: 각 청크의 길이 (분), 기본 30분
        overlap_seconds: 청크 간 오버랩 (초), 기본 120초 (2분)
        temp_dir: 임시 청크 저장 디렉토리 (로컬 영상 전용)
        chunk_delay_seconds: 청크 간 대기 시간 (초), Rate Limit 방지용, 기본 5초
        max_retries: API 호출 실패 시 최대 재시도 횟수, 기본 3회

    Usage:
        analyzer = LongVideoAnalyzer(chunk_minutes=30, overlap_seconds=120)
        hands = await analyzer.analyze(
            "gs://bucket/10hour_video.mp4",
            tournament_id="WSOP2025",
            day=1,
            table=1
        )
    """

    # 청크 최대 길이 (45분 - 오디오 포함 영상 기준)
    MAX_CHUNK_DURATION = 45 * 60

    def __init__(
        self,
        chunk_minutes: int = 30,
        overlap_seconds: int = 120,
        temp_dir: str = "./temp_chunks",
        chunk_delay_seconds: int = 5,
        max_retries: int = 3
    ):
        self.chunk_duration = chunk_minutes * 60
        self.overlap = overlap_seconds
        self.temp_dir = Path(temp_dir)
        self.chunk_delay = chunk_delay_seconds
        self.max_retries = max_retries
        self._credentials = None
        self._token_expiry = 0

    def _check_ffmpeg(self) -> bool:
        """FFmpeg 설치 확인"""
        return shutil.which("ffmpeg") is not None

    def _get_access_token(self) -> str:
        """Google Cloud 액세스 토큰 획득 (캐싱)"""
        current_time = time.time()

        # 토큰이 없거나 만료 5분 전이면 갱신
        if self._credentials is None or current_time > self._token_expiry - 300:
            self._credentials, _ = default(
                scopes=["https://www.googleapis.com/auth/cloud-platform"]
            )
            self._credentials.refresh(Request())
            # 토큰 만료 시간 (보통 1시간)
            self._token_expiry = current_time + 3600

        return self._credentials.token

    async def analyze(
        self,
        video_path: str,
        tournament_id: str,
        day: int,
        table: int,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        **kwargs
    ) -> List[Hand]:
        """
        긴 영상 분석 메인 메서드

        Args:
            video_path: GCS URI (gs://...) 또는 로컬 경로
            tournament_id: 토너먼트 ID
            day: 대회 일차
            table: 테이블 번호
            progress_callback: 진행 상황 콜백 (current_chunk, total_chunks, message)
            **kwargs: 추가 옵션

        Returns:
            List[Hand]: 중복 제거 및 병합된 핸드 목록
        """
        is_gcs = video_path.startswith("gs://")

        if is_gcs:
            return await self._analyze_gcs_video(
                video_path, tournament_id, day, table, progress_callback, **kwargs
            )
        else:
            return await self._analyze_local_video(
                video_path, tournament_id, day, table, progress_callback, **kwargs
            )

    async def _analyze_gcs_video(
        self,
        gcs_uri: str,
        tournament_id: str,
        day: int,
        table: int,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        **kwargs
    ) -> List[Hand]:
        """
        GCS 영상 분석 (REST API + videoMetadata - 다운로드 없음!)

        videoMetadata.startOffset/endOffset을 사용하여 GCS 영상의 특정 시간 범위만 분석합니다.
        전체 영상을 다운로드하지 않고 서버 사이드에서 청킹됩니다.
        """
        logger.info(f"[1/6] GCS 영상 분석 시작 (다운로드 없음): {gcs_uri}")

        # 영상 길이 확인
        total_duration = await self._get_gcs_video_duration(gcs_uri)
        hours = total_duration / 3600
        logger.info(f"[2/6] 영상 길이: {hours:.1f}시간 ({total_duration:.0f}초)")

        # 청크 생성 (실제 파일 없이 시간 범위만)
        chunks = self._create_time_range_chunks(total_duration)
        logger.info(f"[3/6] {len(chunks)}개 청크 생성 (시간 범위만, 파일 없음)")

        # 각 청크를 REST API로 분석
        logger.info(f"[4/6] REST API로 청크 분석 시작 (청크 간 {self.chunk_delay}초 딜레이)")
        all_hands = []
        is_last_chunk = False
        actual_chunks_processed = 0

        for i, chunk in enumerate(chunks):
            is_last_chunk = (i == len(chunks) - 1)

            # Rate Limit 방지: 청크 간 딜레이 (첫 번째 청크 제외)
            if i > 0 and self.chunk_delay > 0:
                logger.debug(f"    ⏳ Rate limit 방지: {self.chunk_delay}초 대기...")
                await asyncio.sleep(self.chunk_delay)

            if progress_callback:
                progress_callback(
                    chunk.index + 1,
                    len(chunks),
                    f"청크 {chunk.index + 1}/{len(chunks)} 분석 중..."
                )

            logger.info(f"    └─ 청크 {chunk.index + 1}/{len(chunks)} 분석 중... ({chunk})")

            try:
                # 재시도 로직이 포함된 메서드 사용
                hands = await self._analyze_chunk_with_retry(
                    gcs_uri, chunk, tournament_id, day, table, **kwargs
                )

                # 절대 타임스탬프로 변환 (청크 시작 시간 + 상대 시간)
                for hand in hands:
                    self._apply_timestamp_offset(hand, chunk.start_sec)

                # 오버랩 구간 핸드 필터링
                filtered_hands = self._filter_overlap_hands(
                    hands, chunk, is_last_chunk
                )

                all_hands.extend(filtered_hands)
                actual_chunks_processed += 1
                logger.info(f"        → {len(hands)}개 검출, {len(filtered_hands)}개 유효 (오버랩 필터링)")

            except VideoRangeExceededError:
                # 영상 범위 초과 - 분석 조기 종료
                logger.info(f"    🛑 영상 끝 감지 - 청크 {chunk.index + 1}부터 분석 종료")
                logger.info(f"       (실제 영상 길이: ~{chunk.start_sec / 3600:.1f}시간)")
                break

            except Exception as e:
                logger.error(f"        → 청크 {chunk.index + 1} 분석 실패: {e}")
                continue

        logger.info(f"    ✅ 실제 처리된 청크: {actual_chunks_processed}/{len(chunks)}개")

        # 중복 제거 (오버랩 구간 경계에서 발생할 수 있는 중복)
        logger.info(f"[5/6] 중복 제거: {len(all_hands)}개 핸드")
        unique_hands = self._deduplicate_by_timestamp(all_hands)
        logger.info(f"[5/6] 중복 제거 완료: {len(all_hands)} → {len(unique_hands)}개")

        # 불완전 핸드 병합 (청크 경계에서 잘린 핸드)
        final_hands = self._merge_incomplete_hands(unique_hands)
        logger.info(f"[6/6] 병합 완료: {len(unique_hands)} → {len(final_hands)}개")

        # hand_number 재정렬
        for i, hand in enumerate(final_hands, start=1):
            hand.hand_number = i

        logger.info(f"[완료] 최종 핸드 수: {len(final_hands)}개 (다운로드 없이 분석 완료!)")

        return final_hands

    async def _analyze_chunk_with_retry(
        self,
        gcs_uri: str,
        chunk: ChunkInfo,
        tournament_id: str,
        day: int,
        table: int,
        **kwargs
    ) -> List[Hand]:
        """
        재시도 로직이 포함된 청크 분석

        - 429 (Rate Limit): 지수 백오프로 재시도 (60s, 120s, 240s)
        - 400 (Invalid Argument): 영상 범위 초과로 간주, 재시도 없이 빈 리스트 반환
        - 기타 오류: 짧은 대기 후 재시도 (5s, 10s, 15s)

        Returns:
            List[Hand]: 분석된 핸드 목록, 실패 시 빈 리스트

        Raises:
            VideoRangeExceededError: 400 오류 발생 시 (영상 범위 초과)
        """
        last_exception = None

        for attempt in range(1, self.max_retries + 1):
            try:
                return await self._analyze_gcs_chunk_rest_api(
                    gcs_uri, chunk, tournament_id, day, table, **kwargs
                )

            except RuntimeError as e:
                last_exception = e
                error_msg = str(e)

                # 400 오류: 영상 범위 초과 - 재시도 불필요
                if "400" in error_msg:
                    logger.info(f"        → 400 오류 감지 (영상 범위 초과 추정)")
                    raise VideoRangeExceededError(f"청크 {chunk.index + 1} 범위 초과") from e

                # 429 오류: Rate Limit - 지수 백오프
                if "429" in error_msg:
                    wait_time = 60 * (2 ** (attempt - 1))  # 60s, 120s, 240s
                    logger.warning(
                        f"        → Rate Limit (429) - {wait_time}초 대기 후 재시도 "
                        f"({attempt}/{self.max_retries})"
                    )
                    await asyncio.sleep(wait_time)
                    continue

                # 기타 오류: 짧은 대기 후 재시도
                wait_time = 5 * attempt  # 5s, 10s, 15s
                logger.warning(
                    f"        → 분석 실패 - {wait_time}초 후 재시도 "
                    f"({attempt}/{self.max_retries}): {error_msg[:100]}"
                )
                await asyncio.sleep(wait_time)

        # 모든 재시도 실패
        logger.error(f"        → 최대 재시도 횟수 초과 ({self.max_retries}회)")
        return []

    async def _analyze_gcs_chunk_rest_api(
        self,
        gcs_uri: str,
        chunk: ChunkInfo,
        tournament_id: str,
        day: int,
        table: int,
        **kwargs
    ) -> List[Hand]:
        """
        REST API로 GCS 영상의 특정 시간 범위 분석

        videoMetadata.startOffset/endOffset을 사용하여 청크 범위만 분석합니다.
        """
        project_id = os.getenv("GCP_PROJECT_ID")
        location = os.getenv("GCP_LOCATION", "us-central1")
        model_id = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")

        if not project_id:
            raise ValueError("GCP_PROJECT_ID not set in environment")

        # API 엔드포인트
        url = (
            f"https://{location}-aiplatform.googleapis.com/v1/"
            f"projects/{project_id}/locations/{location}/"
            f"publishers/google/models/{model_id}:generateContent"
        )

        # 프롬프트 생성
        prompt = get_prompt(
            version="v4",
            tournament_id=tournament_id,
            day=day,
            table_no=table
        )

        # 요청 페이로드 (videoMetadata로 시간 범위 지정)
        payload = {
            "contents": [{
                "role": "user",
                "parts": [
                    {
                        "fileData": {
                            "mimeType": "video/mp4",
                            "fileUri": gcs_uri
                        },
                        "videoMetadata": {
                            "startOffset": {
                                "seconds": int(chunk.start_sec),
                                "nanos": 0
                            },
                            "endOffset": {
                                "seconds": int(chunk.end_sec),
                                "nanos": 0
                            }
                        }
                    },
                    {"text": prompt}
                ]
            }],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 8192
            }
        }

        # 액세스 토큰
        token = self._get_access_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        # REST API 호출
        start_time = time.time()

        response = requests.post(url, json=payload, headers=headers, timeout=300)

        if response.status_code != 200:
            error_msg = response.text[:500] if response.text else "Unknown error"
            raise RuntimeError(f"REST API error {response.status_code}: {error_msg}")

        elapsed = time.time() - start_time
        logger.debug(f"        REST API 응답 ({elapsed:.1f}s)")

        # 응답 파싱
        result = response.json()

        # 텍스트 추출
        try:
            text = result["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as e:
            logger.warning(f"응답 파싱 실패: {e}")
            return []

        # JSON 파싱하여 Hand 객체로 변환
        video_id = f"{tournament_id}_day{day}_table{table}"
        hands = parse_json_response(text, video_id=video_id)

        return hands

    def _create_time_range_chunks(self, total_duration: float) -> List[ChunkInfo]:
        """시간 범위 청크 생성 (파일 없이 시간 정보만)"""
        chunks = []
        start = 0
        index = 0

        while start < total_duration:
            end = min(start + self.chunk_duration + self.overlap, total_duration)

            chunks.append(ChunkInfo(
                index=index,
                start_sec=start,
                end_sec=end,
                file_path=None  # GCS 분석은 파일 없음
            ))

            start += self.chunk_duration
            index += 1

        return chunks

    async def _get_gcs_video_duration(self, gcs_uri: str) -> float:
        """GCS 영상 길이 확인"""
        # FFprobe로 GCS URL 직접 확인
        http_url = gcs_uri.replace("gs://", "https://storage.googleapis.com/")

        try:
            cmd = [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                http_url
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

            if result.returncode == 0 and result.stdout.strip():
                return float(result.stdout.strip())

        except (subprocess.TimeoutExpired, Exception) as e:
            logger.warning(f"FFprobe GCS 조회 실패: {e}")

        # 실패 시 gsutil로 시도
        try:
            cmd = ["gsutil", "stat", gcs_uri]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

            # Content-Length로 대략적인 길이 추정 (비디오 비트레이트 가정)
            if result.returncode == 0:
                for line in result.stdout.split("\n"):
                    if "Content-Length:" in line:
                        size_bytes = int(line.split(":")[1].strip())
                        # 평균 비트레이트 5Mbps 가정
                        estimated_duration = (size_bytes * 8) / (5 * 1024 * 1024)
                        logger.warning(f"영상 길이 추정: {estimated_duration:.0f}초 (파일 크기 기반)")
                        return estimated_duration

        except Exception as e:
            logger.warning(f"gsutil stat 실패: {e}")

        # 최종 실패 시 기본값 (10시간)
        logger.warning("GCS 영상 길이 확인 실패 - 10시간으로 가정")
        return 10 * 60 * 60

    async def _analyze_local_video(
        self,
        video_path: str,
        tournament_id: str,
        day: int,
        table: int,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        **kwargs
    ) -> List[Hand]:
        """
        로컬 영상 분석 (FFmpeg 청킹 + genai SDK)
        """
        if not self._check_ffmpeg():
            raise RuntimeError(
                "FFmpeg not found. Please install FFmpeg:\n"
                "  Windows: winget install ffmpeg\n"
                "  Mac: brew install ffmpeg\n"
                "  Linux: apt install ffmpeg"
            )

        self.temp_dir.mkdir(exist_ok=True)

        try:
            logger.info(f"[1/7] 로컬 영상 분석 시작: {video_path}")

            # 영상 길이 확인
            total_duration = self._get_video_duration(video_path)
            hours = total_duration / 3600
            logger.info(f"[2/7] 영상 길이: {hours:.1f}시간 ({total_duration:.0f}초)")

            # 오버랩 청킹
            logger.info(f"[3/7] 청킹 시작 ({self.chunk_duration // 60}분 + {self.overlap}초 오버랩)")
            chunks = self._create_overlapping_chunks(video_path, total_duration)
            logger.info(f"[3/7] {len(chunks)}개 청크 생성 완료")

            # 각 청크 분석
            logger.info(f"[4/7] 청크 분석 시작")
            all_hands = []

            for i, chunk in enumerate(chunks):
                is_last_chunk = (i == len(chunks) - 1)

                if progress_callback:
                    progress_callback(
                        chunk.index + 1,
                        len(chunks),
                        f"청크 {chunk.index + 1}/{len(chunks)} 분석 중..."
                    )

                logger.info(f"    └─ 청크 {chunk.index + 1}/{len(chunks)} 분석 중... ({chunk})")

                try:
                    hands = await self._analyze_chunk_local(
                        chunk, tournament_id, day, table, **kwargs
                    )

                    for hand in hands:
                        self._apply_timestamp_offset(hand, chunk.start_sec)

                    # 오버랩 구간 핸드 필터링
                    filtered_hands = self._filter_overlap_hands(
                        hands, chunk, is_last_chunk
                    )

                    all_hands.extend(filtered_hands)
                    logger.info(f"        → {len(hands)}개 검출, {len(filtered_hands)}개 유효 (오버랩 필터링)")

                except Exception as e:
                    logger.error(f"        → 청크 {chunk.index + 1} 분석 실패: {e}")
                    continue

            # 중복 제거
            logger.info(f"[5/7] 중복 제거 시작 ({len(all_hands)}개 핸드)")
            unique_hands = self._deduplicate_by_timestamp(all_hands)
            logger.info(f"[5/7] 중복 제거 완료: {len(all_hands)} → {len(unique_hands)}개")

            # 불완전 핸드 병합
            logger.info(f"[6/7] 불완전 핸드 병합 시작")
            final_hands = self._merge_incomplete_hands(unique_hands)
            logger.info(f"[6/7] 병합 완료: {len(unique_hands)} → {len(final_hands)}개")

            # hand_number 재정렬
            for i, hand in enumerate(final_hands, start=1):
                hand.hand_number = i

            logger.info(f"[7/7] 분석 완료! 최종 핸드 수: {len(final_hands)}개")

            return final_hands

        finally:
            self._cleanup()

    async def _analyze_chunk_local(
        self,
        chunk: ChunkInfo,
        tournament_id: str,
        day: int,
        table: int,
        **kwargs
    ) -> List[Hand]:
        """로컬 청크 분석"""
        from backend.api.services.gemini_service import get_gemini_service

        service = get_gemini_service()
        return await service.analyze_video(
            video_path=chunk.file_path,
            tournament_id=tournament_id,
            day=day,
            table=table,
            **kwargs
        )

    def _create_overlapping_chunks(
        self,
        video_path: str,
        total_duration: float
    ) -> List[ChunkInfo]:
        """FFmpeg로 오버랩 청크 생성"""
        chunks = []
        start = 0
        index = 0

        while start < total_duration:
            end = min(start + self.chunk_duration + self.overlap, total_duration)

            chunk_path = self.temp_dir / f"chunk_{index:03d}.mp4"

            logger.debug(f"    청크 추출: {start:.0f}s ~ {end:.0f}s → {chunk_path.name}")
            self._extract_chunk(video_path, start, end - start, str(chunk_path))

            chunks.append(ChunkInfo(
                index=index,
                start_sec=start,
                end_sec=end,
                file_path=str(chunk_path)
            ))

            start += self.chunk_duration
            index += 1

        return chunks

    def _extract_chunk(
        self,
        input_path: str,
        start_sec: float,
        duration: float,
        output_path: str
    ):
        """FFmpeg로 영상 구간 추출"""
        cmd = [
            "ffmpeg", "-y",
            "-ss", str(start_sec),
            "-i", input_path,
            "-t", str(duration),
            "-c", "copy",
            "-avoid_negative_ts", "1",
            "-loglevel", "error",
            output_path
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg failed: {result.stderr}")

    def _get_video_duration(self, video_path: str) -> float:
        """FFprobe로 영상 길이 확인"""
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            video_path
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFprobe failed: {result.stderr}")

        return float(result.stdout.strip())

    def _apply_timestamp_offset(self, hand: Hand, offset: float):
        """핸드의 모든 타임스탬프에 오프셋 적용"""
        hand.start_sec += offset
        hand.end_sec += offset

        if hand.flop and hand.flop.timestamp_sec:
            hand.flop.timestamp_sec += offset
        if hand.turn and hand.turn.timestamp_sec:
            hand.turn.timestamp_sec += offset
        if hand.river and hand.river.timestamp_sec:
            hand.river.timestamp_sec += offset

        for player in (hand.players or []):
            for action in (player.actions or []):
                if action.timestamp_sec:
                    action.timestamp_sec += offset

    def _filter_overlap_hands(
        self,
        hands: List[Hand],
        chunk: ChunkInfo,
        is_last_chunk: bool
    ) -> List[Hand]:
        """
        오버랩 구간에서 핸드 필터링

        청크 구조:
        - 유효 구간: chunk.start_sec ~ (chunk.start_sec + chunk_duration)
        - 오버랩 구간: (chunk.start_sec + chunk_duration) ~ chunk.end_sec

        필터링 규칙:
        1. 유효 구간에서 **시작**된 핸드 → 포함
        2. 오버랩 구간에서 **시작**된 핸드 → 제외 (다음 청크에서 처리)
        3. 마지막 청크는 오버랩 구간 없음 → 모든 핸드 포함
        4. 유효 구간에서 시작했지만 오버랩 구간에서 끝나는 핸드 → 포함 (불완전 핸드로 마킹)

        Args:
            hands: 청크에서 검출된 핸드 목록 (절대 타임스탬프 적용됨)
            chunk: 청크 정보
            is_last_chunk: 마지막 청크 여부

        Returns:
            List[Hand]: 필터링된 핸드 목록
        """
        if not hands:
            return []

        # 마지막 청크는 모든 핸드 포함
        if is_last_chunk:
            return hands

        # 유효 구간 끝 시간 (오버랩 제외)
        valid_end_sec = chunk.start_sec + self.chunk_duration

        filtered = []
        for hand in hands:
            # 핸드의 시작 시간이 유효 구간 내에 있는지 확인
            if hand.start_sec < valid_end_sec:
                # 유효 구간에서 시작된 핸드 → 포함
                filtered.append(hand)

                # 오버랩 구간까지 이어지는 핸드는 불완전 핸드로 마킹
                if hand.end_sec > valid_end_sec:
                    hand._is_boundary_hand = True  # 경계 핸드 마킹 (병합 시 참조)
                    logger.debug(
                        f"    경계 핸드 발견: Hand {hand.hand_number} "
                        f"({hand.start_sec:.0f}s ~ {hand.end_sec:.0f}s)"
                    )
            else:
                # 오버랩 구간에서 시작된 핸드 → 제외 (다음 청크에서 처리)
                logger.debug(
                    f"    오버랩 핸드 제외: Hand {hand.hand_number} "
                    f"({hand.start_sec:.0f}s >= {valid_end_sec:.0f}s)"
                )

        return filtered

    def _deduplicate_by_timestamp(self, hands: List[Hand]) -> List[Hand]:
        """시작 시간 기준 5초 이내 중복 제거"""
        if not hands:
            return []

        hands.sort(key=lambda h: h.start_sec)
        unique = []

        for hand in hands:
            if not unique:
                unique.append(hand)
                continue

            last = unique[-1]

            if abs(hand.start_sec - last.start_sec) < 5:
                if self._is_better_hand(hand, last):
                    unique[-1] = hand
            else:
                unique.append(hand)

        return unique

    def _is_better_hand(self, hand1: Hand, hand2: Hand) -> bool:
        """hand1이 hand2보다 더 좋은 데이터인지 판단"""
        conf1 = hand1.confidence or 0
        conf2 = hand2.confidence or 0
        if conf1 != conf2:
            return conf1 > conf2

        len1 = len(hand1.board_cards) if hand1.board_cards else 0
        len2 = len(hand2.board_cards) if hand2.board_cards else 0
        if len1 != len2:
            return len1 > len2

        if hand1.winner and not hand2.winner:
            return True

        p1 = len(hand1.players) if hand1.players else 0
        p2 = len(hand2.players) if hand2.players else 0
        if p1 != p2:
            return p1 > p2

        return False

    def _merge_incomplete_hands(self, hands: List[Hand]) -> List[Hand]:
        """청크 경계에서 잘린 불완전 핸드 병합"""
        if len(hands) < 2:
            return hands

        merged = []
        i = 0

        while i < len(hands):
            current = hands[i]

            if i == len(hands) - 1 or not self._is_incomplete(current):
                merged.append(current)
                i += 1
                continue

            next_hand = hands[i + 1]
            time_gap = next_hand.start_sec - current.end_sec

            if time_gap < 120 and self._is_continuation(current, next_hand):
                merged_hand = self._merge_two_hands(current, next_hand)
                merged.append(merged_hand)
                logger.debug(f"    병합: Hand {current.hand_number} + Hand {next_hand.hand_number}")
                i += 2
            else:
                merged.append(current)
                i += 1

        return merged

    def _is_incomplete(self, hand: Hand) -> bool:
        """핸드가 불완전한지 확인"""
        if not hand.winner:
            return True

        win_method = str(hand.win_method).upper() if hand.win_method else ""
        if "FOLD" not in win_method:
            board_count = len(hand.board_cards) if hand.board_cards else 0
            if board_count < 5:
                return True

        return False

    def _is_continuation(self, hand1: Hand, hand2: Hand) -> bool:
        """hand2가 hand1의 연속인지 확인"""
        if hand1.hand_number == hand2.hand_number:
            return True

        if abs(hand1.end_sec - hand2.start_sec) < 5:
            return True

        if not hand1.board_cards and hand2.board_cards:
            return True
        if hand1.board_cards and not hand2.board_cards:
            return True

        return False

    def _merge_two_hands(self, hand1: Hand, hand2: Hand) -> Hand:
        """두 핸드를 하나로 병합"""
        merged = hand1.model_copy(deep=True)

        merged.start_sec = min(hand1.start_sec, hand2.start_sec)
        merged.end_sec = max(hand1.end_sec, hand2.end_sec)
        merged.duration_sec = merged.end_sec - merged.start_sec

        bc1 = hand1.board_cards or []
        bc2 = hand2.board_cards or []
        if len(bc2) > len(bc1):
            merged.board_cards = bc2

        if not merged.flop and hand2.flop:
            merged.flop = hand2.flop
        if not merged.turn and hand2.turn:
            merged.turn = hand2.turn
        if not merged.river and hand2.river:
            merged.river = hand2.river

        if not merged.winner and hand2.winner:
            merged.winner = hand2.winner
            merged.win_method = hand2.win_method

        p1 = hand1.players or []
        p2 = hand2.players or []
        if len(p2) > len(p1):
            merged.players = p2

        c1 = hand1.confidence or 0.5
        c2 = hand2.confidence or 0.5
        merged.confidence = (c1 + c2) / 2

        return merged

    def _cleanup(self):
        """임시 파일 정리"""
        if self.temp_dir.exists():
            try:
                shutil.rmtree(self.temp_dir)
                logger.debug(f"임시 디렉토리 삭제: {self.temp_dir}")
            except Exception as e:
                logger.warning(f"임시 디렉토리 삭제 실패: {e}")


# =============================================================================
# 편의 함수
# =============================================================================

async def analyze_long_video(
    video_path: str,
    tournament_id: str,
    day: int,
    table: int,
    chunk_minutes: int = 30,
    overlap_seconds: int = 120,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    **kwargs
) -> List[Hand]:
    """
    긴 영상 분석 편의 함수

    Args:
        video_path: GCS URI (gs://...) 또는 로컬 파일 경로
        tournament_id: 토너먼트 ID (예: "WSOP2025")
        day: 대회 일차
        table: 테이블 번호
        chunk_minutes: 청크 길이 (분), 기본 30분
        overlap_seconds: 청크 간 오버랩 (초), 기본 120초
        progress_callback: 진행 상황 콜백 함수
        **kwargs: 추가 옵션

    Returns:
        List[Hand]: 분석된 핸드 목록

    Note:
        - GCS 영상: REST API + videoMetadata 사용, **다운로드 없이** 청크 분석
        - 로컬 영상: genai SDK 사용, FFmpeg 청킹 필요

    Example:
        # GCS 10시간 영상 분석 (다운로드 없음!)
        hands = await analyze_long_video(
            "gs://bucket/10hour_tournament.mp4",
            tournament_id="WSOP2025",
            day=1,
            table=1
        )

        # 진행 상황 출력
        def on_progress(current, total, msg):
            print(f"[{current}/{total}] {msg}")

        hands = await analyze_long_video(
            "gs://bucket/video.mp4",
            tournament_id="WSOP2025",
            day=1,
            table=1,
            progress_callback=on_progress
        )
    """
    analyzer = LongVideoAnalyzer(
        chunk_minutes=chunk_minutes,
        overlap_seconds=overlap_seconds
    )

    return await analyzer.analyze(
        video_path=video_path,
        tournament_id=tournament_id,
        day=day,
        table=table,
        progress_callback=progress_callback,
        **kwargs
    )


def get_video_duration(video_path: str) -> float:
    """
    영상 길이 확인 유틸리티

    Args:
        video_path: 로컬 영상 파일 경로

    Returns:
        float: 영상 길이 (초)
    """
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFprobe failed: {result.stderr}")

    return float(result.stdout.strip())


def estimate_analysis_time(video_path: str, chunk_minutes: int = 30) -> dict:
    """
    분석 예상 시간 및 비용 계산

    Args:
        video_path: 영상 파일 경로
        chunk_minutes: 청크 길이 (분)

    Returns:
        dict: 예상 정보 (chunks, duration, cost 등)
    """
    duration = get_video_duration(video_path)
    hours = duration / 3600

    chunk_duration = chunk_minutes * 60
    num_chunks = int((duration / chunk_duration) + 1)

    # 청크당 약 2.5분 소요 (분석만, 업로드 없음 for GCS)
    est_time_min = num_chunks * 2.5

    # 비용: $0.0097/5분, 오버랩 7% 추가
    cost_per_5min = 0.0097
    est_cost = (duration / 300) * cost_per_5min * 1.07

    return {
        "video_duration_hours": round(hours, 1),
        "video_duration_seconds": round(duration, 0),
        "num_chunks": num_chunks,
        "estimated_time_minutes": round(est_time_min, 0),
        "estimated_cost_usd": round(est_cost, 2),
        "chunk_size_minutes": chunk_minutes,
        "overlap_seconds": 120
    }
