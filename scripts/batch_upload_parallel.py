"""
배치 병렬 업로드 스크립트
여러 영상을 동시에 Resumable 업로드
"""

import os
import time
import glob
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))


def resumable_upload_with_progress(video_path: str):
    """
    Resumable upload with progress tracking

    Args:
        video_path: 영상 파일 경로

    Returns:
        업로드된 파일 객체
    """
    video_file = Path(video_path)
    file_size = video_file.stat().st_size
    file_size_mb = file_size / (1024 * 1024)

    print(f"[*] Uploading {video_file.name} ({file_size_mb:.2f} MB)")

    start_time = time.time()

    # Resumable upload (default chunk size: 16 MB)
    uploaded_file = genai.upload_file(
        path=str(video_file),
        resumable=True  # 청크 업로드 활성화
    )

    upload_time = time.time() - start_time

    print(f"[+] Uploaded: {uploaded_file.name} ({upload_time:.2f}s)")

    # 처리 대기
    print(f"[*] Waiting for processing: {video_file.name}")
    wait_start = time.time()

    while uploaded_file.state.name != "ACTIVE":
        time.sleep(10)
        uploaded_file = genai.get_file(name=uploaded_file.name)
        print(f"    State: {uploaded_file.state.name}")

    wait_time = time.time() - wait_start
    total_time = time.time() - start_time

    print(f"[OK] Ready: {video_file.name}")
    print(f"    Upload: {upload_time:.2f}s | Wait: {wait_time:.2f}s | Total: {total_time:.2f}s")

    return uploaded_file


def batch_resumable_upload(video_paths: list, max_workers: int = 5):
    """
    여러 영상을 병렬로 업로드

    Args:
        video_paths: 영상 파일 경로 리스트
        max_workers: 동시 업로드 수

    Returns:
        업로드된 파일 객체 리스트
    """
    print(f"\n{'='*60}")
    print(f"[*] BATCH PARALLEL UPLOAD")
    print(f"    Videos: {len(video_paths)}")
    print(f"    Max workers: {max_workers}")
    print(f"{'='*60}\n")

    results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(resumable_upload_with_progress, path): path
            for path in video_paths
        }

        for i, future in enumerate(as_completed(futures), 1):
            path = futures[future]
            try:
                uploaded_file = future.result()
                results.append({
                    "path": path,
                    "file": uploaded_file,
                    "status": "success"
                })
                print(f"\n[{i}/{len(video_paths)}] Completed: {Path(path).name}\n")
            except Exception as e:
                results.append({
                    "path": path,
                    "error": str(e),
                    "status": "failed"
                })
                print(f"\n[{i}/{len(video_paths)}] Failed: {Path(path).name} - {e}\n")

    # 요약
    success_count = sum(1 for r in results if r["status"] == "success")
    fail_count = len(results) - success_count

    print(f"\n{'='*60}")
    print(f"[*] BATCH UPLOAD SUMMARY")
    print(f"    Total: {len(results)}")
    print(f"    Success: {success_count}")
    print(f"    Failed: {fail_count}")
    print(f"{'='*60}\n")

    return results


def list_uploaded_files():
    """
    업로드된 파일 목록 조회
    """
    print("\n[*] Listing uploaded files...")

    files = genai.list_files()

    for file in files:
        print(f"  - {file.name}")
        print(f"    Display Name: {file.display_name}")
        print(f"    State: {file.state.name}")
        print(f"    Size: {file.size_bytes / (1024*1024):.2f} MB")
        print(f"    Created: {file.create_time}")
        print()


def clean_uploaded_files(older_than_hours: int = 24):
    """
    오래된 업로드 파일 삭제

    Args:
        older_than_hours: 이 시간보다 오래된 파일 삭제
    """
    print(f"\n[*] Cleaning files older than {older_than_hours} hours...")

    import datetime

    cutoff_time = datetime.datetime.now() - datetime.timedelta(hours=older_than_hours)

    files = genai.list_files()
    deleted_count = 0

    for file in files:
        # create_time은 datetime 객체
        if file.create_time < cutoff_time:
            print(f"[*] Deleting: {file.name} (created {file.create_time})")
            genai.delete_file(name=file.name)
            deleted_count += 1

    print(f"[OK] Deleted {deleted_count} files")


def upload_folder(
    folder_path: str,
    pattern: str = "*.mp4",
    max_workers: int = 5
):
    """
    폴더 내 모든 영상 업로드

    Args:
        folder_path: 폴더 경로
        pattern: 파일 패턴 (예: "*.mp4")
        max_workers: 동시 업로드 수

    Returns:
        업로드 결과
    """
    video_paths = glob.glob(os.path.join(folder_path, pattern))

    if not video_paths:
        print(f"[WARNING] No videos found in {folder_path} with pattern {pattern}")
        return []

    print(f"[*] Found {len(video_paths)} videos")

    return batch_resumable_upload(video_paths, max_workers)


def main():
    """
    사용 예시
    """
    import sys

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python batch_upload_parallel.py upload <folder_path>")
        print("  python batch_upload_parallel.py list")
        print("  python batch_upload_parallel.py clean [hours]")
        print()
        print("Examples:")
        print("  python batch_upload_parallel.py upload ./videos/")
        print("  python batch_upload_parallel.py list")
        print("  python batch_upload_parallel.py clean 24")
        return

    command = sys.argv[1]

    if command == "upload":
        if len(sys.argv) < 3:
            print("[ERROR] Please specify folder path")
            print("Example: python batch_upload_parallel.py upload ./videos/")
            return

        folder_path = sys.argv[2]
        results = upload_folder(folder_path, max_workers=5)

        # 성공한 파일 목록 출력
        print("\n[*] Successfully uploaded files:")
        for result in results:
            if result["status"] == "success":
                print(f"  - {result['file'].name}")

    elif command == "list":
        list_uploaded_files()

    elif command == "clean":
        hours = int(sys.argv[2]) if len(sys.argv) > 2 else 24
        clean_uploaded_files(older_than_hours=hours)

    else:
        print(f"[ERROR] Unknown command: {command}")


if __name__ == "__main__":
    main()
