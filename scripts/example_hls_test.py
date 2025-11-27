"""
Example HLS Streaming Test

Demonstrates how to use the HLS streaming test suite and API endpoints.
"""

import requests
import sys


def main():
    print("=" * 60)
    print("HLS Streaming API Example")
    print("=" * 60)
    print()

    # Configuration
    api_base = "http://localhost:7000"
    nginx_base = "http://localhost:5080"
    file_id = "wsop-2025-day1-table1"  # Replace with actual file ID

    # ============================================================
    # 1. Check Streaming Service Health
    # ============================================================
    print("1. Checking streaming service health...")
    try:
        response = requests.get(f"{api_base}/api/streaming/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"   Status: {data['status']}")
            print(f"   nginx-vod: {data['nginx_vod_module']['status']}")
        else:
            print(f"   ERROR: HTTP {response.status_code}")
    except Exception as e:
        print(f"   ERROR: {e}")
    print()

    # ============================================================
    # 2. Test HLS URL Generation
    # ============================================================
    print(f"2. Testing HLS URL generation for file: {file_id}...")
    try:
        response = requests.get(f"{api_base}/api/streaming/test/{file_id}", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"   File: {data['filename']}")
            print(f"   Duration: {data['duration_sec']}s")
            print(f"   Resolution: {data['resolution']}")
            print()
            print("   Streaming URLs:")
            print(f"     HLS Master: {data['streaming']['hls_master']}")
            print(f"     HLS Index: {data['streaming']['hls_index']}")
            print()
            print("   Thumbnail:")
            print(f"     Default: {data['thumbnails']['default']}")
        else:
            print(f"   ERROR: HTTP {response.status_code}")
            if response.status_code == 404:
                print(f"   File '{file_id}' not found in database")
                print()
                print("   Available test commands:")
                print("     1. Create test file record in PostgreSQL")
                print("     2. Run NAS scanner to populate database")
                print("     3. Use different file_id")
    except Exception as e:
        print(f"   ERROR: {e}")
    print()

    # ============================================================
    # 3. Get Comprehensive Streaming Info
    # ============================================================
    print(f"3. Getting comprehensive streaming info...")
    try:
        response = requests.get(f"{api_base}/api/streaming/info/{file_id}", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"   Protocol: {data['streaming']['protocol']}")
            print(f"   Features:")
            for feature, enabled in data['streaming']['features'].items():
                print(f"     - {feature}: {enabled}")
            print()
            print(f"   Recommended Player: {data['player_config']['recommended_player']}")
        else:
            print(f"   ERROR: HTTP {response.status_code}")
    except Exception as e:
        print(f"   ERROR: {e}")
    print()

    # ============================================================
    # 4. Test Direct nginx-vod Access
    # ============================================================
    print("4. Testing direct nginx-vod access...")
    test_video = "WSOP/test_video.mp4"  # Replace with actual video path
    master_url = f"{nginx_base}/hls/{test_video}/master.m3u8"

    try:
        response = requests.get(master_url, timeout=5)
        if response.status_code == 200:
            print(f"   Master playlist accessible: {master_url}")
            print(f"   Content-Type: {response.headers.get('Content-Type')}")
            print(f"   Content-Length: {len(response.content)} bytes")

            # Check M3U8 format
            content = response.content.decode('utf-8', errors='ignore')
            if content.startswith('#EXTM3U'):
                print("   ✓ Valid M3U8 format")
            else:
                print("   ✗ Invalid M3U8 format")
        else:
            print(f"   ERROR: HTTP {response.status_code}")
            if response.status_code == 404:
                print(f"   Video file not found: {test_video}")
                print()
                print("   Troubleshooting:")
                print("     1. Verify video file exists on NAS")
                print("     2. Check nginx-vod mount configuration")
                print("     3. Run: docker exec pokervod-nginx-1 ls -la /media/WSOP/")
    except Exception as e:
        print(f"   ERROR: {e}")
        print()
        print("   Troubleshooting:")
        print("     1. Check nginx-vod container is running:")
        print("        docker ps | grep nginx-vod")
        print("     2. Verify port 5080 is accessible:")
        print("        netstat -an | grep 5080")
    print()

    # ============================================================
    # Summary
    # ============================================================
    print("=" * 60)
    print("Next Steps:")
    print("=" * 60)
    print()
    print("Run comprehensive test suite:")
    print("  python scripts/test_hls_streaming.py --verbose")
    print()
    print("Run with custom video path:")
    print("  python scripts/test_hls_streaming.py --video-path WSOP/2025/Day1/table1.mp4")
    print()
    print("Run all tests including extended tests:")
    print("  python scripts/test_hls_streaming.py --run-all-tests")
    print()
    print("Run integration tests:")
    print("  pytest backend/tests/test_hls_streaming.py -v")
    print()
    print("View API documentation:")
    print(f"  {api_base}/docs#/Streaming")
    print()


if __name__ == '__main__':
    main()
