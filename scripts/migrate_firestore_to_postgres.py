"""
Firestore → PostgreSQL 마이그레이션 스크립트

Firestore의 PHH v3.0 핸드 데이터를 PostgreSQL hands 테이블로 마이그레이션합니다.

사용법:
    # 마이그레이션 미리보기 (Dry Run)
    python scripts/migrate_firestore_to_postgres.py --dry-run

    # 실제 마이그레이션 실행
    python scripts/migrate_firestore_to_postgres.py --execute

    # 특정 video_id만 마이그레이션
    python scripts/migrate_firestore_to_postgres.py --execute --video-id VIDEO_ID

    # 배치 크기 조정 (기본 100)
    python scripts/migrate_firestore_to_postgres.py --execute --batch-size 50

환경변수 요구사항:
    - GCP_PROJECT_ID: GCP 프로젝트 ID
    - GOOGLE_APPLICATION_CREDENTIALS: Firebase 서비스 계정 키 경로
    - DATABASE_URL: PostgreSQL 연결 문자열 (pokervod-api/.env)
"""

import asyncio
import argparse
import logging
import sys
import os
from typing import List, Dict, Optional, Any
from datetime import datetime
from dataclasses import dataclass

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Firestore imports
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

# PostgreSQL imports
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert

# Load environment variables
from dotenv import load_dotenv
load_dotenv()
load_dotenv('pokervod-api/.env')  # Load pokervod-api config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('migration.log')
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class MigrationResult:
    """마이그레이션 결과 데이터"""
    total_firestore_hands: int
    migrated_count: int
    skipped_count: int
    failed_count: int
    errors: List[Dict[str, str]]
    duration_sec: float


