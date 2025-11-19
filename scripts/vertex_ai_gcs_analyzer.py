"""
Vertex AI + GCS 방식: 업로드 없이 직접 분석
업로드 시간: 0초 (GCS에 있는 영상 직접 읽기)
"""

import os
import time
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

try:
    import vertexai
    from vertexai.generative_models import GenerativeModel, Part
    VERTEX_AI_AVAILABLE = True
except ImportError:
    VERTEX_AI_AVAILABLE = False
    print("[WARNING] Vertex AI SDK not installed. Install with:")
    print("  pip install google-cloud-aiplatform")

# Configuration
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")  # 예: "my-gcp-project"
GCP_LOCATION = os.getenv("GCP_LOCATION", "us-central1")

def analyze_video_from_gcs(gcs_uri: str, prompt: str = None):
    """
    GCS에 있는 영상을 업로드 없이 직접 분석

    Args:
        gcs_uri: GCS 경로 (예: gs://bucket-name/video.mp4)
        prompt: 분석 프롬프트

    Returns:
        분석 결과 텍스트
    """
    if not VERTEX_AI_AVAILABLE:
        raise ImportError("Vertex AI SDK not available")

    if not GCP_PROJECT_ID:
        raise ValueError("GCP_PROJECT_ID not set in .env file")

    print(f"[*] Analyzing video from GCS: {gcs_uri}")

    # Vertex AI 초기화
    vertexai.init(project=GCP_PROJECT_ID, location=GCP_LOCATION)

    # 모델 로드
    model = GenerativeModel("gemini-2.5-flash")

    # GCS URI로 Part 생성 (업로드 불필요!)
    video_part = Part.from_uri(
        uri=gcs_uri,
        mime_type="video/mp4"
    )

    # 기본 프롬프트
    if prompt is None:
        prompt = """Analyze this poker game video and provide detailed information:

1. **Playing Cards Detection**:
   - Identify ALL visible playing cards (community cards and player hole cards)
   - For each card, specify: suit (Spade Heart Diamond Club) and rank (A, K, Q, J, 10-2)
   - Provide timestamps when each card is revealed

2. **Game Structure**:
   - Identify the flop (first 3 community cards) timestamp
   - Identify the turn (4th community card) timestamp
   - Identify the river (5th community card) timestamp
   - Note any player hole cards that are shown

3. **Player Actions**:
   - Identify each action (FOLD, CHECK, CALL, BET, RAISE, ALL-IN)
   - Extract bet amounts if visible
   - Provide timestamps for each action

4. **Confidence Assessment**:
   - Rate your confidence in card detection (High/Medium/Low)
   - Note any cards that are unclear or partially visible

Format as JSON if possible.
"""

    # 분석 시작 (업로드 대기 없음!)
    print("[*] Generating analysis...")
    start_time = time.time()

    response = model.generate_content([video_part, prompt])

    elapsed = time.time() - start_time
    print(f"[OK] Analysis complete in {elapsed:.2f} seconds")

    return response.text


def batch_analyze_gcs_videos(gcs_uris: list, prompt: str = None, max_workers: int = 10):
    """
    여러 GCS 영상을 병렬로 분석

    Args:
        gcs_uris: GCS URI 리스트
        prompt: 분석 프롬프트
        max_workers: 동시 처리 수

    Returns:
        분석 결과 리스트
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    print(f"[*] Batch analyzing {len(gcs_uris)} videos (max {max_workers} parallel)")

    results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(analyze_video_from_gcs, uri, prompt): uri
            for uri in gcs_uris
        }

        for i, future in enumerate(as_completed(futures), 1):
            uri = futures[future]
            try:
                result = future.result()
                results.append({
                    "gcs_uri": uri,
                    "result": result,
                    "status": "success"
                })
                print(f"[{i}/{len(gcs_uris)}] Completed: {uri}")
            except Exception as e:
                results.append({
                    "gcs_uri": uri,
                    "error": str(e),
                    "status": "failed"
                })
                print(f"[{i}/{len(gcs_uris)}] Failed: {uri} - {e}")

    return results


def upload_local_to_gcs(local_path: str, gcs_bucket: str, gcs_path: str = None):
    """
    로컬 파일을 GCS에 업로드

    Args:
        local_path: 로컬 파일 경로
        gcs_bucket: GCS 버킷 이름 (예: "my-bucket")
        gcs_path: GCS 내 경로 (예: "videos/sample.mp4")

    Returns:
        GCS URI (예: "gs://my-bucket/videos/sample.mp4")
    """
    try:
        from google.cloud import storage
    except ImportError:
        raise ImportError("Google Cloud Storage SDK not installed. Install with: pip install google-cloud-storage")

    if gcs_path is None:
        gcs_path = Path(local_path).name

    print(f"[*] Uploading {local_path} to gs://{gcs_bucket}/{gcs_path}")

    # Storage 클라이언트 생성
    client = storage.Client(project=GCP_PROJECT_ID)
    bucket = client.bucket(gcs_bucket)
    blob = bucket.blob(gcs_path)

    # 업로드
    blob.upload_from_filename(local_path)

    gcs_uri = f"gs://{gcs_bucket}/{gcs_path}"
    print(f"[OK] Uploaded to {gcs_uri}")

    return gcs_uri


def main():
    """
    테스트 실행
    """
    if not VERTEX_AI_AVAILABLE:
        print("[ERROR] Vertex AI SDK not available")
        return

    if not GCP_PROJECT_ID:
        print("[ERROR] GCP_PROJECT_ID not set in .env file")
        print("Add to .env:")
        print("  GCP_PROJECT_ID=your-gcp-project-id")
        print("  GCP_LOCATION=us-central1")
        return

    # 테스트 1: 단일 GCS 영상 분석
    print("\n=== Test 1: Single GCS Video ===")

    # Google 제공 샘플 영상 (공개)
    gcs_uri = "gs://cloud-samples-data/video/animals.mp4"

    try:
        result = analyze_video_from_gcs(gcs_uri)
        print("\n[*] RESULT:")
        print(result[:500] + "..." if len(result) > 500 else result)
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()

    # 테스트 2: 로컬 파일 업로드 후 분석
    print("\n=== Test 2: Upload Local File to GCS ===")

    # 실제 영상 경로와 GCS 버킷 설정 필요
    # local_video = "path/to/local/video.mp4"
    # gcs_bucket = "your-bucket-name"
    #
    # gcs_uri = upload_local_to_gcs(local_video, gcs_bucket)
    # result = analyze_video_from_gcs(gcs_uri)

    print("[*] Skipped (configure local_video and gcs_bucket)")


if __name__ == "__main__":
    main()
