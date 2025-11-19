"""
Phase 5 API 테스트 스크립트

FastAPI 서버가 실행 중이어야 합니다:
    uvicorn backend.api.main:app --reload

테스트 항목:
1. Health Check
2. Video Upload API
3. Job Status API
4. WebSocket Progress Streaming
"""

import asyncio
import aiohttp
import json
import os
from pathlib import Path
from datetime import datetime


BASE_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000"


async def test_health_check():
    """헬스 체크 테스트"""
    print("\n=== 1. Health Check 테스트 ===")

    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE_URL}/health") as response:
            data = await response.json()
            print(f"Status: {response.status}")
            print(f"Response: {json.dumps(data, indent=2)}")

            assert response.status == 200, "Health check failed"
            assert data["status"] == "healthy", "API not healthy"
            print("✅ Health check passed")


async def test_analyze_endpoint(video_path: str):
    """영상 분석 API 테스트 (로컬 파일)"""
    print("\n=== 2. Analyze Endpoint 테스트 ===")

    if not os.path.exists(video_path):
        print(f"⚠️  Video file not found: {video_path}")
        print("Skipping analyze endpoint test")
        return None

    async with aiohttp.ClientSession() as session:
        payload = {
            "video_path": video_path,
            "tournament_id": "TEST_TOURNAMENT",
            "day": 1,
            "table_no": 1,
            "use_refinement": False,  # 테스트용으로 refinement 비활성화
            "expected_hands": None
        }

        async with session.post(
            f"{BASE_URL}/api/analyze",
            json=payload
        ) as response:
            data = await response.json()
            print(f"Status: {response.status}")
            print(f"Response: {json.dumps(data, indent=2)}")

            if response.status == 200:
                print("✅ Analyze endpoint passed")
                return data["job_id"]
            else:
                print(f"❌ Analyze endpoint failed: {data}")
                return None


async def test_upload_endpoint(video_path: str):
    """영상 업로드 API 테스트"""
    print("\n=== 3. Upload Endpoint 테스트 ===")

    if not os.path.exists(video_path):
        print(f"⚠️  Video file not found: {video_path}")
        print("Skipping upload endpoint test")
        return None

    # 작은 테스트 파일 생성 (실제 업로드 대신)
    # 실제 환경에서는 video_path 파일을 업로드

    async with aiohttp.ClientSession() as session:
        data = aiohttp.FormData()

        # 파일 추가
        with open(video_path, 'rb') as f:
            # 테스트용으로 작은 부분만 읽기 (메모리 절약)
            # 실제로는 전체 파일을 업로드해야 함
            file_data = f.read(1024 * 1024)  # 1MB만 읽기
            data.add_field('file',
                          file_data,
                          filename=os.path.basename(video_path),
                          content_type='video/mp4')

        # 메타데이터 추가
        data.add_field('tournament_id', 'TEST_UPLOAD')
        data.add_field('day', '1')
        data.add_field('table_no', '1')
        data.add_field('use_refinement', 'false')

        try:
            async with session.post(
                f"{BASE_URL}/api/upload",
                data=data,
                timeout=aiohttp.ClientTimeout(total=60)
            ) as response:
                response_data = await response.json()
                print(f"Status: {response.status}")
                print(f"Response: {json.dumps(response_data, indent=2)}")

                if response.status == 200:
                    print("✅ Upload endpoint passed")
                    return response_data["job_id"]
                else:
                    print(f"❌ Upload endpoint failed: {response_data}")
                    return None
        except Exception as e:
            print(f"❌ Upload failed with error: {e}")
            return None


async def test_job_status(job_id: str):
    """작업 상태 조회 API 테스트"""
    print(f"\n=== 4. Job Status 테스트 (job_id: {job_id}) ===")

    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE_URL}/api/jobs/{job_id}") as response:
            data = await response.json()
            print(f"Status: {response.status}")
            print(f"Response: {json.dumps(data, indent=2)}")

            assert response.status == 200, f"Job status check failed: {data}"
            print("✅ Job status check passed")


