"""
모니터링 통합 분석 스크립트

장시간 분석 작업의 진행 상황을 실시간 추적하고,
완료/에러 시 자동으로 Hook을 실행합니다.

Features:
- 실시간 진행률 추적
- Checkpoint 자동 저장 (5분마다)
- 완료 시 자동 Hook 실행 (Firestore 변환, 알림 등)
- WebSocket 실시간 브로드캐스트
- 재시도 로직 (429 에러 대응)
"""

import os
import sys
import time
import uuid
import argparse
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv()

from backend.monitoring.progress_tracker import ProgressTracker
from backend.monitoring.hook_manager import HookManager, HookType
from backend.monitoring.notification_service import (
    NotificationService,
    SlackChannel,
    ConsoleChannel
)

# 기존 분석 함수 임포트
try:
    import vertexai
    from vertexai.generative_models import GenerativeModel, Part
except ImportError:
    print("[ERROR] Vertex AI SDK not installed")
    print("Install with: pip install google-cloud-aiplatform")
    sys.exit(1)

from backend.prompts.master_prompt import get_prompt
from backend.parsers.json_parser import parse_json_response
from backend.parsers.jsonl_converter import convert_and_save
from backend.validation.validators import ValidationPipeline
from backend.validation.post_processor import PostProcessor
from backend.storage.gcs_uploader import GCSUploader

# Configuration
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
GCP_LOCATION = os.getenv("GCP_LOCATION", "us-central1")
SLACK_WEBHOOK = os.getenv("SLACK_WEBHOOK")