class FirestoreToPostgresMigrator:
    """Firestore → PostgreSQL 마이그레이션 클래스"""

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
            expire_on_commit=False,
            autocommit=False,
            autoflush=False
        )
        logger.info("PostgreSQL async engine initialized")

    async def fetch_firestore_hands(
        self,
        collection: str = "hands_phh",
        video_id: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict]:
        """
        Firestore에서 핸드 데이터 조회

        Args:
            collection: Firestore 컬렉션 이름 (기본: hands_phh)
            video_id: 특정 video_id만 조회 (선택)
            limit: 최대 조회 개수 (선택)

        Returns:
            핸드 데이터 리스트
        """
        logger.info(f"Fetching hands from Firestore collection: {collection}")

        hands_ref = self.firestore_client.collection(collection)

        # Video ID 필터링
        if video_id:
            query = hands_ref.where(filter=FieldFilter('_video_id', '==', video_id))
            logger.info(f"Filtering by video_id: {video_id}")
        else:
            query = hands_ref

        # Limit 적용
        if limit:
            query = query.limit(limit)

        # 데이터 조회
        docs = query.stream()
        hands = []

        for doc in docs:
            hand_data = doc.to_dict()
            hand_data['_firestore_doc_id'] = doc.id
            hands.append(hand_data)

        logger.info(f"Fetched {len(hands)} hands from Firestore")
        return hands

    def transform_hand(self, firestore_hand: Dict) -> Dict:
        """
        Firestore 포맷 → PostgreSQL 포맷 변환

        Firestore PHH v3.0 필드:
            - hand_id, hand (hand_number)
            - _video_id, _start_sec, _end_sec, _duration_sec
            - _winner, _win_method
            - _board_cards, _confidence
            - players[] (player names)
            - actions[] (PHH notation)
            - starting_stacks[], finishing_stacks[]
            - variant, antes, blinds_or_straddles

        PostgreSQL hands 테이블 필드:
            - id (phh_hand_id), video_id, hand_number
            - start_sec, end_sec
            - winner, pot_size_bb
            - is_all_in, is_showdown, is_highlight, highlight_score
            - hand_type, players_involved[], action_summary
            - board_cards, phh_data (JSONB)

        Args:
            firestore_hand: Firestore PHH 데이터

        Returns:
            PostgreSQL 호환 딕셔너리
        """
        # PHH 데이터 전체를 JSONB에 저장
        phh_data = firestore_hand.copy()

        # 기본 필드 추출
        hand_id = firestore_hand.get('hand_id')
        video_id = firestore_hand.get('_video_id')
        hand_number = firestore_hand.get('hand')

        # 타임코드
        start_sec = firestore_hand.get('_start_sec', 0.0)
        end_sec = firestore_hand.get('_end_sec', 0.0)

        # 결과
        winner = firestore_hand.get('_winner')
        pot_size_bb = self._calculate_pot_size_bb(firestore_hand)

        # 플레이어 목록
        players_involved = firestore_hand.get('players', [])

        # 보드 카드
        board_cards_list = firestore_hand.get('_board_cards', [])
        board_cards = ' '.join(board_cards_list) if board_cards_list else None

        # 분류 플래그
        is_all_in = self._is_all_in(firestore_hand)
        is_showdown = self._is_showdown(firestore_hand)

        # 하이라이트 점수 계산
        highlight_score = self._calculate_highlight_score(firestore_hand)
        is_highlight = highlight_score >= 0.7

        # 핸드 타입 분류 (휴리스틱)
        hand_type = self._classify_hand_type(firestore_hand)

        # 액션 요약
        action_summary = self._generate_action_summary(firestore_hand)

        return {
            'id': hand_id,
            'video_id': video_id,
            'hand_number': hand_number,
            'start_sec': start_sec,
            'end_sec': end_sec,
            'winner': winner,
            'pot_size_bb': pot_size_bb,
            'is_all_in': is_all_in,
            'is_showdown': is_showdown,
            'is_highlight': is_highlight,
            'highlight_score': highlight_score,
            'hand_type': hand_type,
            'players_involved': players_involved,
            'action_summary': action_summary,
            'board_cards': board_cards,
            'phh_data': phh_data,
        }

    def _calculate_pot_size_bb(self, hand: Dict) -> Optional[float]:
        """
        팟 사이즈 계산 (Big Blind 단위)

        PHH 데이터에서 starting_stacks와 finishing_stacks 차이로 계산

        Args:
            hand: PHH 핸드 데이터

        Returns:
            팟 사이즈 (BB) 또는 None
        """
        starting_stacks = hand.get('starting_stacks', [])
        finishing_stacks = hand.get('finishing_stacks', [])
        blinds_or_straddles = hand.get('blinds_or_straddles', [])

        if not starting_stacks or not finishing_stacks:
            return None

        # Big blind 추출 (보통 두 번째 값)
        big_blind = blinds_or_straddles[1] if len(blinds_or_straddles) >= 2 else 100

        # 총 팟 = 시작 스택 합계 - 종료 스택 합계
        total_chips_in = sum(starting_stacks) - sum(finishing_stacks)

        # BB 단위로 변환
        pot_bb = total_chips_in / big_blind if big_blind > 0 else None

        return round(pot_bb, 2) if pot_bb else None

    def _is_all_in(self, hand: Dict) -> bool:
        """올인 핸드 여부 판단"""
        actions = hand.get('actions', [])

        # PHH notation에서 'cbr' 액션 중 스택 전체를 베팅한 경우
        # 또는 태그에 'all_in' 포함
        tags = hand.get('_tags', [])
        if 'all_in' in tags or 'allin' in tags:
            return True

        # starting_stacks와 finishing_stacks 비교
        starting = hand.get('starting_stacks', [])
        finishing = hand.get('finishing_stacks', [])

        if starting and finishing:
            # 누군가 0으로 떨어진 경우
            for i, finish_stack in enumerate(finishing):
                if finish_stack == 0 and starting[i] > 0:
                    return True

        return False

    def _is_showdown(self, hand: Dict) -> bool:
        """쇼다운 여부 판단"""
        # _board_cards가 5장인 경우 (리버까지 진행)
        board_cards = hand.get('_board_cards', [])
        if len(board_cards) >= 5:
            return True

        # 태그에 'showdown' 포함
        tags = hand.get('_tags', [])
        if 'showdown' in tags:
            return True

        return False

    def _calculate_highlight_score(self, hand: Dict) -> float:
        """
        하이라이트 점수 계산 (0.0 ~ 1.0)

        점수 기준:
        - 올인: +0.3
        - 쇼다운: +0.2
        - 큰 팟 (100+ BB): +0.3
        - 중간 팟 (50-100 BB): +0.2
        - 작은 팟 (20-50 BB): +0.1
        """
        score = 0.0

        # 올인 보너스
        if self._is_all_in(hand):
            score += 0.3

        # 쇼다운 보너스
        if self._is_showdown(hand):
            score += 0.2

        # 팟 사이즈 보너스
        pot_bb = self._calculate_pot_size_bb(hand)
        if pot_bb:
            if pot_bb >= 100:
                score += 0.3
            elif pot_bb >= 50:
                score += 0.2
            elif pot_bb >= 20:
                score += 0.1

        # Confidence 가중치
        confidence = hand.get('_confidence', 1.0)
        score *= confidence

        return min(score, 1.0)

    def _classify_hand_type(self, hand: Dict) -> Optional[str]:
        """
        핸드 타입 분류 (휴리스틱)

        반환 가능한 값:
        - cooler
        - bluff
        - hero_call
        - bad_beat
        - set_over_set
        - None (분류 불가)
        """
        # 태그 기반 분류
        tags = hand.get('_tags', [])

        tag_mapping = {
            'cooler': 'cooler',
            'bluff': 'bluff',
            'hero_call': 'hero_call',
            'bad_beat': 'bad_beat',
            'set_over_set': 'set_over_set',
        }

        for tag_key, hand_type in tag_mapping.items():
            if tag_key in tags:
                return hand_type

        # 기본: None
        return None

    def _generate_action_summary(self, hand: Dict) -> Optional[str]:
        """
        액션 요약 생성 (예: "3-bet pot, BTN vs BB")

        간단한 요약만 제공 (추후 확장 가능)
        """
        players = hand.get('players', [])
        winner = hand.get('_winner')

        if not players or len(players) < 2:
            return None

        # 기본 포맷: "Player1 vs Player2"
        if len(players) == 2:
            return f"{players[0]} vs {players[1]}"
        else:
            return f"{len(players)}-way pot"

    async def insert_to_postgres(
        self,
        hands: List[Dict],
        batch_size: int = 100
    ) -> int:
        """
        PostgreSQL에 배치 삽입

        Args:
            hands: 변환된 핸드 데이터 리스트
            batch_size: 배치 크기

        Returns:
            삽입된 핸드 개수
        """
        logger.info(f"Inserting {len(hands)} hands to PostgreSQL (batch_size={batch_size})")

        inserted_count = 0
        failed_count = 0

        async with self.AsyncSessionLocal() as session:
            try:
                for i in range(0, len(hands), batch_size):
                    batch = hands[i:i + batch_size]

                    # Upsert using INSERT ON CONFLICT
                    stmt = insert(Hand.__table__).values(batch)
                    stmt = stmt.on_conflict_do_update(
                        index_elements=['id'],
                        set_={
                            'video_id': stmt.excluded.video_id,
                            'hand_number': stmt.excluded.hand_number,
                            'start_sec': stmt.excluded.start_sec,
                            'end_sec': stmt.excluded.end_sec,
                            'winner': stmt.excluded.winner,
                            'pot_size_bb': stmt.excluded.pot_size_bb,
                            'is_all_in': stmt.excluded.is_all_in,
                            'is_showdown': stmt.excluded.is_showdown,
                            'is_highlight': stmt.excluded.is_highlight,
                            'highlight_score': stmt.excluded.highlight_score,
                            'hand_type': stmt.excluded.hand_type,
                            'players_involved': stmt.excluded.players_involved,
                            'action_summary': stmt.excluded.action_summary,
                            'board_cards': stmt.excluded.board_cards,
                            'phh_data': stmt.excluded.phh_data,
                        }
                    )

                    await session.execute(stmt)
                    await session.commit()

                    inserted_count += len(batch)
                    logger.info(f"Inserted batch {i // batch_size + 1}: {len(batch)} hands")

            except Exception as e:
                await session.rollback()
                logger.error(f"Failed to insert batch: {str(e)}")
                failed_count += len(batch)
                raise

        logger.info(f"Successfully inserted {inserted_count} hands")
        return inserted_count

    async def migrate(
        self,
        dry_run: bool = True,
        video_id: Optional[str] = None,
        batch_size: int = 100,
        limit: Optional[int] = None
    ) -> MigrationResult:
        """
        전체 마이그레이션 실행

        Args:
            dry_run: True이면 실제 DB에 쓰지 않음 (기본: True)
            video_id: 특정 video_id만 마이그레이션 (선택)
            batch_size: PostgreSQL 배치 삽입 크기
            limit: Firestore에서 조회할 최대 개수 (테스트용)

        Returns:
            MigrationResult 객체
        """
        start_time = datetime.now()
        errors = []

        logger.info("=" * 80)
        logger.info("Firestore → PostgreSQL 마이그레이션 시작")
        logger.info(f"Mode: {'DRY RUN (미리보기)' if dry_run else 'EXECUTE (실행)'}")
        logger.info(f"Video ID filter: {video_id or 'ALL'}")
        logger.info(f"Batch size: {batch_size}")
        logger.info("=" * 80)

        try:
            # 1. Firestore에서 데이터 조회
            firestore_hands = await asyncio.to_thread(
                self.fetch_firestore_hands,
                collection="hands_phh",
                video_id=video_id,
                limit=limit
            )

            total_firestore_hands = len(firestore_hands)
            logger.info(f"Total Firestore hands: {total_firestore_hands}")

            # 2. 데이터 변환
            transformed_hands = []
            skipped_count = 0

            for hand in firestore_hands:
                try:
                    transformed = self.transform_hand(hand)

                    # 필수 필드 검증
                    if not transformed.get('id') or not transformed.get('video_id'):
                        logger.warning(f"Skipping hand (missing id or video_id): {hand.get('_firestore_doc_id')}")
                        skipped_count += 1
                        errors.append({
                            'hand_id': hand.get('hand_id', 'UNKNOWN'),
                            'error': 'Missing required fields (id or video_id)'
                        })
                        continue

                    transformed_hands.append(transformed)

                except Exception as e:
                    logger.error(f"Failed to transform hand {hand.get('hand_id')}: {str(e)}")
                    skipped_count += 1
                    errors.append({
                        'hand_id': hand.get('hand_id', 'UNKNOWN'),
                        'error': str(e)
                    })

            logger.info(f"Transformed {len(transformed_hands)} hands (skipped {skipped_count})")

            # 3. PostgreSQL 삽입
            migrated_count = 0
            failed_count = 0

            if not dry_run and transformed_hands:
                try:
                    migrated_count = await self.insert_to_postgres(
                        transformed_hands,
                        batch_size=batch_size
                    )
                except Exception as e:
                    logger.error(f"PostgreSQL insertion failed: {str(e)}")
                    failed_count = len(transformed_hands)
                    errors.append({
                        'stage': 'PostgreSQL insertion',
                        'error': str(e)
                    })
            else:
                logger.info("DRY RUN mode: Skipping PostgreSQL insertion")
                if transformed_hands:
                    logger.info(f"Sample transformed hand:\n{transformed_hands[0]}")

            # 4. 결과 요약
            duration = (datetime.now() - start_time).total_seconds()

            result = MigrationResult(
                total_firestore_hands=total_firestore_hands,
                migrated_count=migrated_count if not dry_run else 0,
                skipped_count=skipped_count,
                failed_count=failed_count,
                errors=errors,
                duration_sec=duration
            )

            logger.info("=" * 80)
            logger.info("마이그레이션 완료")
            logger.info(f"Total Firestore hands: {result.total_firestore_hands}")
            logger.info(f"Migrated: {result.migrated_count}")
            logger.info(f"Skipped: {result.skipped_count}")
            logger.info(f"Failed: {result.failed_count}")
            logger.info(f"Duration: {result.duration_sec:.2f}s")
            logger.info("=" * 80)

            return result

        except Exception as e:
            logger.error(f"Migration failed: {str(e)}")
            raise

    async def close(self):
        """리소스 정리"""
        await self.engine.dispose()
        logger.info("Database engine disposed")


