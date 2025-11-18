"""
Gemini API 서비스 레이어

V2 + Iterative Refinement 워크플로우 구현
파일 URI 캐싱으로 재업로드 방지
Context Caching으로 비용 75% 절감
"""

import os
import time
from datetime import datetime, timedelta
from typing import List, Optional, Callable, Any
import google.generativeai as genai
from backend.prompts.master_prompt import get_prompt, get_refinement_prompt
from backend.parsers.json_parser import parse_json_response
from backend.models.schemas import Hand
from backend.api.services.file_cache_service import get_file_cache_service
from backend.api.services.context_cache_service import get_context_cache_service


class GeminiService:
    """
    Gemini 2.5 Flash 영상 분석 서비스
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        use_cache: bool = True,
        use_context_cache: bool = True
    ):
        """
        초기화

        Args:
            api_key: Gemini API 키 (None이면 환경 변수에서 로드)
            use_cache: 파일 URI 캐싱 사용 여부 (기본: True)
            use_context_cache: Context Caching 사용 여부 (기본: True)
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not set")

        genai.configure(api_key=self.api_key)
        # Use stable Gemini 1.5 Flash model (2.5 not yet available)
        self.model = genai.GenerativeModel("gemini-1.5-flash")

        # 파일 URI 캐시 서비스
        self.use_cache = use_cache
        if use_cache:
            self.file_cache = get_file_cache_service()

        # Context Cache 서비스
        self.use_context_cache = use_context_cache
        if use_context_cache:
            self.context_cache = get_context_cache_service()

    def upload_video(
        self,
        video_path: str,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> Any:
        """
        영상을 Gemini API에 업로드 (캐시 지원)

        캐시가 있으면 재업로드하지 않고 기존 URI 사용
        48시간 이내 재사용 시 업로드 시간 0초!

        Args:
            video_path: 영상 파일 경로
            progress_callback: 진행 상황 콜백 (message, progress)

        Returns:
            업로드된 파일 객체
        """
        # 1. 캐시 확인
        if self.use_cache:
            cached_uri = self.file_cache.get_cached_uri(video_path)

            if cached_uri:
                # 캐시된 파일 정보
                cache_info = self.file_cache.get_cache_info(video_path)
                print(f"[CACHE] Using cached file URI")
                print(f"[CACHE] File: {os.path.basename(video_path)}")
                print(f"[CACHE] Remaining: {cache_info['remaining_hours']:.1f}h")

                if progress_callback:
                    progress_callback("Using cached video (no upload needed!)", 20.0)

                # 캐시된 파일 객체 반환
                try:
                    video_file = genai.get_file(cache_info['file_name'])
                    return video_file
                except Exception as e:
                    print(f"[WARNING] Failed to get cached file: {e}")
                    print(f"[*] Proceeding with new upload...")

        # 2. 새로 업로드 (Resumable Upload with retry)
        if progress_callback:
            progress_callback("Uploading video to Gemini...", 10.0)

        # 파일 업로드 (재시도 로직)
        print(f"[*] Uploading video: {video_path}")
        file_size_mb = os.path.getsize(video_path) / (1024 * 1024)
        print(f"[*] File size: {file_size_mb:.2f} MB")

        max_retries = 3
        retry_count = 0
        video_file = None

        while retry_count < max_retries:
            try:
                # Resumable upload 명시적 활성화
                print(f"[*] Upload attempt {retry_count + 1}/{max_retries}...")
                upload_start = time.time()

                video_file = genai.upload_file(
                    path=video_path,
                    resumable=True  # Resumable upload 활성화
                )

                upload_elapsed = time.time() - upload_start
                print(f"[OK] Upload completed in {upload_elapsed:.2f}s ({file_size_mb / upload_elapsed * 60:.2f} MB/min)")
                break  # 성공 시 루프 종료

            except Exception as e:
                retry_count += 1
                print(f"[WARNING] Upload failed (attempt {retry_count}/{max_retries}): {e}")

                if retry_count >= max_retries:
                    raise RuntimeError(f"Upload failed after {max_retries} attempts: {e}")

                # 재시도 전 대기 (exponential backoff)
                wait_time = 2 ** retry_count  # 2, 4, 8초
                print(f"[*] Retrying in {wait_time} seconds...")
                time.sleep(wait_time)

        # 업로드 완료 대기 (타임아웃: 20분)
        print(f"[*] Waiting for server processing...")
        processing_start = time.time()
        timeout_seconds = 1200  # 20분
        check_interval = 5

        while video_file.state.name == "PROCESSING":
            elapsed = time.time() - processing_start

            if elapsed > timeout_seconds:
                raise RuntimeError(f"Processing timeout after {timeout_seconds}s")

            # 진행률 업데이트 (10% ~ 20%)
            if progress_callback:
                progress = 10.0 + (elapsed / timeout_seconds) * 10.0
                progress_callback(f"Processing video on server... ({elapsed:.0f}s)", min(progress, 20.0))

            time.sleep(check_interval)
            video_file = genai.get_file(video_file.name)

        processing_elapsed = time.time() - processing_start
        print(f"[OK] Server processing completed in {processing_elapsed:.2f}s")

        if video_file.state.name == "FAILED":
            raise RuntimeError(f"Video processing failed: {video_file.state.name}")

        if progress_callback:
            progress_callback("Video uploaded successfully", 20.0)

        print(f"[OK] Video ready: {video_file.name}")

        # 3. 캐시 저장
        if self.use_cache:
            # 만료 시간 계산 (48시간 - 약간의 여유)
            expires_at = datetime.utcnow() + timedelta(hours=47)

            self.file_cache.cache_uri(
                video_path=video_path,
                file_uri=video_file.uri,
                file_name=video_file.name,
                expires_at=expires_at,
                mime_type=video_file.mime_type
            )

        return video_file

    def analyze_video_v2(
        self,
        video_file: Any,
        video_duration_sec: Optional[int] = None,
        tournament_id: Optional[str] = None,
        day: Optional[int] = None,
        table_no: Optional[int] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> tuple[List[Hand], Any]:
        """
        V2 프롬프트로 영상 분석 (1차) with Context Caching

        Args:
            video_file: 업로드된 영상 파일
            video_duration_sec: 영상 길이 (초)
            tournament_id: 토너먼트 ID
            day: Day 번호
            table_no: 테이블 번호
            progress_callback: 진행 상황 콜백

        Returns:
            (Hand 객체 리스트, Context Cache 객체 or None)
        """
        if progress_callback:
            progress_callback("Analyzing video with V2 prompt...", 30.0)

        # V2 프롬프트 생성
        prompt = get_prompt(
            version="v2",
            video_duration_sec=video_duration_sec,
            tournament_id=tournament_id,
            day=day,
            table_no=table_no
        )

        print(f"[*] V2 Prompt length: {len(prompt)} characters")

        # Context Caching 사용 여부 확인
        cached_content = None
        model_to_use = self.model

        if self.use_context_cache:
            # 기존 캐시 확인
            cached_content = self.context_cache.find_cache_by_video(video_file.name)

            if cached_content:
                print(f"[CONTEXT_CACHE] Using existing cache: {cached_content.name}")
                model_to_use = genai.GenerativeModel.from_cached_content(cached_content)
            else:
                # 새 Context Cache 생성 (영상만 캐시, system_instruction은 간단하게)
                try:
                    print(f"[CONTEXT_CACHE] Creating new cache...")
                    system_instruction = "You are an expert poker hand analyzer. Analyze the video and extract hand information in JSON format."
                    cached_content = self.context_cache.create_cache(
                        video_file=video_file,
                        system_instruction=system_instruction,
                        model="gemini-1.5-flash",
                        ttl_hours=1.0,
                        display_name=f"poker_analysis_{video_file.name}"
                    )
                    model_to_use = genai.GenerativeModel.from_cached_content(cached_content)
                    print(f"[CONTEXT_CACHE] Cache created successfully")
                except Exception as e:
                    print(f"[WARNING] Context Cache creation failed: {e}")
                    print(f"[*] Falling back to regular model")
                    model_to_use = self.model
                    cached_content = None

        # Gemini 분석
        start_time = time.time()
        if cached_content and self.use_context_cache:
            # Context Cache 사용 시: 캐시된 영상 + V2 프롬프트
            response = model_to_use.generate_content(prompt)
        else:
            # 일반 모델 사용 시: 영상 + 프롬프트
            response = model_to_use.generate_content([video_file, prompt])
        elapsed = time.time() - start_time

        print(f"[OK] Analysis complete in {elapsed:.2f}s")

        # JSON 파싱
        hands = parse_json_response(response.text, video_id="unknown")

        if progress_callback:
            progress_callback(f"V2 analysis complete: {len(hands)} hands detected", 60.0)

        print(f"[OK] Parsed {len(hands)} hands")

        return hands, cached_content

    def refine_hands(
        self,
        video_file: Any,
        initial_hands: List[Hand],
        video_duration_sec: int,
        expected_hands: Optional[int] = None,
        cached_content: Optional[Any] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> List[Hand]:
        """
        Iterative Refinement (2차 요청으로 누락 핸드 보완) with Context Caching

        Args:
            video_file: 업로드된 영상 파일
            initial_hands: 1차 분석 결과
            video_duration_sec: 영상 길이 (초)
            expected_hands: 예상 핸드 수
            cached_content: Context Cache 객체 (있으면 재사용)
            progress_callback: 진행 상황 콜백

        Returns:
            추가 Hand 객체 리스트
        """
        hands_found = len(initial_hands)

        # 예상 핸드 수 자동 계산 (평균 90초/핸드)
        if expected_hands is None:
            expected_hands = max(video_duration_sec // 90, hands_found + 2)

        # Refinement 필요 여부 확인
        if hands_found >= expected_hands:
            print(f"[OK] No refinement needed ({hands_found}/{expected_hands} hands)")
            return []

        if progress_callback:
            progress_callback(f"Refining analysis... (found {hands_found}/{expected_hands})", 70.0)

        # Refinement 프롬프트 생성
        refinement_prompt = get_refinement_prompt(
            hands_found=hands_found,
            duration_sec=video_duration_sec,
            expected_hands=expected_hands
        )

        print(f"[*] Refinement prompt generated")

        # 모델 선택 (Context Cache 재사용 or 일반 모델)
        model_to_use = self.model

        if cached_content and self.use_context_cache:
            print(f"[CONTEXT_CACHE] Reusing cache for refinement: {cached_content.name}")
            model_to_use = genai.GenerativeModel.from_cached_content(cached_content)

        # Gemini 재분석
        start_time = time.time()
        if cached_content and self.use_context_cache:
            # Context Cache 사용 시: refinement 프롬프트만 전달
            response = model_to_use.generate_content(refinement_prompt)
        else:
            # 일반 모델 사용 시: 영상 + refinement 프롬프트
            response = model_to_use.generate_content([video_file, refinement_prompt])
        elapsed = time.time() - start_time

        print(f"[OK] Refinement complete in {elapsed:.2f}s")

        # JSON 파싱
        additional_hands = parse_json_response(response.text, video_id="unknown")

        if progress_callback:
            progress_callback(f"Refinement complete: +{len(additional_hands)} hands", 90.0)

        print(f"[OK] Found {len(additional_hands)} additional hands")

        return additional_hands

    def analyze_with_refinement(
        self,
        video_path: str,
        video_duration_sec: Optional[int] = None,
        tournament_id: Optional[str] = None,
        day: Optional[int] = None,
        table_no: Optional[int] = None,
        use_refinement: bool = True,
        expected_hands: Optional[int] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> List[Hand]:
        """
        완전한 V2 + Refinement 워크플로우 with Context Caching

        Context Cache를 생성하여 1차 분석과 2차 Refinement에서 재사용
        -> 75% 비용 절감!

        Args:
            video_path: 영상 파일 경로
            video_duration_sec: 영상 길이 (초)
            tournament_id: 토너먼트 ID
            day: Day 번호
            table_no: 테이블 번호
            use_refinement: Refinement 사용 여부
            expected_hands: 예상 핸드 수
            progress_callback: 진행 상황 콜백

        Returns:
            Hand 객체 리스트 (1차 + 2차)
        """
        try:
            # 1. 영상 업로드
            video_file = self.upload_video(video_path, progress_callback)

            # 2. V2 분석 (Context Cache 생성)
            hands, cached_content = self.analyze_video_v2(
                video_file,
                video_duration_sec,
                tournament_id,
                day,
                table_no,
                progress_callback
            )

            # 3. Refinement (Context Cache 재사용)
            if use_refinement and video_duration_sec:
                additional_hands = self.refine_hands(
                    video_file,
                    hands,
                    video_duration_sec,
                    expected_hands,
                    cached_content,  # Context Cache 전달
                    progress_callback
                )
                hands.extend(additional_hands)

            if progress_callback:
                progress_callback(f"Analysis complete: {len(hands)} hands total", 100.0)

            print(f"[OK] Total hands: {len(hands)}")

            return hands

        except Exception as e:
            if progress_callback:
                progress_callback(f"Error: {str(e)}", 0.0)
            raise


# 싱글톤 인스턴스
_gemini_service: Optional[GeminiService] = None


def get_gemini_service() -> GeminiService:
    """
    Gemini 서비스 싱글톤 인스턴스 반환
    """
    global _gemini_service
    if _gemini_service is None:
        _gemini_service = GeminiService()
    return _gemini_service