def analyze_with_monitoring(
    gcs_uri: str,
    tournament_id: str = "tournament",
    day: int = 1,
    table_no: int = 1,
    job_id: str = None,
    enable_slack: bool = True,
    enable_hooks: bool = True
):
    """
    모니터링 통합 분석

    Args:
        gcs_uri: GCS 영상 URI
        tournament_id: 토너먼트 ID
        day: Day 번호
        table_no: 테이블 번호
        job_id: 작업 ID (None이면 자동 생성)
        enable_slack: Slack 알림 활성화
        enable_hooks: Hook 활성화

    Returns:
        분석된 Hand 리스트
    """
    # Job ID 생성
    job_id = job_id or f"job_{uuid.uuid4().hex[:8]}"
    video_id = f"{tournament_id}_day{day}_table{table_no}"

    print(f"\n{'='*70}")
    print(f"  모니터링 통합 분석 시작")
    print(f"{'='*70}")
    print(f"Job ID: {job_id}")
    print(f"GCS URI: {gcs_uri}")
    print(f"Video ID: {video_id}")
    print(f"{'='*70}\n")

    # 1. Progress Tracker 초기화
    progress = ProgressTracker(job_id)
    progress.start(gcs_uri)

    # 2. Hook Manager 초기화
    hooks = HookManager()

    # 3. Notification Service 초기화
    notifier = NotificationService()
    notifier.add_channel(ConsoleChannel())  # 항상 콘솔 출력

    if enable_slack and SLACK_WEBHOOK:
        notifier.add_channel(SlackChannel(SLACK_WEBHOOK))
        print("[NOTIFY] Slack notifications enabled")
    elif enable_slack:
        print("[NOTIFY] Warning: SLACK_WEBHOOK not set in .env")

    # 4. Hook 등록 (enable_hooks가 True인 경우)
    if enable_hooks:
        # 시작 Hook
        hooks.register(
            HookType.ON_START,
            lambda **kwargs: notifier.notify(
                "START",
                f"영상 분석 시작",
                job_id=job_id,
                gcs_uri=gcs_uri
            ),
            name="notify_start"
        )

        # 완료 Hook - Firestore 변환 (예시)
        def on_complete_convert_firestore(hands, output_dir, **kwargs):
            """완료 시 Firestore 변환 (추후 구현)"""
            print(f"\n[HOOK] Firestore 변환 시작: {output_dir}")
            # TODO: convert_to_firestore(output_dir)
            return {"status": "firestore_conversion_placeholder"}

        hooks.register(
            HookType.ON_COMPLETE,
            on_complete_convert_firestore,
            name="firestore_converter"
        )

        # 완료 Hook - 알림
        hooks.register(
            HookType.ON_COMPLETE,
            lambda hands, **kwargs: notifier.notify(
                "COMPLETE",
                f"✅ 분석 완료: {len(hands)} hands 검출",
                job_id=job_id,
                hands_count=len(hands)
            ),
            name="notify_complete"
        )

        # 에러 Hook - 로깅 및 알림
        hooks.register(
            HookType.ON_ERROR,
            lambda error, **kwargs: [
                progress.add_error(str(error)),
                notifier.notify(
                    "ERROR",
                    f"❌ 분석 실패: {error}",
                    job_id=job_id,
                    error=str(error)
                )
            ],
            name="error_handler"
        )

        print(f"[HOOK] Registered {len(hooks.list_hooks())} hooks\n")

    # 5. Vertex AI 초기화
    try:
        progress.update(stage="vertex_ai_init", percentage=0)

        vertexai.init(project=GCP_PROJECT_ID, location=GCP_LOCATION)
        model = GenerativeModel("gemini-2.0-flash-exp")

        progress.update(stage="vertex_ai_init", percentage=5)
        print("[1/6] Vertex AI initialized")

    except Exception as e:
        hooks.trigger(HookType.ON_ERROR, job_id=job_id, error=str(e))
        progress.fail(str(e))
        raise

    # 6. 시작 Hook 실행
    hooks.trigger(HookType.ON_START, job_id=job_id, gcs_uri=gcs_uri)

    try:
        # 7. GCS URI Part 생성
        progress.update(stage="gcs_part_creation", percentage=10)
        print("\n[2/6] Creating video part from GCS URI...")

        video_part = Part.from_uri(uri=gcs_uri, mime_type="video/mp4")

        progress.update(stage="gcs_part_creation", percentage=15)
        print("      [OK] Video part created")

        # 8. 프롬프트 생성
        progress.update(stage="prompt_generation", percentage=20)
        print("\n[3/6] Generating analysis prompt...")

        prompt = get_prompt(
            version="v4",
            tournament_id=tournament_id,
            day=day,
            table_no=table_no
        )

        progress.update(stage="prompt_generation", percentage=25)
        print(f"      [OK] Prompt length: {len(prompt)} characters")

        # 9. Gemini 분석 (진행률 업데이트 포함)
        progress.update(stage="gemini_analysis", percentage=30)
        print("\n[4/6] Analyzing video with Gemini 2.0 Flash...")
        print("      (This may take several minutes for large videos)")

        start_time = time.time()

        # 재시도 로직 (429 에러 대응)
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = model.generate_content(
                    [video_part, prompt],
                    generation_config={
                        "temperature": 0.1,
                        "max_output_tokens": 8192,
                    }
                )

                progress.update(
                    stage="gemini_analysis",
                    percentage=60,
                    api_calls=attempt + 1
                )

                break  # 성공 시 루프 탈출

            except Exception as e:
                error_msg = str(e)

                if "429" in error_msg or "Resource exhausted" in error_msg:
                    # 429 에러 - 재시도
                    if attempt < max_retries - 1:
                        wait_time = (2 ** attempt) * 60  # 1분, 2분, 4분
                        print(f"\n      [RETRY {attempt+1}/{max_retries}] 429 error detected")
                        print(f"      Waiting {wait_time//60} minutes before retry...")

                        hooks.trigger(
                            HookType.ON_RETRY,
                            job_id=job_id,
                            attempt=attempt + 1,
                            wait_time=wait_time
                        )

                        time.sleep(wait_time)
                    else:
                        # 최대 재시도 초과
                        raise
                else:
                    # 다른 에러 - 즉시 실패
                    raise

        elapsed = time.time() - start_time
        print(f"      [OK] Analysis complete in {elapsed:.2f} seconds")

        # 10. JSON 파싱
        progress.update(stage="json_parsing", percentage=70)
        print("\n[5/6] Parsing JSON response...")

        hands_objects = parse_json_response(response.text)

        progress.update(
            stage="json_parsing",
            percentage=75,
            hands_detected=len(hands_objects)
        )
        print(f"      [OK] Detected {len(hands_objects)} hands")

        # 11. Hand 객체 변환
        hands = []
        for i, hand_obj in enumerate(hands_objects, 1):
            hand_dict = hand_obj.model_dump()

            if not hand_dict.get('hand_id'):
                hand_dict['hand_id'] = f"{video_id}_h{i:03d}"

            if 'players' in hand_dict and isinstance(hand_dict['players'], list):
                for player in hand_dict['players']:
                    if isinstance(player, dict) and not player.get('hand_id'):
                        player['hand_id'] = hand_dict['hand_id']

            hands.append(hand_dict)

        # 12. Post-processing
        progress.update(stage="post_processing", percentage=80)
        print("\n[6/6] Applying post-processing fixes...")

        post_processor = PostProcessor()
        hands_with_fixes = post_processor.process(hands)

        total_fixes = sum(h.get('auto_fixes_count', 0) for h in hands_with_fixes)
        print(f"      [OK] Applied {total_fixes} automatic fixes")

        # 13. Validation
        progress.update(stage="validation", percentage=90)
        print("\n[7/7] Running validation pipeline...")

        validator = ValidationPipeline()
        validated_hands = validator.validate(hands_with_fixes)

        total_errors = sum(h.get('validation_errors_count', 0) for h in validated_hands)
        total_warnings = sum(h.get('validation_warnings_count', 0) for h in validated_hands)
        avg_confidence = sum(h.get('confidence', 0) for h in validated_hands) / len(validated_hands) if validated_hands else 0

        print(f"      [OK] Validation complete:")
        print(f"           Errors: {total_errors}")
        print(f"           Warnings: {total_warnings}")
        print(f"           Avg Confidence: {avg_confidence:.2f}")

        hands = validated_hands

        # 14. JSONL 저장
        progress.update(stage="saving_results", percentage=95)
        output_dir = os.path.join("output", video_id)

        convert_and_save(hands, video_id=video_id, output_dir=output_dir)

        # 15. 완료
        progress.complete(len(hands))

        # 완료 Hook 실행
        hooks.trigger(
            HookType.ON_COMPLETE,
            job_id=job_id,
            hands=hands,
            output_dir=output_dir
        )

        # 결과 출력
        print(f"\n{'='*70}")
        print(f"  분석 완료")
        print(f"{'='*70}")
        print(progress.get_summary())

        return hands

    except Exception as e:
        # 에러 Hook 실행
        hooks.trigger(HookType.ON_ERROR, job_id=job_id, error=str(e))
        progress.fail(str(e))
        raise


