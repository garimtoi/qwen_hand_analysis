"""
마이그레이션 검증 스크립트

Firestore와 PostgreSQL 간 데이터 일관성을 검증합니다.

검증 항목:
1. 레코드 수 일치
2. 필수 필드 존재 여부
3. 데이터 무결성 (샘플링 비교)
4. 타임코드 범위 검증
5. PHH 데이터 포맷 검증

사용법:
    # 기본 검증 (샘플 100개)
    python scripts/verify_migration.py

    # 전체 검증
    python scripts/verify_migration.py --full

    # 특정 video_id 검증
    python scripts/verify_migration.py --video-id VIDEO_ID

    # 샘플 크기 조정
    python scripts/verify_migration.py --sample-size 50

환경변수 요구사항:
    - GCP_PROJECT_ID: GCP 프로젝트 ID
    - GOOGLE_APPLICATION_CREDENTIALS: Firebase 서비스 계정 키 경로
    - DATABASE_URL: PostgreSQL 연결 문자열
"""

import asyncio
import argparse
import logging
import sys
import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from collections import defaultdict
import random

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Firestore imports
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

# PostgreSQL imports
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, func, text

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
        logging.FileHandler('verification.log')
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class ValidationIssue:
    """검증 이슈"""
    hand_id: str
    issue_type: str  # 'missing', 'mismatch', 'invalid'
    field: Optional[str]
    expected: Optional[str]
    actual: Optional[str]
    severity: str  # 'critical', 'warning', 'info'


@dataclass
class VerificationResult:
    """검증 결과"""
    firestore_count: int
    postgres_count: int
    match: bool
    sample_size: int
    sample_passed: int
    sample_failed: int
    issues: List[ValidationIssue]
    postgres_only_ids: List[str]
    firestore_only_ids: List[str]


