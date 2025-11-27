"""
마이그레이션 롤백 스크립트

PostgreSQL에서 마이그레이션된 핸드 데이터를 삭제합니다.
(Firestore 데이터는 유지)

사용법:
    # 롤백 미리보기 (Dry Run)
    python scripts/rollback_migration.py --dry-run

    # 실제 롤백 실행
    python scripts/rollback_migration.py --execute

    # 특정 video_id만 롤백
    python scripts/rollback_migration.py --execute --video-id VIDEO_ID

    # 특정 날짜 이후 마이그레이션된 핸드만 롤백
    python scripts/rollback_migration.py --execute --after 2025-11-27

주의사항:
    - 이 스크립트는 PostgreSQL 데이터만 삭제합니다
    - Firestore 데이터는 영향받지 않습니다
    - --execute 플래그 없이는 실제 삭제가 수행되지 않습니다

환경변수 요구사항:
    - DATABASE_URL: PostgreSQL 연결 문자열
"""

import asyncio
import argparse
import logging
import sys
import os
from typing import Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# PostgreSQL imports
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, delete, func, and_

# Load environment variables
from dotenv import load_dotenv
load_dotenv()
load_dotenv('pokervod-api/.env')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('rollback.log')
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class RollbackResult:
    """롤백 결과"""
    total_hands_before: int
    deleted_count: int
    total_hands_after: int
    dry_run: bool
    duration_sec: float


class MigrationRollback:
    """마이그레이션 롤백 클래스"""

    def __init__(self, database_url: str):
        """
        Args:
            database_url: PostgreSQL 연결 문자열
        """
        self.database_url = database_url

        # PostgreSQL async engine
        self.engine = create_async_engine(
            database_url,
            echo=False,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True
        )
        self.AsyncSessionLocal = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        logger.info("PostgreSQL async engine initialized")

    async def count_hands(
        self,
        video_id: Optional[str] = None,
        after_date: Optional[datetime] = None
    ) -> int:
        """
        PostgreSQL 핸드 개수 조회

        Args:
            video_id: 특정 video_id 필터 (선택)
            after_date: 특정 날짜 이후 생성된 핸드만 (선택)

        Returns:
            핸드 개수
        """
        async with self.AsyncSessionLocal() as session:
            query = select(func.count(Hand.id))

            conditions = []
            if video_id:
                conditions.append(Hand.video_id == video_id)
            if after_date:
                conditions.append(Hand.created_at >= after_date)

            if conditions:
                query = query.where(and_(*conditions))

            result = await session.execute(query)
            count = result.scalar()

        return count

    async def get_hand_ids_to_delete(
        self,
        video_id: Optional[str] = None,
        after_date: Optional[datetime] = None
    ) -> List[str]:
        """
        삭제할 핸드 ID 목록 조회

        Args:
            video_id: 특정 video_id 필터 (선택)
            after_date: 특정 날짜 이후 생성된 핸드만 (선택)

        Returns:
            삭제할 핸드 ID 리스트
        """
        async with self.AsyncSessionLocal() as session:
            query = select(Hand.id)

            conditions = []
            if video_id:
                conditions.append(Hand.video_id == video_id)
            if after_date:
                conditions.append(Hand.created_at >= after_date)

            if conditions:
                query = query.where(and_(*conditions))

            result = await session.execute(query)
            hand_ids = [row[0] for row in result.fetchall()]

        return hand_ids

    async def delete_hands(
        self,
        video_id: Optional[str] = None,
        after_date: Optional[datetime] = None,
        batch_size: int = 500
    ) -> int:
        """
        PostgreSQL에서 핸드 삭제

        Args:
            video_id: 특정 video_id 필터 (선택)
            after_date: 특정 날짜 이후 생성된 핸드만 (선택)
            batch_size: 배치 크기

        Returns:
            삭제된 핸드 개수
        """
        logger.info("Deleting hands from PostgreSQL")

        # 삭제할 핸드 ID 목록 조회
        hand_ids = await self.get_hand_ids_to_delete(video_id, after_date)
        total_to_delete = len(hand_ids)

        if total_to_delete == 0:
            logger.info("No hands to delete")
            return 0

        logger.info(f"Total hands to delete: {total_to_delete}")

        deleted_count = 0

        async with self.AsyncSessionLocal() as session:
            # 배치 삭제
            for i in range(0, total_to_delete, batch_size):
                batch = hand_ids[i:i + batch_size]

                stmt = delete(Hand).where(Hand.id.in_(batch))
                result = await session.execute(stmt)
                await session.commit()

                deleted_count += result.rowcount
                logger.info(f"Deleted batch {i // batch_size + 1}: {result.rowcount} hands")

        logger.info(f"Total deleted: {deleted_count} hands")
        return deleted_count

    async def rollback(
        self,
        dry_run: bool = True,
        video_id: Optional[str] = None,
        after_date: Optional[datetime] = None,
        batch_size: int = 500
    ) -> RollbackResult:
        """
        전체 롤백 실행

        Args:
            dry_run: True이면 실제 삭제하지 않음 (기본: True)
            video_id: 특정 video_id만 롤백 (선택)
            after_date: 특정 날짜 이후 마이그레이션된 핸드만 롤백 (선택)
            batch_size: 삭제 배치 크기

        Returns:
            RollbackResult 객체
        """
        start_time = datetime.now()

        logger.info("=" * 80)
        logger.info("마이그레이션 롤백 시작")
        logger.info(f"Mode: {'DRY RUN (미리보기)' if dry_run else 'EXECUTE (실행)'}")
        logger.info(f"Video ID filter: {video_id or 'ALL'}")
        logger.info(f"After date filter: {after_date or 'NONE'}")
        logger.info(f"Batch size: {batch_size}")
        logger.info("=" * 80)

        # 롤백 전 개수
        hands_before = await self.count_hands(video_id, after_date)
        logger.info(f"Hands before rollback: {hands_before}")

        # 삭제 실행
        deleted_count = 0
        if not dry_run:
            # 사용자 확인
            logger.warning("⚠️  WARNING: This will permanently delete hands from PostgreSQL!")
            logger.warning(f"⚠️  {hands_before} hands will be deleted.")
            logger.warning("⚠️  Firestore data will NOT be affected.")

            # 5초 대기
            logger.warning("⚠️  Starting deletion in 5 seconds... (Ctrl+C to cancel)")
            await asyncio.sleep(5)

            deleted_count = await self.delete_hands(video_id, after_date, batch_size)
        else:
            logger.info("DRY RUN mode: Skipping deletion")
            logger.info(f"Would delete {hands_before} hands")

        # 롤백 후 개수
        hands_after = await self.count_hands(video_id, after_date)
        logger.info(f"Hands after rollback: {hands_after}")

        # 결과 요약
        duration = (datetime.now() - start_time).total_seconds()

        result = RollbackResult(
            total_hands_before=hands_before,
            deleted_count=deleted_count,
            total_hands_after=hands_after,
            dry_run=dry_run,
            duration_sec=duration
        )

        logger.info("=" * 80)
        logger.info("롤백 완료")
        logger.info(f"Hands before: {result.total_hands_before}")
        logger.info(f"Deleted: {result.deleted_count}")
        logger.info(f"Hands after: {result.total_hands_after}")
        logger.info(f"Duration: {result.duration_sec:.2f}s")
        logger.info("=" * 80)

        return result

    async def close(self):
        """리소스 정리"""
        await self.engine.dispose()
        logger.info("Database engine disposed")


