"""
Auto-Scan and Analyze Script (PRD-0002, Task 4.1)

자동 스캔 & 배치 분석 스크립트
- 30분마다 GCS 미분석 영상 스캔
- 발견된 영상 자동 배치 분석 트리거
- 로깅 및 에러 핸들링
"""

import os
import sys
import time
import logging
import schedule
import asyncio
from datetime import datetime
from typing import List, Dict, Any

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.api.services.analysis_queue import get_analysis_queue

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('auto_scan.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class AutoScanService:
    """자동 스캔 & 분석 서비스"""

    def __init__(self, interval_minutes: int = 30):
        """
        Args:
            interval_minutes: 스캔 주기 (분 단위)
        """
        self.interval_minutes = interval_minutes
        self.queue = get_analysis_queue()
        self.last_scan_time: datetime | None = None
        self.scan_count = 0
        self.videos_queued = 0

    async def scan_and_analyze(self) -> Dict[str, Any]:
        """
        GCS 스캔 → 미분석 영상 발견 → 배치 분석 트리거

        Returns:
            Dict: {
                'scan_time': datetime,
                'unanalyzed_count': int,
                'batch_id': str | None,
                'success': bool,
                'error': str | None
            }
        """
        try:
            logger.info(f"[Scan #{self.scan_count + 1}] Starting auto-scan...")

            # 1. Scan unanalyzed videos
            unanalyzed = await self.queue.scan_unanalyzed_videos()

            if not unanalyzed:
                logger.info("[Scan] No unanalyzed videos found. Skipping.")
                self.last_scan_time = datetime.now()
                self.scan_count += 1
                return {
                    'scan_time': self.last_scan_time,
                    'unanalyzed_count': 0,
                    'batch_id': None,
                    'success': True,
                    'error': None
                }

            # 2. Queue batch analysis
            logger.info(f"[Scan] Found {len(unanalyzed)} unanalyzed videos. Queueing batch analysis...")

            batch_id = await self.queue.queue_batch_analysis(
                gcs_uris=unanalyzed,
                tournament_id='auto_scan',
                priority=0
            )

            self.videos_queued += len(unanalyzed)
            self.last_scan_time = datetime.now()
            self.scan_count += 1

            logger.info(f"[Scan] Batch created: {batch_id} ({len(unanalyzed)} videos)")

            return {
                'scan_time': self.last_scan_time,
                'unanalyzed_count': len(unanalyzed),
                'batch_id': batch_id,
                'success': True,
                'error': None
            }

        except Exception as e:
            error_msg = f"Auto-scan failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {
                'scan_time': datetime.now(),
                'unanalyzed_count': 0,
                'batch_id': None,
                'success': False,
                'error': error_msg
            }

    def run_scan_job(self):
        """스케줄러에서 호출되는 동기 래퍼"""
        try:
            result = asyncio.run(self.scan_and_analyze())

            if result['success']:
                logger.info(
                    f"[Stats] Total scans: {self.scan_count}, "
                    f"Total videos queued: {self.videos_queued}"
                )
            else:
                logger.error(f"[Error] {result['error']}")

        except Exception as e:
            logger.error(f"[Fatal] Scan job failed: {str(e)}", exc_info=True)

    def start(self):
        """자동 스캔 시작 (blocking)"""
        logger.info(f"[AutoScan] Starting auto-scan service (interval: {self.interval_minutes} minutes)")

        # Schedule job
        schedule.every(self.interval_minutes).minutes.do(self.run_scan_job)

        # Run immediately on start
        logger.info("[AutoScan] Running initial scan...")
        self.run_scan_job()

        # Run scheduler loop
        logger.info("[AutoScan] Scheduler started. Press Ctrl+C to stop.")
        try:
            while True:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("[AutoScan] Stopped by user.")

    async def run_once(self) -> Dict[str, Any]:
        """단일 스캔 실행 (테스트용)"""
        return await self.scan_and_analyze()


def main():
    """CLI 진입점"""
    import argparse

    parser = argparse.ArgumentParser(description='Auto-Scan GCS Videos and Queue Batch Analysis')
    parser.add_argument(
        '--interval',
        type=int,
        default=30,
        help='Scan interval in minutes (default: 30)'
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='Run once and exit (for testing)'
    )

    args = parser.parse_args()

    service = AutoScanService(interval_minutes=args.interval)

    if args.once:
        logger.info("[Mode] Running single scan (--once)")
        result = asyncio.run(service.run_once())
        logger.info(f"[Result] {result}")
        sys.exit(0 if result['success'] else 1)
    else:
        service.start()


if __name__ == '__main__':
    main()
