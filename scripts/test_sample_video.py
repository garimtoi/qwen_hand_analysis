"""
샘플 영상으로 Phase 5 API 테스트

FastAPI 서버가 실행 중이어야 합니다.
"""

import asyncio
import aiohttp
import json
import sys
from pathlib import Path

# 프로젝트 루트 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

BASE_URL = "http://localhost:8000"
SAMPLE_VIDEO = "//10.10.100.210/media contents2/02_Members/Aiden.Kim/10_TournamentDB/Archive-MAM_Sample.mp4"


async def test_health():
    """Health check"""
    print("\n=== Health Check ===")
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE_URL}/health") as resp:
            data = await resp.json()
            print(f"Status: {resp.status}")
            print(f"Response: {json.dumps(data, indent=2)}")
            return resp.status == 200


async def start_analysis(video_path: str):
    """Start video analysis"""
    print("\n=== Start Analysis ===")
    print(f"Video: {video_path}")

    async with aiohttp.ClientSession() as session:
        payload = {
            "video_path": video_path,
            "tournament_id": "SAMPLE_TEST",
            "day": 1,
            "table_no": 1,
            "use_refinement": False,  # Disable for faster test
            "expected_hands": None
        }

        async with session.post(
            f"{BASE_URL}/api/analyze",
            json=payload,
            timeout=aiohttp.ClientTimeout(total=60)
        ) as resp:
            data = await resp.json()
            print(f"Status: {resp.status}")
            print(f"Response: {json.dumps(data, indent=2)}")

            if resp.status == 200:
                return data.get("job_id")
            else:
                print(f"[ERROR] Failed to start analysis: {data}")
                return None


async def check_job_status(job_id: str):
    """Check job status"""
    print(f"\n=== Job Status: {job_id} ===")

    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE_URL}/api/jobs/{job_id}") as resp:
            data = await resp.json()
            print(f"Status: {resp.status}")
            print(f"Response: {json.dumps(data, indent=2)}")
            return data


async def monitor_websocket(job_id: str, max_duration: int = 300):
    """Monitor WebSocket progress"""
    print(f"\n=== WebSocket Monitor: {job_id} ===")
    print(f"Listening for up to {max_duration} seconds...")

    ws_url = f"ws://localhost:8000/ws/progress/{job_id}"

    async with aiohttp.ClientSession() as session:
        try:
            async with session.ws_connect(
                ws_url,
                timeout=aiohttp.ClientTimeout(total=max_duration + 10)
            ) as ws:
                print("[+] WebSocket connected")

                message_count = 0
                start_time = asyncio.get_event_loop().time()

                async for msg in ws:
                    if msg.type == aiohttp.WSMsgType.TEXT:
                        data = json.loads(msg.data)
                        message_count += 1

                        elapsed = asyncio.get_event_loop().time() - start_time

                        print(f"\n[{elapsed:.1f}s] Message #{message_count}:")
                        print(f"  Type: {data.get('type')}")
                        print(f"  Status: {data.get('status')}")
                        print(f"  Progress: {data.get('progress', 0):.1f}%")
                        print(f"  Message: {data.get('message')}")

                        if data.get('hands_detected'):
                            print(f"  Hands Detected: {data['hands_detected']}")

                        if data.get('error'):
                            print(f"  Error: {data['error']}")

                        # Exit on completion or error
                        if data.get('type') in ['completed', 'error']:
                            print(f"\n[DONE] Job {data['type']}")
                            return data

                    elif msg.type == aiohttp.WSMsgType.ERROR:
                        print(f"[ERROR] WebSocket error: {ws.exception()}")
                        return None

                    # Timeout check
                    if asyncio.get_event_loop().time() - start_time > max_duration:
                        print(f"\n[TIMEOUT] Max duration {max_duration}s reached")
                        return None

                print(f"\n[+] Total messages: {message_count}")

        except Exception as e:
            print(f"[ERROR] WebSocket failed: {e}")
            import traceback
            traceback.print_exc()
            return None


async def main():
    """Main test flow"""
    print("=" * 60)
    print("Phase 5 Sample Video Test")
    print("=" * 60)

    # 1. Health Check
    health_ok = await test_health()
    if not health_ok:
        print("\n[FAIL] Server not healthy!")
        return

    # 2. Start Analysis
    job_id = await start_analysis(SAMPLE_VIDEO)
    if not job_id:
        print("\n[FAIL] Failed to start analysis!")
        return

    print(f"\n[OK] Analysis started: {job_id}")
    print(f"[*] WebSocket URL: ws://localhost:8000/ws/progress/{job_id}")

    # 3. Monitor Progress via WebSocket
    result = await monitor_websocket(job_id, max_duration=600)  # 10 minutes max

    # 4. Final Status Check
    if result:
        final_status = await check_job_status(job_id)
        print("\n" + "=" * 60)
        print("Test Complete!")
        print("=" * 60)
        print(f"Final Status: {final_status.get('status')}")
        print(f"Hands Detected: {final_status.get('hands_detected')}")
        print(f"Progress: {final_status.get('progress')}%")

        if final_status.get('error'):
            print(f"Error: {final_status['error']}")
    else:
        print("\n[WARNING] WebSocket monitoring ended without completion")

        # Still check final status
        final_status = await check_job_status(job_id)
        print(f"Current Status: {final_status.get('status')}")
        print(f"Progress: {final_status.get('progress')}%")


if __name__ == "__main__":
    asyncio.run(main())