class MigrationVerifier:
    """마이그레이션 검증 클래스"""

    def __init__(self, database_url: str, project_id: str):
        """
        Args:
            database_url: PostgreSQL 연결 문자열
            project_id: GCP 프로젝트 ID
        """
        self.database_url = database_url
        self.project_id = project_id

        # Firestore client
        self.firestore_client = firestore.Client(project=project_id)
        logger.info(f"Firestore client initialized (project: {project_id})")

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

    async def count_firestore_hands(
        self,
        collection: str = "hands_phh",
        video_id: Optional[str] = None
    ) -> int:
        """
        Firestore 핸드 개수 조회

        Args:
            collection: 컬렉션 이름
            video_id: 특정 video_id 필터 (선택)

        Returns:
            핸드 개수
        """
        logger.info(f"Counting hands in Firestore collection: {collection}")

        hands_ref = self.firestore_client.collection(collection)

        if video_id:
            query = hands_ref.where(filter=FieldFilter('_video_id', '==', video_id))
        else:
            query = hands_ref

        # count() 메서드는 지원되지 않으므로 stream()으로 개수 세기
        count = sum(1 for _ in query.stream())

        logger.info(f"Firestore hands count: {count}")
        return count

    async def count_postgres_hands(
        self,
        video_id: Optional[str] = None
    ) -> int:
        """
        PostgreSQL 핸드 개수 조회

        Args:
            video_id: 특정 video_id 필터 (선택)

        Returns:
            핸드 개수
        """
        logger.info("Counting hands in PostgreSQL")

        async with self.AsyncSessionLocal() as session:
            if video_id:
                query = select(func.count(Hand.id)).where(Hand.video_id == video_id)
            else:
                query = select(func.count(Hand.id))

            result = await session.execute(query)
            count = result.scalar()

        logger.info(f"PostgreSQL hands count: {count}")
        return count

    async def get_firestore_hand_ids(
        self,
        collection: str = "hands_phh",
        video_id: Optional[str] = None
    ) -> List[str]:
        """Firestore 핸드 ID 목록 조회"""
        hands_ref = self.firestore_client.collection(collection)

        if video_id:
            query = hands_ref.where(filter=FieldFilter('_video_id', '==', video_id))
        else:
            query = hands_ref

        hand_ids = [doc.get('hand_id') for doc in query.stream()]
        return hand_ids

    async def get_postgres_hand_ids(
        self,
        video_id: Optional[str] = None
    ) -> List[str]:
        """PostgreSQL 핸드 ID 목록 조회"""
        async with self.AsyncSessionLocal() as session:
            if video_id:
                query = select(Hand.id).where(Hand.video_id == video_id)
            else:
                query = select(Hand.id)

            result = await session.execute(query)
            hand_ids = [row[0] for row in result.fetchall()]

        return hand_ids

    async def get_firestore_hand(self, hand_id: str, collection: str = "hands_phh") -> Optional[Dict]:
        """Firestore에서 핸드 데이터 조회"""
        hands_ref = self.firestore_client.collection(collection)
        query = hands_ref.where(filter=FieldFilter('hand_id', '==', hand_id)).limit(1)

        docs = list(query.stream())
        if docs:
            return docs[0].to_dict()
        return None

    async def get_postgres_hand(self, hand_id: str) -> Optional[Dict]:
        """PostgreSQL에서 핸드 데이터 조회"""
        async with self.AsyncSessionLocal() as session:
            query = select(Hand).where(Hand.id == hand_id)
            result = await session.execute(query)
            hand = result.scalar_one_or_none()

            if hand:
                return hand.to_dict()
            return None

    def validate_hand_data(
        self,
        hand_id: str,
        firestore_hand: Dict,
        postgres_hand: Dict
    ) -> List[ValidationIssue]:
        """
        핸드 데이터 검증

        Args:
            hand_id: 핸드 ID
            firestore_hand: Firestore 핸드 데이터
            postgres_hand: PostgreSQL 핸드 데이터

        Returns:
            발견된 이슈 리스트
        """
        issues = []

        # 1. 필수 필드 존재 여부
        required_fields = ['video_id', 'hand_number', 'start_sec', 'end_sec']

        for field in required_fields:
            pg_field = field
            fs_field = f'_{field}' if field != 'hand_number' else 'hand'

            if field == 'hand_number':
                fs_value = firestore_hand.get('hand')
            else:
                fs_value = firestore_hand.get(f'_{field}')

            pg_value = postgres_hand.get(field)

            if pg_value is None:
                issues.append(ValidationIssue(
                    hand_id=hand_id,
                    issue_type='missing',
                    field=field,
                    expected=str(fs_value),
                    actual=None,
                    severity='critical'
                ))

        # 2. 데이터 값 일치 여부
        # video_id
        fs_video_id = firestore_hand.get('_video_id')
        pg_video_id = postgres_hand.get('video_id')
        if fs_video_id != pg_video_id:
            issues.append(ValidationIssue(
                hand_id=hand_id,
                issue_type='mismatch',
                field='video_id',
                expected=fs_video_id,
                actual=pg_video_id,
                severity='critical'
            ))

        # hand_number
        fs_hand_num = firestore_hand.get('hand')
        pg_hand_num = postgres_hand.get('hand_number')
        if fs_hand_num != pg_hand_num:
            issues.append(ValidationIssue(
                hand_id=hand_id,
                issue_type='mismatch',
                field='hand_number',
                expected=str(fs_hand_num),
                actual=str(pg_hand_num),
                severity='critical'
            ))

        # start_sec / end_sec (허용 오차 0.1초)
        fs_start = firestore_hand.get('_start_sec', 0.0)
        pg_start = postgres_hand.get('start_sec', 0.0)
        if abs(fs_start - pg_start) > 0.1:
            issues.append(ValidationIssue(
                hand_id=hand_id,
                issue_type='mismatch',
                field='start_sec',
                expected=f"{fs_start:.2f}",
                actual=f"{pg_start:.2f}",
                severity='warning'
            ))

        fs_end = firestore_hand.get('_end_sec', 0.0)
        pg_end = postgres_hand.get('end_sec', 0.0)
        if abs(fs_end - pg_end) > 0.1:
            issues.append(ValidationIssue(
                hand_id=hand_id,
                issue_type='mismatch',
                field='end_sec',
                expected=f"{fs_end:.2f}",
                actual=f"{pg_end:.2f}",
                severity='warning'
            ))

        # 3. PHH 데이터 존재 여부
        pg_phh_data = postgres_hand.get('phh_data')
        if not pg_phh_data:
            issues.append(ValidationIssue(
                hand_id=hand_id,
                issue_type='missing',
                field='phh_data',
                expected='PHH data',
                actual=None,
                severity='warning'
            ))

        # 4. 타임코드 유효성
        if pg_start >= pg_end:
            issues.append(ValidationIssue(
                hand_id=hand_id,
                issue_type='invalid',
                field='timecode',
                expected='start_sec < end_sec',
                actual=f'{pg_start} >= {pg_end}',
                severity='critical'
            ))

        return issues

    async def verify_sample_data(
        self,
        sample_size: int = 100,
        video_id: Optional[str] = None
    ) -> Tuple[int, int, List[ValidationIssue]]:
        """
        샘플 데이터 검증

        Args:
            sample_size: 샘플 크기
            video_id: 특정 video_id 필터 (선택)

        Returns:
            (passed_count, failed_count, issues)
        """
        logger.info(f"Validating sample data (size={sample_size})")

        # Firestore 핸드 ID 목록 조회
        fs_hand_ids = await asyncio.to_thread(
            self.get_firestore_hand_ids,
            video_id=video_id
        )

        # 샘플 선택
        if len(fs_hand_ids) > sample_size:
            sample_ids = random.sample(fs_hand_ids, sample_size)
        else:
            sample_ids = fs_hand_ids

        logger.info(f"Selected {len(sample_ids)} hands for validation")

        passed_count = 0
        failed_count = 0
        all_issues = []

        for hand_id in sample_ids:
            # Firestore 데이터 조회
            fs_hand = await asyncio.to_thread(
                self.get_firestore_hand,
                hand_id
            )

            # PostgreSQL 데이터 조회
            pg_hand = await self.get_postgres_hand(hand_id)

            if not fs_hand:
                logger.warning(f"Hand not found in Firestore: {hand_id}")
                failed_count += 1
                all_issues.append(ValidationIssue(
                    hand_id=hand_id,
                    issue_type='missing',
                    field='firestore',
                    expected='Hand data',
                    actual=None,
                    severity='critical'
                ))
                continue

            if not pg_hand:
                logger.warning(f"Hand not found in PostgreSQL: {hand_id}")
                failed_count += 1
                all_issues.append(ValidationIssue(
                    hand_id=hand_id,
                    issue_type='missing',
                    field='postgres',
                    expected='Hand data',
                    actual=None,
                    severity='critical'
                ))
                continue

            # 데이터 검증
            issues = self.validate_hand_data(hand_id, fs_hand, pg_hand)

            if issues:
                failed_count += 1
                all_issues.extend(issues)
            else:
                passed_count += 1

        logger.info(f"Sample validation complete: {passed_count} passed, {failed_count} failed")
        return passed_count, failed_count, all_issues

    async def verify(
        self,
        full: bool = False,
        sample_size: int = 100,
        video_id: Optional[str] = None
    ) -> VerificationResult:
        """
        전체 검증 실행

        Args:
            full: 전체 검증 여부 (샘플이 아닌 전체 비교)
            sample_size: 샘플 크기
            video_id: 특정 video_id 필터 (선택)

        Returns:
            VerificationResult 객체
        """
        logger.info("=" * 80)
        logger.info("마이그레이션 검증 시작")
        logger.info(f"Mode: {'FULL' if full else f'SAMPLE (size={sample_size})'}")
        logger.info(f"Video ID filter: {video_id or 'ALL'}")
        logger.info("=" * 80)

        # 1. 레코드 수 비교
        firestore_count = await asyncio.to_thread(
            self.count_firestore_hands,
            video_id=video_id
        )

        postgres_count = await self.count_postgres_hands(video_id=video_id)

        count_match = (firestore_count == postgres_count)

        logger.info(f"Firestore count: {firestore_count}")
        logger.info(f"PostgreSQL count: {postgres_count}")
        logger.info(f"Count match: {count_match}")

        # 2. ID 목록 비교 (차집합)
        fs_ids = set(await asyncio.to_thread(
            self.get_firestore_hand_ids,
            video_id=video_id
        ))
        pg_ids = set(await self.get_postgres_hand_ids(video_id=video_id))

        postgres_only = list(pg_ids - fs_ids)
        firestore_only = list(fs_ids - pg_ids)

        if postgres_only:
            logger.warning(f"PostgreSQL에만 있는 핸드: {len(postgres_only)}개")
            logger.warning(f"  Examples: {postgres_only[:5]}")

        if firestore_only:
            logger.warning(f"Firestore에만 있는 핸드: {len(firestore_only)}개")
            logger.warning(f"  Examples: {firestore_only[:5]}")

        # 3. 샘플 데이터 검증
        if full:
            actual_sample_size = len(fs_ids)
        else:
            actual_sample_size = min(sample_size, len(fs_ids))

        passed, failed, issues = await self.verify_sample_data(
            sample_size=actual_sample_size,
            video_id=video_id
        )

        # 4. 결과 요약
        result = VerificationResult(
            firestore_count=firestore_count,
            postgres_count=postgres_count,
            match=count_match and not postgres_only and not firestore_only,
            sample_size=actual_sample_size,
            sample_passed=passed,
            sample_failed=failed,
            issues=issues,
            postgres_only_ids=postgres_only,
            firestore_only_ids=firestore_only
        )

        # 5. 이슈 분류
        critical_issues = [i for i in issues if i.severity == 'critical']
        warning_issues = [i for i in issues if i.severity == 'warning']

        logger.info("=" * 80)
        logger.info("검증 결과 요약")
        logger.info(f"Record count match: {count_match}")
        logger.info(f"Sample validation: {passed}/{actual_sample_size} passed")
        logger.info(f"Critical issues: {len(critical_issues)}")
        logger.info(f"Warning issues: {len(warning_issues)}")
        logger.info(f"PostgreSQL-only hands: {len(postgres_only)}")
        logger.info(f"Firestore-only hands: {len(firestore_only)}")
        logger.info("=" * 80)

        # 6. 이슈 상세 출력 (최대 20개)
        if critical_issues:
            logger.warning("\nCritical Issues (최대 20개):")
            for issue in critical_issues[:20]:
                logger.warning(
                    f"  [{issue.hand_id}] {issue.issue_type} - {issue.field}: "
                    f"expected={issue.expected}, actual={issue.actual}"
                )

        if warning_issues and len(critical_issues) < 20:
            logger.warning("\nWarning Issues (최대 10개):")
            for issue in warning_issues[:10]:
                logger.warning(
                    f"  [{issue.hand_id}] {issue.issue_type} - {issue.field}: "
                    f"expected={issue.expected}, actual={issue.actual}"
                )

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
        description="마이그레이션 검증",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        '--full',
        action='store_true',
        help='전체 검증 (모든 핸드 비교)'
    )

    parser.add_argument(
        '--sample-size',
        type=int,
        default=100,
        help='샘플 크기 (기본: 100)'
    )

    parser.add_argument(
        '--video-id',
        type=str,
        help='특정 video_id만 검증'
    )

    args = parser.parse_args()

    # 환경변수 확인
    project_id = os.getenv('GCP_PROJECT_ID')
    database_url = os.getenv('DATABASE_URL')

    if not project_id:
        logger.error("GCP_PROJECT_ID 환경변수가 설정되지 않았습니다")
        sys.exit(1)

    if not database_url:
        logger.error("DATABASE_URL 환경변수가 설정되지 않았습니다")
        sys.exit(1)

    # 검증 실행
    verifier = MigrationVerifier(
        database_url=database_url,
        project_id=project_id
    )

    try:
        result = await verifier.verify(
            full=args.full,
            sample_size=args.sample_size,
            video_id=args.video_id
        )

        # 성공 여부 판단
        success = (
            result.match and
            result.sample_failed == 0 and
            len(result.postgres_only_ids) == 0 and
            len(result.firestore_only_ids) == 0
        )

        if success:
            logger.info("\n✅ 검증 성공: 모든 검사 통과")
            sys.exit(0)
        else:
            logger.error("\n❌ 검증 실패: 이슈가 발견되었습니다")
            sys.exit(1)

    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        sys.exit(1)

    finally:
        await verifier.close()


if __name__ == '__main__':
    asyncio.run(main())
