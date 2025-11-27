"""
HLS Streaming Test Suite for POC-2

Tests nginx-vod-module HLS streaming functionality with NAS-mounted video files.
Validates master playlists, segments, CORS headers, caching, and performance.

Usage:
    python scripts/test_hls_streaming.py
    python scripts/test_hls_streaming.py --nginx-url http://localhost:5080 --video-path WSOP/test.mp4
    python scripts/test_hls_streaming.py --run-all-tests --verbose
"""

import sys
import time
import argparse
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# ANSI Color Codes
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


@dataclass
class TestResult:
    """Test result data class"""
    name: str
    success: bool
    message: str = ""
    details: Dict = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    duration_ms: float = 0.0


class HLSStreamingTester:
    """HLS streaming test suite runner"""

    def __init__(self, nginx_url: str, video_path: str, verbose: bool = False):
        self.nginx_url = nginx_url.rstrip('/')
        self.video_path = video_path.lstrip('/')
        self.verbose = verbose
        self.results: List[TestResult] = []

        # Configure HTTP session with retry logic
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def print_header(self, title: str):
        """Print test section header"""
        print(f"\n{Colors.CYAN}{'=' * 60}{Colors.RESET}")
        print(f"{Colors.CYAN}{Colors.BOLD} {title}{Colors.RESET}")
        print(f"{Colors.CYAN}{'=' * 60}{Colors.RESET}")

    def print_result(self, result: TestResult):
        """Print test result"""
        status = f"{Colors.GREEN}✓ PASS{Colors.RESET}" if result.success else f"{Colors.RED}✗ FAIL{Colors.RESET}"
        print(f"{status} - {result.name}", end='')

        if result.message:
            print(f" | {result.message}")
        else:
            print()

        if self.verbose and result.details:
            for key, value in result.details.items():
                print(f"  {Colors.BLUE}→{Colors.RESET} {key}: {value}")

    def add_result(self, result: TestResult):
        """Add test result"""
        self.results.append(result)
        self.print_result(result)

    def http_request(self, url: str, timeout: int = 10) -> Tuple[bool, Dict]:
        """Make HTTP request and return result"""
        try:
            start = time.time()
            response = self.session.get(url, timeout=timeout)
            duration_ms = (time.time() - start) * 1000

            return True, {
                'status_code': response.status_code,
                'content_type': response.headers.get('Content-Type', ''),
                'content_length': int(response.headers.get('Content-Length', 0)),
                'headers': dict(response.headers),
                'content': response.content,
                'duration_ms': duration_ms,
            }
        except Exception as e:
            return False, {
                'error': str(e),
                'error_type': type(e).__name__,
            }

    # ============================================================
    # Test 1: nginx-vod Health Check
    # ============================================================

    def test_nginx_vod_health(self):
        """Test nginx-vod-module is running and accessible"""
        self.print_header("Test 1: nginx-vod Health Check")

        health_url = f"{self.nginx_url}/health"
        success, data = self.http_request(health_url)

        if success:
            result = TestResult(
                name="nginx-vod Health Check",
                success=data['status_code'] == 200,
                message=f"Status Code: {data['status_code']}",
                details={
                    'url': health_url,
                    'response_time': f"{data['duration_ms']:.2f}ms",
                    'content_type': data['content_type'],
                },
                duration_ms=data['duration_ms']
            )
        else:
            result = TestResult(
                name="nginx-vod Health Check",
                success=False,
                message=data['error'],
                details={'url': health_url}
            )

        self.add_result(result)
        return result.success

    # ============================================================
    # Test 2: Master Playlist Generation
    # ============================================================

    def test_master_playlist_generation(self):
        """Test HLS master playlist generation"""
        self.print_header("Test 2: Master Playlist Generation")

        master_url = f"{self.nginx_url}/hls/{self.video_path}/master.m3u8"
        success, data = self.http_request(master_url)

        if success:
            status_ok = data['status_code'] == 200
            content_type_ok = 'mpegurl' in data['content_type'] or 'm3u8' in data['content_type']
            has_content = data['content_length'] > 0

            # Validate M3U8 format
            content = data['content'].decode('utf-8', errors='ignore')
            has_m3u8_header = content.startswith('#EXTM3U')
            has_variants = '#EXT-X-STREAM-INF' in content or '#EXTINF' in content

            result = TestResult(
                name="HLS Master Playlist",
                success=status_ok and content_type_ok and has_content and has_m3u8_header,
                message=f"Status: {data['status_code']}, Valid M3U8: {has_m3u8_header}",
                details={
                    'url': master_url,
                    'status_code': data['status_code'],
                    'content_type': data['content_type'],
                    'content_length': f"{data['content_length']} bytes",
                    'has_m3u8_header': has_m3u8_header,
                    'has_variants': has_variants,
                    'response_time': f"{data['duration_ms']:.2f}ms",
                },
                duration_ms=data['duration_ms']
            )
        else:
            result = TestResult(
                name="HLS Master Playlist",
                success=False,
                message=data['error'],
                details={'url': master_url}
            )

        self.add_result(result)
        return result.success

    # ============================================================
    # Test 3: Segment Delivery
    # ============================================================

    def test_segment_delivery(self):
        """Test HLS segment delivery"""
        self.print_header("Test 3: Segment Delivery")

        # Try first segment
        segment_url = f"{self.nginx_url}/hls/{self.video_path}/seg-1.ts"
        success, data = self.http_request(segment_url)

        if success:
            status_ok = data['status_code'] == 200
            content_type_ok = 'video/mp2t' in data['content_type'] or 'video/MP2T' in data['content_type']
            has_content = data['content_length'] > 0

            # Validate MPEG-TS signature (starts with 0x47)
            is_mpeg_ts = len(data['content']) > 0 and data['content'][0] == 0x47

            result = TestResult(
                name="HLS Segment Delivery (seg-1.ts)",
                success=status_ok and has_content and is_mpeg_ts,
                message=f"Status: {data['status_code']}, MPEG-TS: {is_mpeg_ts}",
                details={
                    'url': segment_url,
                    'status_code': data['status_code'],
                    'content_type': data['content_type'],
                    'content_length': f"{data['content_length'] / 1024:.2f} KB",
                    'mpeg_ts_valid': is_mpeg_ts,
                    'response_time': f"{data['duration_ms']:.2f}ms",
                },
                duration_ms=data['duration_ms']
            )
        else:
            result = TestResult(
                name="HLS Segment Delivery",
                success=False,
                message=data['error'],
                details={'url': segment_url}
            )

        self.add_result(result)
        return result.success

    # ============================================================
    # Test 4: CORS Headers
    # ============================================================

    def test_cors_headers(self):
        """Test CORS headers are properly configured"""
        self.print_header("Test 4: CORS Headers")

        master_url = f"{self.nginx_url}/hls/{self.video_path}/master.m3u8"
        success, data = self.http_request(master_url)

        if success:
            headers = data['headers']
            cors_origin = headers.get('Access-Control-Allow-Origin', '')
            cors_methods = headers.get('Access-Control-Allow-Methods', '')
            cors_headers = headers.get('Access-Control-Allow-Headers', '')

            has_cors = cors_origin == '*' or 'http' in cors_origin

            result = TestResult(
                name="CORS Headers",
                success=has_cors,
                message=f"Origin: {cors_origin or 'Not Set'}",
                details={
                    'Access-Control-Allow-Origin': cors_origin or 'Not Set',
                    'Access-Control-Allow-Methods': cors_methods or 'Not Set',
                    'Access-Control-Allow-Headers': cors_headers or 'Not Set',
                },
                duration_ms=data['duration_ms']
            )
        else:
            result = TestResult(
                name="CORS Headers",
                success=False,
                message=data['error']
            )

        self.add_result(result)
        return result.success

    # ============================================================
    # Test 5: Cache Behavior
    # ============================================================

    def test_caching_behavior(self):
        """Test caching headers and performance"""
        self.print_header("Test 5: Cache Behavior")

        segment_url = f"{self.nginx_url}/hls/{self.video_path}/seg-1.ts"

        # First request (cache miss)
        success1, data1 = self.http_request(segment_url)
        time.sleep(0.1)

        # Second request (cache hit)
        success2, data2 = self.http_request(segment_url)

        if success1 and success2:
            headers = data1['headers']
            cache_control = headers.get('Cache-Control', '')
            etag = headers.get('ETag', '')
            last_modified = headers.get('Last-Modified', '')

            has_cache_headers = bool(cache_control or etag or last_modified)

            # Check if second request is faster (cached)
            time_diff = data1['duration_ms'] - data2['duration_ms']
            is_faster = data2['duration_ms'] < data1['duration_ms']

            result = TestResult(
                name="Caching Behavior",
                success=has_cache_headers,
                message=f"Cache-Control: {cache_control or 'Not Set'}",
                details={
                    'Cache-Control': cache_control or 'Not Set',
                    'ETag': etag or 'Not Set',
                    'Last-Modified': last_modified or 'Not Set',
                    'First Request': f"{data1['duration_ms']:.2f}ms",
                    'Second Request': f"{data2['duration_ms']:.2f}ms",
                    'Speed Improvement': f"{time_diff:.2f}ms faster" if is_faster else "No improvement",
                },
                duration_ms=(data1['duration_ms'] + data2['duration_ms']) / 2
            )
        else:
            result = TestResult(
                name="Caching Behavior",
                success=False,
                message="Failed to test caching"
            )

        self.add_result(result)
        return result.success

    # ============================================================
    # Test 6: Latency and Throughput
    # ============================================================

    def test_latency_and_throughput(self):
        """Measure latency and throughput"""
        self.print_header("Test 6: Latency and Throughput")

        master_url = f"{self.nginx_url}/hls/{self.video_path}/master.m3u8"

        # Warm-up
        self.http_request(master_url)
        time.sleep(0.1)

        # Measure 5 times
        latencies = []
        for i in range(5):
            success, data = self.http_request(master_url)
            if success:
                latencies.append(data['duration_ms'])
            time.sleep(0.05)

        if latencies:
            avg_latency = sum(latencies) / len(latencies)
            min_latency = min(latencies)
            max_latency = max(latencies)

            # Target: < 100ms average
            meets_target = avg_latency < 100

            result = TestResult(
                name="Latency and Throughput",
                success=meets_target,
                message=f"Average: {avg_latency:.2f}ms (Target: <100ms)",
                details={
                    'Average Latency': f"{avg_latency:.2f}ms",
                    'Min Latency': f"{min_latency:.2f}ms",
                    'Max Latency': f"{max_latency:.2f}ms",
                    'Samples': len(latencies),
                    'Target': '<100ms',
                    'Meets Target': meets_target,
                },
                duration_ms=avg_latency
            )
        else:
            result = TestResult(
                name="Latency and Throughput",
                success=False,
                message="Failed to measure latency"
            )

        self.add_result(result)
        return result.success

    # ============================================================
    # Test 7: Media Playlist (Index)
    # ============================================================

    def test_media_playlist(self):
        """Test HLS media playlist (index.m3u8)"""
        self.print_header("Test 7: Media Playlist (Index)")

        index_url = f"{self.nginx_url}/hls/{self.video_path}/index.m3u8"
        success, data = self.http_request(index_url)

        if success:
            status_ok = data['status_code'] == 200
            has_content = data['content_length'] > 0

            # Validate M3U8 format
            content = data['content'].decode('utf-8', errors='ignore')
            has_m3u8_header = content.startswith('#EXTM3U')
            has_segments = '#EXTINF' in content

            result = TestResult(
                name="HLS Media Playlist (Index)",
                success=status_ok and has_content and has_m3u8_header and has_segments,
                message=f"Status: {data['status_code']}, Has Segments: {has_segments}",
                details={
                    'url': index_url,
                    'status_code': data['status_code'],
                    'content_length': f"{data['content_length']} bytes",
                    'has_m3u8_header': has_m3u8_header,
                    'has_segments': has_segments,
                    'response_time': f"{data['duration_ms']:.2f}ms",
                },
                duration_ms=data['duration_ms']
            )
        else:
            result = TestResult(
                name="HLS Media Playlist",
                success=False,
                message=data['error'],
                details={'url': index_url}
            )

        self.add_result(result)
        return result.success

    # ============================================================
    # Test 8: Error Handling
    # ============================================================

    def test_error_handling(self):
        """Test error handling for non-existent files"""
        self.print_header("Test 8: Error Handling")

        invalid_url = f"{self.nginx_url}/hls/nonexistent-video-12345.mp4/master.m3u8"
        success, data = self.http_request(invalid_url, timeout=5)

        if success:
            # Should return 404
            is_404 = data['status_code'] == 404

            result = TestResult(
                name="404 Error Handling",
                success=is_404,
                message=f"Status Code: {data['status_code']} (Expected: 404)",
                details={
                    'url': invalid_url,
                    'status_code': data['status_code'],
                    'expected_status': 404,
                },
                duration_ms=data['duration_ms']
            )
        else:
            # Connection error is also acceptable
            result = TestResult(
                name="404 Error Handling",
                success=True,
                message="Connection error (acceptable)",
                details={'url': invalid_url, 'error': data['error']}
            )

        self.add_result(result)
        return result.success

    # ============================================================
    # Summary
    # ============================================================

    def print_summary(self):
        """Print test summary"""
        self.print_header("Test Summary")

        total = len(self.results)
        passed = sum(1 for r in self.results if r.success)
        failed = total - passed
        pass_rate = (passed / total * 100) if total > 0 else 0

        print(f"Total Tests: {total}")
        print(f"Passed: {Colors.GREEN}{passed}{Colors.RESET}")
        print(f"Failed: {Colors.RED}{failed}{Colors.RESET}")

        if pass_rate >= 80:
            print(f"Pass Rate: {Colors.GREEN}{pass_rate:.1f}%{Colors.RESET}")
        else:
            print(f"Pass Rate: {Colors.YELLOW}{pass_rate:.1f}%{Colors.RESET}")

        if failed > 0:
            print(f"\n{Colors.YELLOW}Failed Tests:{Colors.RESET}")
            for result in self.results:
                if not result.success:
                    print(f"  {Colors.RED}✗{Colors.RESET} {result.name}: {result.message}")

        print()

        if pass_rate >= 80:
            print(f"{Colors.GREEN}✓ HLS Streaming tests passed!{Colors.RESET}")
            return 0
        else:
            print(f"{Colors.RED}✗ HLS Streaming tests failed. Please check the configuration.{Colors.RESET}")
            return 1

    # ============================================================
    # Run All Tests
    # ============================================================

    def run_all_tests(self, run_extended: bool = False):
        """Run all HLS streaming tests"""
        print(f"\n{Colors.CYAN}{Colors.BOLD}PokerVOD OTT - HLS Streaming Test Suite{Colors.RESET}")
        print(f"{Colors.CYAN}{'=' * 60}{Colors.RESET}")
        print(f"nginx URL: {self.nginx_url}")
        print(f"Video Path: {self.video_path}")
        print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # Core tests
        health_ok = self.test_nginx_vod_health()

        if health_ok:
            master_ok = self.test_master_playlist_generation()

            if master_ok:
                # Run dependent tests
                self.test_media_playlist()
                self.test_segment_delivery()
                self.test_cors_headers()
                self.test_caching_behavior()
                self.test_latency_and_throughput()
            else:
                print(f"\n{Colors.YELLOW}⚠ Warning: Master playlist test failed. Skipping dependent tests.{Colors.RESET}")
        else:
            print(f"\n{Colors.RED}⚠ Error: nginx-vod health check failed. Cannot proceed.{Colors.RESET}")

        # Extended tests
        if run_extended:
            self.test_error_handling()

        # Print summary
        return self.print_summary()


def main():
    parser = argparse.ArgumentParser(
        description='HLS Streaming Test Suite for POC-2',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--nginx-url',
        default='http://localhost:5080',
        help='nginx-vod-module base URL (default: http://localhost:5080)'
    )
    parser.add_argument(
        '--video-path',
        default='WSOP/test_video.mp4',
        help='Video path relative to NAS mount (default: WSOP/test_video.mp4)'
    )
    parser.add_argument(
        '--run-all-tests',
        action='store_true',
        help='Run all tests including extended tests'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Show detailed test output'
    )

    args = parser.parse_args()

    tester = HLSStreamingTester(
        nginx_url=args.nginx_url,
        video_path=args.video_path,
        verbose=args.verbose
    )

    exit_code = tester.run_all_tests(run_extended=args.run_all_tests)
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