# Import Hand model (after path setup)
try:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'pokervod-api')))
    from app.models.hand import Hand
except ImportError as e:
    logger.error(f"Failed to import Hand model: {str(e)}")
    logger.error("Make sure pokervod-api is set up correctly")
    sys.exit(1)


async def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(
        description="Firestore → PostgreSQL 마이그레이션",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='미리보기 모드 (실제 DB에 쓰지 않음)'
    )

    parser.add_argument(
        '--execute',
        action='store_true',
        help='실제 마이그레이션 실행'
    )

    parser.add_argument(
        '--video-id',
        type=str,
        help='특정 video_id만 마이그레이션'
    )

    parser.add_argument(
        '--batch-size',
        type=int,
        default=100,
        help='PostgreSQL 배치 삽입 크기 (기본: 100)'
    )

    parser.add_argument(
        '--limit',
        type=int,
        help='Firestore 조회 최대 개수 (테스트용)'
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
        logger.error("pokervod-api/.env 파일을 확인하세요")
        sys.exit(1)

    # Dry run 또는 execute 중 하나는 필수
    if not args.dry_run and not args.execute:
        logger.error("--dry-run 또는 --execute 옵션 중 하나를 선택하세요")
        parser.print_help()
        sys.exit(1)

    dry_run = not args.execute

    # 마이그레이션 실행
    migrator = FirestoreToPostgresMigrator(
        database_url=database_url,
        project_id=project_id
    )

    try:
        result = await migrator.migrate(
            dry_run=dry_run,
            video_id=args.video_id,
            batch_size=args.batch_size,
            limit=args.limit
        )

        # 에러 출력
        if result.errors:
            logger.warning(f"\n{len(result.errors)} errors occurred:")
            for error in result.errors[:10]:  # 최대 10개만 출력
                logger.warning(f"  - {error}")

        # 성공 여부 반환
        sys.exit(0 if result.failed_count == 0 else 1)

    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        sys.exit(1)

    finally:
        await migrator.close()


if __name__ == '__main__':
    asyncio.run(main())