async def test_websocket_progress(job_id: str, duration_sec: int = 10):
    """WebSocket 진행 상황 스트리밍 테스트"""
    print(f"\n=== 5. WebSocket Progress 테스트 (job_id: {job_id}) ===")
    print(f"Listening for {duration_sec} seconds...")

    async with aiohttp.ClientSession() as session:
        try:
            async with session.ws_connect(
                f"{WS_URL}/ws/progress/{job_id}",
                timeout=aiohttp.ClientTimeout(total=duration_sec + 5)
            ) as ws:
                print("✅ WebSocket connected")

                message_count = 0
                start_time = asyncio.get_event_loop().time()

                async for msg in ws:
                    if msg.type == aiohttp.WSMsgType.TEXT:
                        data = json.loads(msg.data)
                        message_count += 1

                        print(f"\n📨 Message #{message_count}:")
                        print(f"  Type: {data.get('type')}")
                        print(f"  Status: {data.get('status')}")
                        print(f"  Progress: {data.get('progress', 0):.1f}%")
                        print(f"  Message: {data.get('message')}")

                        if data.get('hands_detected'):
                            print(f"  Hands Detected: {data['hands_detected']}")

                        # 완료 또는 에러 시 종료
                        if data.get('type') in ['completed', 'error']:
                            print(f"\n✅ Job {data['type']}")
                            break

                    elif msg.type == aiohttp.WSMsgType.ERROR:
                        print(f"❌ WebSocket error: {ws.exception()}")
                        break

                    # duration_sec 초과 시 종료
                    if asyncio.get_event_loop().time() - start_time > duration_sec:
                        print(f"\n⏱️  {duration_sec}초 타임아웃")
                        break

                print(f"\n📊 Total messages received: {message_count}")

                if message_count > 0:
                    print("✅ WebSocket progress streaming passed")
                else:
                    print("⚠️  No messages received (job may have already completed)")

        except Exception as e:
            print(f"❌ WebSocket test failed: {e}")


async def test_websocket_ping():
    """WebSocket ping/pong 테스트"""
    print("\n=== 6. WebSocket Ping/Pong 테스트 ===")

    # 먼저 더미 작업 생성
    async with aiohttp.ClientSession() as session:
        # 작업 생성 (실제 영상 없이 테스트)
        async with session.ws_connect(f"{WS_URL}/ws/progress/test_job") as ws:
            # ping 전송
            await ws.send_str("ping")

            # pong 대기
            msg = await ws.receive(timeout=5)

            if msg.type == aiohttp.WSMsgType.TEXT:
                data = json.loads(msg.data)
                if data.get('type') == 'pong':
                    print("✅ Ping/Pong test passed")
                else:
                    print(f"⚠️  Unexpected response: {data}")
            else:
                print(f"❌ Ping/Pong test failed: {msg}")


async def main():
    """메인 테스트 러너"""
    print("=" * 60)
    print("Phase 5 API 테스트 시작")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print("=" * 60)

    # 테스트용 영상 경로 (실제 경로로 변경)
    test_video_path = "//10.10.100.210/media contents2/02_Members/Aiden.Kim/10_TournamentDB/Archive-MAM_Sample.mp4"

    # 대체 경로 확인
    if not os.path.exists(test_video_path):
        print(f"\n⚠️  Primary video path not found: {test_video_path}")

        # 로컬 샘플 파일 확인
        local_samples = [
            "tests/samples/sample.mp4",
            "tests/fixtures/test_video.mp4",
            "output/test.mp4"
        ]

        for sample in local_samples:
            if os.path.exists(sample):
                test_video_path = sample
                print(f"✅ Using alternative video: {sample}")
                break
        else:
            print("❌ No test video files found")
            print("Please provide a test video file or start server without video upload test")

    try:
        # 1. Health Check
        await test_health_check()

        # 2. Analyze Endpoint (로컬 파일 경로)
        job_id = await test_analyze_endpoint(test_video_path)

        # 3. Upload Endpoint
        # upload_job_id = await test_upload_endpoint(test_video_path)

        # 4. Job Status
        if job_id:
            await test_job_status(job_id)

            # 5. WebSocket Progress
            await test_websocket_progress(job_id, duration_sec=30)

        # 6. WebSocket Ping/Pong
        # await test_websocket_ping()

    except Exception as e:
        print(f"\n❌ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 60)
    print("Phase 5 API 테스트 완료")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