# Import Hand model
try:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'pokervod-api')))
    from app.models.hand import Hand
except ImportError as e:
    logger.error(f"Failed to import Hand model: {str(e)}")
    sys.exit(1)


async def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(
        description="마이그레이션 롤백",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='미리보기 모드 (실제 삭제하지 않음)'
    )

    parser.add_argument(
        '--execute',
        action='store_true',
        help='실제 롤백 실행'
    )

    parser.add_argument(
        '--video-id',
        type=str,
        help='특정 video_id만 롤백'
    )

    parser.add_argument(
        '--after',
        type=str,
        help='특정 날짜 이후 마이그레이션된 핸드만 롤백 (YYYY-MM-DD)'
    )

    parser.add_argument(
        '--batch-size',
        type=int,
        default=500,
        help='삭제 배치 크기 (기본: 500)'
    )

    args = parser.parse_args()

    # 환경변수 확인
    database_url = os.getenv('DATABASE_URL')

    if not database_url:
        logger.error("DATABASE_URL 환경변수가 설정되지 않았습니다")
        sys.exit(1)

    # Dry run 또는 execute 중 하나는 필수
    if not args.dry_run and not args.execute:
        logger.error("--dry-run 또는 --execute 옵션 중 하나를 선택하세요")
        parser.print_help()
        sys.exit(1)

    dry_run = not args.execute

    # 날짜 파싱
    after_date = None
    if args.after:
        try:
            after_date = datetime.strptime(args.after, '%Y-%m-%d')
        except ValueError:
            logger.error(f"Invalid date format: {args.after}. Use YYYY-MM-DD")
            sys.exit(1)

    # 롤백 실행
    rollback = MigrationRollback(database_url=database_url)

    try:
        result = await rollback.rollback(
            dry_run=dry_run,
            video_id=args.video_id,
            after_date=after_date,
            batch_size=args.batch_size
        )

        # 성공 여부 반환
        if dry_run:
            sys.exit(0)
        else:
            # 실행 모드에서는 삭제된 개수가 예상과 일치하는지 확인
            expected_deleted = result.total_hands_before
            actual_deleted = result.deleted_count

            if expected_deleted == actual_deleted:
                logger.info("✅ 롤백 성공")
                sys.exit(0)
            else:
                logger.error(f"❌ 롤백 불일치: expected={expected_deleted}, actual={actual_deleted}")
                sys.exit(1)

    except KeyboardInterrupt:
        logger.warning("\n⚠️  Rollback cancelled by user")
        sys.exit(130)

    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        sys.exit(1)

    finally:
        await rollback.close()


if __name__ == '__main__':
    asyncio.run(main())