def main():
    """CLI 진입점"""
    parser = argparse.ArgumentParser(
        description="모니터링 통합 영상 분석",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "gcs_uri",
        help="GCS URI (예: gs://bucket/video.mp4)"
    )
    parser.add_argument(
        "--tournament-id",
        default="tournament",
        help="토너먼트 ID (기본값: tournament)"
    )
    parser.add_argument(
        "--day",
        type=int,
        default=1,
        help="Day 번호 (기본값: 1)"
    )
    parser.add_argument(
        "--table",
        type=int,
        default=1,
        help="테이블 번호 (기본값: 1)"
    )
    parser.add_argument(
        "--job-id",
        help="작업 ID (기본값: 자동 생성)"
    )
    parser.add_argument(
        "--no-slack",
        action="store_true",
        help="Slack 알림 비활성화"
    )
    parser.add_argument(
        "--no-hooks",
        action="store_true",
        help="Hook 비활성화"
    )

    args = parser.parse_args()

    try:
        hands = analyze_with_monitoring(
            gcs_uri=args.gcs_uri,
            tournament_id=args.tournament_id,
            day=args.day,
            table_no=args.table,
            job_id=args.job_id,
            enable_slack=not args.no_slack,
            enable_hooks=not args.no_hooks
        )

        print(f"\n[SUCCESS] Successfully analyzed {len(hands)} hands")
        sys.exit(0)

    except KeyboardInterrupt:
        print("\n\n[INTERRUPT] Analysis cancelled by user")
        sys.exit(1)

    except Exception as e:
        print(f"\n\n[ERROR] Analysis failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
