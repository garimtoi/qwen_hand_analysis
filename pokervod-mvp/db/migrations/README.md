# PostgreSQL 마이그레이션

## 개요

이 디렉토리는 PostgreSQL 데이터베이스 스키마 변경을 추적하는 마이그레이션 파일을 포함합니다.

## 마이그레이션 목록

| 버전 | 파일명 | 설명 | 적용일 |
|------|--------|------|--------|
| 001 | `001_initial_schema.sql` | 초기 스키마 (files, hands, players 등) | 2025-11-27 |
| 002 | `002_add_indexes.sql` | 성능 최적화 복합 인덱스 | 2025-11-27 |

## 마이그레이션 적용 방법

### 자동 적용 (권장)

Docker Compose 시작 시 `init.sql`이 자동으로 적용됩니다:

```bash
docker-compose up -d db
```

### 수동 적용

```bash
# 컨테이너 내부에서 실행
docker exec -it pokervod-db psql -U pokervod -d pokervod -f /docker-entrypoint-initdb.d/migrations/001_initial_schema.sql

# 로컬에서 실행 (PostgreSQL 클라이언트 필요)
psql -h localhost -U pokervod -d pokervod -f db/migrations/001_initial_schema.sql
```

### 적용 상태 확인

```sql
-- 마이그레이션 버전 확인
SELECT * FROM schema_migrations ORDER BY applied_at;

-- 테이블 목록 확인
\dt

-- 인덱스 목록 확인
\di
```

## 새 마이그레이션 작성 규칙

### 파일명 규칙

```
{버전번호}_{설명}.sql
```

예: `003_add_video_tags.sql`

### 템플릿

```sql
-- Migration: XXX_{description}.sql
-- Description: [상세 설명]
-- Date: YYYY-MM-DD
-- Version: X.Y.Z

-- Pre-check: 이전 마이그레이션 확인
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM schema_migrations WHERE version = '{이전버전}') THEN
        RAISE EXCEPTION 'Migration {이전버전} must be applied first';
    END IF;
END $$;

-- [여기에 변경 사항 작성]

-- Record migration
INSERT INTO schema_migrations (version, description)
VALUES ('{버전}', '{설명}')
ON CONFLICT (version) DO NOTHING;

-- 완료 메시지
DO $$
BEGIN
    RAISE NOTICE 'Migration XXX_{description}.sql applied successfully!';
END $$;
```

## 롤백

PostgreSQL은 기본적으로 트랜잭션 기반 마이그레이션을 지원합니다.

### 롤백 스크립트 작성 예시

```sql
-- Rollback: 003_add_video_tags.sql
BEGIN;

DROP TABLE IF EXISTS video_tags;
DELETE FROM schema_migrations WHERE version = '003';

COMMIT;
```

## 주의사항

1. **멱등성 (Idempotent)**: 모든 마이그레이션은 여러 번 실행해도 안전해야 합니다.
   - `CREATE TABLE IF NOT EXISTS`
   - `CREATE INDEX IF NOT EXISTS`
   - `ON CONFLICT DO NOTHING`

2. **순차 실행**: 마이그레이션은 반드시 버전 순서대로 실행되어야 합니다.

3. **데이터 백업**: 프로덕션 환경 적용 전 반드시 백업:
   ```bash
   docker exec pokervod-db pg_dump -U pokervod pokervod > backup_$(date +%Y%m%d_%H%M%S).sql
   ```

4. **트랜잭션 사용**: 복잡한 마이그레이션은 트랜잭션으로 묶기:
   ```sql
   BEGIN;
   -- 변경 사항
   COMMIT; -- 또는 ROLLBACK;
   ```

## 프로덕션 배포 체크리스트

- [ ] 로컬/개발 환경에서 테스트 완료
- [ ] 데이터베이스 백업 완료
- [ ] 마이그레이션 파일 리뷰 완료
- [ ] 롤백 계획 수립
- [ ] 점검 시간대 확인
- [ ] 모니터링 준비
- [ ] 마이그레이션 실행
- [ ] 애플리케이션 헬스체크
- [ ] 롤백 필요 시 즉시 실행

## 참고 자료

- [PostgreSQL 공식 문서](https://www.postgresql.org/docs/current/)
- [Database Migration Best Practices](https://www.liquibase.com/best-practices)
