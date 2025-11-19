"""
Gemini Batch Video Upload Script

여러 포커 영상을 Gemini API에 미리 업로드하는 스크립트입니다.
업로드된 파일은 48시간 동안 Gemini 서버에 저장되며,
URI를 통해 여러 번 재사용할 수 있습니다.

Requirements:
    pip install google-generativeai python-dotenv

Usage:
    python scripts/batch_upload_videos.py folder_path/
"""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai
import json

# Load environment variables
load_dotenv()

def upload_videos_batch(folder_path: str):
    """
    지정된 폴더의 모든 비디오 파일을 Gemini에 업로드합니다.

    Args:
        folder_path: 비디오 파일이 있는 폴더 경로
    """
    # Validate folder
    folder = Path(folder_path)
    if not folder.exists():
        print(f"[ERROR] Folder not found: {folder_path}")
        sys.exit(1)

    # Get API key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[ERROR] GEMINI_API_KEY not found in environment variables")
        sys.exit(1)

    # Initialize Gemini
    genai.configure(api_key=api_key)

    # Find all video files
    video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv', '.wmv']
    video_files = []
    for ext in video_extensions:
        video_files.extend(folder.glob(f'*{ext}'))
        video_files.extend(folder.glob(f'*{ext.upper()}'))

    if not video_files:
        print(f"[ERROR] No video files found in: {folder_path}")
        sys.exit(1)

    print(f"[*] Found {len(video_files)} video file(s)")
    print("=" * 60)

    uploaded_files = []
    failed_files = []

    for idx, video_file in enumerate(video_files, 1):
        print(f"\n[{idx}/{len(video_files)}] Processing: {video_file.name}")
        print(f"    Size: {video_file.stat().st_size / (1024*1024):.2f} MB")

        try:
            # Upload
            print(f"    [+] Uploading...")
            start_time = time.time()
            uploaded = genai.upload_file(path=str(video_file))
            upload_time = time.time() - start_time

            print(f"    [OK] Upload complete ({upload_time:.2f}s)")
            print(f"    [*] URI: {uploaded.uri}")
            print(f"    [*] Name: {uploaded.name}")

            uploaded_files.append({
                'filename': video_file.name,
                'uri': uploaded.uri,
                'name': uploaded.name,
                'size_mb': video_file.stat().st_size / (1024*1024),
                'upload_time': upload_time
            })

        except Exception as e:
            print(f"    [ERROR] Upload failed: {e}")
            failed_files.append({
                'filename': video_file.name,
                'error': str(e)
            })

    # Summary
    print("\n" + "=" * 60)
    print("[*] UPLOAD SUMMARY")
    print("=" * 60)
    print(f"Total files: {len(video_files)}")
    print(f"Successful: {len(uploaded_files)}")
    print(f"Failed: {len(failed_files)}")

    # Save results to JSON
    results = {
        'uploaded': uploaded_files,
        'failed': failed_files,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    }

    output_file = Path('uploaded_videos.json')
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n[OK] Results saved to: {output_file}")

    # Display uploaded URIs
    if uploaded_files:
        print("\n" + "=" * 60)
        print("[*] UPLOADED FILE URIs (valid for 48 hours)")
        print("=" * 60)
        for file_info in uploaded_files:
            print(f"\n{file_info['filename']}:")
            print(f"  URI: {file_info['uri']}")
            print(f"  Name: {file_info['name']}")

    print("\n[*] Files will auto-delete after 48 hours")
    print("[*] You can now use these URIs for analysis without re-uploading")

def list_uploaded_files():
    """
    현재 Gemini에 업로드된 파일 목록을 조회합니다.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[ERROR] GEMINI_API_KEY not found")
        sys.exit(1)

    genai.configure(api_key=api_key)

    print("[*] Fetching uploaded files from Gemini...")
    try:
        files = genai.list_files()
        file_list = list(files)

        if not file_list:
            print("[*] No files currently uploaded")
            return

        print(f"\n[*] Found {len(file_list)} uploaded file(s)")
        print("=" * 60)

        for idx, file in enumerate(file_list, 1):
            print(f"\n[{idx}] {file.display_name}")
            print(f"    URI: {file.uri}")
            print(f"    Name: {file.name}")
            print(f"    State: {file.state}")
            if hasattr(file, 'size_bytes'):
                print(f"    Size: {file.size_bytes / (1024*1024):.2f} MB")

    except Exception as e:
        print(f"[ERROR] Failed to list files: {e}")

def delete_all_uploaded_files():
    """
    Gemini에 업로드된 모든 파일을 삭제합니다.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[ERROR] GEMINI_API_KEY not found")
        sys.exit(1)

    genai.configure(api_key=api_key)

    print("[*] Fetching uploaded files...")
    try:
        files = genai.list_files()
        file_list = list(files)

        if not file_list:
            print("[*] No files to delete")
            return

        print(f"[WARNING] About to delete {len(file_list)} file(s)")
        confirm = input("Continue? (yes/no): ")

        if confirm.lower() != 'yes':
            print("[*] Cancelled")
            return

        for idx, file in enumerate(file_list, 1):
            print(f"[{idx}/{len(file_list)}] Deleting: {file.display_name}")
            try:
                genai.delete_file(name=file.name)
                print(f"    [OK] Deleted")
            except Exception as e:
                print(f"    [ERROR] {e}")

        print("\n[OK] All files deleted")

    except Exception as e:
        print(f"[ERROR] {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Gemini Batch Video Upload")
        print("=" * 60)
        print("\nUsage:")
        print("  python scripts/batch_upload_videos.py <command> [path]")
        print("\nCommands:")
        print("  upload <folder>  - Upload all videos in folder")
        print("  list             - List uploaded files")
        print("  clean            - Delete all uploaded files")
        print("\nExamples:")
        print("  python scripts/batch_upload_videos.py upload samples/")
        print("  python scripts/batch_upload_videos.py list")
        print("  python scripts/batch_upload_videos.py clean")
        sys.exit(1)

    command = sys.argv[1]

    if command == "upload":
        if len(sys.argv) < 3:
            print("[ERROR] Please provide folder path")
            sys.exit(1)
        upload_videos_batch(sys.argv[2])
    elif command == "list":
        list_uploaded_files()
    elif command == "clean":
        delete_all_uploaded_files()
    else:
        print(f"[ERROR] Unknown command: {command}")
        sys.exit(1)
