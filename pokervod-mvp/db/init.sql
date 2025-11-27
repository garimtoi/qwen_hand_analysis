-- PokerVOD MVP Database Schema
-- PostgreSQL 16
-- 인코딩: UTF-8

-- Extension 활성화
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- 텍스트 검색 최적화

-- ================================================
-- 1. FILES 테이블 (영상 파일 메타데이터)
-- ================================================
CREATE TABLE files (
    id VARCHAR(200) PRIMARY KEY,
    nas_path TEXT NOT NULL UNIQUE,
    filename VARCHAR(500) NOT NULL,
    folder_path TEXT NOT NULL,

    -- 파일 정보
    size_bytes BIGINT,
    duration_sec FLOAT,
    resolution VARCHAR(20),  -- 예: 1920x1080
    codec VARCHAR(50),       -- 예: h264
    bitrate_kbps INT,
    fps FLOAT,

    -- 분석 상태
    analysis_status VARCHAR(20) DEFAULT 'pending',  -- pending, analyzing, completed, failed
    analysis_started_at TIMESTAMP,
    analysis_completed_at TIMESTAMP,
    analysis_error TEXT,
    hands_count INT DEFAULT 0,

    -- 메타데이터
    tournament_name VARCHAR(200),
    day_number INT,
    table_number INT,
    session_date DATE,

    -- 통계
    total_pot_bb FLOAT DEFAULT 0,
    avg_pot_bb FLOAT DEFAULT 0,
    biggest_pot_bb FLOAT DEFAULT 0,

    -- 타임스탬프
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    -- 인덱스
    CONSTRAINT check_analysis_status CHECK (analysis_status IN ('pending', 'analyzing', 'completed', 'failed'))
);

-- 인덱스
CREATE INDEX idx_files_folder ON files(folder_path);
CREATE INDEX idx_files_status ON files(analysis_status);
CREATE INDEX idx_files_tournament ON files(tournament_name);
CREATE INDEX idx_files_date ON files(session_date);
CREATE INDEX idx_files_filename ON files USING gin (filename gin_trgm_ops);  -- 전문 검색

-- ================================================
-- 2. HANDS 테이블 (핸드 데이터)
-- ================================================
CREATE TABLE hands (
    id VARCHAR(200) PRIMARY KEY,
    file_id VARCHAR(200) NOT NULL REFERENCES files(id) ON DELETE CASCADE,
    hand_number INT NOT NULL,

    -- 타임스탬프
    start_sec FLOAT NOT NULL,
    end_sec FLOAT NOT NULL,
    duration_sec FLOAT GENERATED ALWAYS AS (end_sec - start_sec) STORED,

    -- 게임 정보
    small_blind FLOAT,
    big_blind FLOAT,
    ante FLOAT DEFAULT 0,

    -- 플레이어 정보
    players_count INT,
    winner VARCHAR(100),
    loser VARCHAR(100),  -- 주요 패자 (올인 상황 등)

    -- 핸드 특성
    pot_size_bb FLOAT,
    is_all_in BOOLEAN DEFAULT FALSE,
    is_showdown BOOLEAN DEFAULT FALSE,
    is_bluff BOOLEAN DEFAULT FALSE,
    is_cooler BOOLEAN DEFAULT FALSE,  -- AA vs KK 등

    -- 하이라이트
    is_highlight BOOLEAN DEFAULT FALSE,
    highlight_score FLOAT DEFAULT 0,  -- 0-100
    highlight_reason TEXT,  -- 'big_pot', 'crazy_bluff', 'bad_beat' 등

    -- 액션 정보
    preflop_aggressor VARCHAR(100),
    final_aggressor VARCHAR(100),
    streets_played INT,  -- 1(preflop), 2(flop), 3(turn), 4(river)

    -- PHH 데이터 (전체 핸드 히스토리)
    phh_data JSONB,

    -- 검색용 플레이어 목록 (배열)
    players TEXT[],

    -- 타임스탬프
    created_at TIMESTAMP DEFAULT NOW(),

    -- 제약조건
    CONSTRAINT check_hand_number_positive CHECK (hand_number > 0),
    CONSTRAINT check_time_order CHECK (start_sec < end_sec),
    CONSTRAINT check_pot_positive CHECK (pot_size_bb IS NULL OR pot_size_bb >= 0),
    CONSTRAINT check_highlight_score CHECK (highlight_score >= 0 AND highlight_score <= 100)
);

-- 인덱스
CREATE INDEX idx_hands_file ON hands(file_id);
CREATE INDEX idx_hands_hand_number ON hands(file_id, hand_number);
CREATE INDEX idx_hands_time ON hands(start_sec, end_sec);
CREATE INDEX idx_hands_winner ON hands(winner);
CREATE INDEX idx_hands_highlight ON hands(highlight_score DESC) WHERE is_highlight = TRUE;
CREATE INDEX idx_hands_pot ON hands(pot_size_bb DESC NULLS LAST);
CREATE INDEX idx_hands_phh ON hands USING gin (phh_data);  -- JSONB 검색
CREATE INDEX idx_hands_players ON hands USING gin (players);  -- 배열 검색

-- ================================================
-- 3. PLAYERS 테이블 (플레이어 통계)
-- ================================================
CREATE TABLE players (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,

    -- 통계
    total_hands INT DEFAULT 0,
    total_won INT DEFAULT 0,
    total_lost INT DEFAULT 0,
    total_pot_bb FLOAT DEFAULT 0,
    avg_pot_bb FLOAT DEFAULT 0,
    biggest_pot_bb FLOAT DEFAULT 0,

    -- 플레이 스타일
    vpip_percent FLOAT,  -- Voluntarily Put $ In Pot
    pfr_percent FLOAT,   -- Pre-Flop Raise
    aggression_factor FLOAT,

    -- 하이라이트
    highlight_hands_count INT DEFAULT 0,

    -- 타임스탬프
    first_seen TIMESTAMP DEFAULT NOW(),
    last_seen TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 인덱스
CREATE INDEX idx_players_name ON players USING gin (name gin_trgm_ops);  -- 전문 검색
CREATE INDEX idx_players_hands ON players(total_hands DESC);

-- ================================================
-- 4. SEARCH_HISTORY 테이블 (검색 기록)
-- ================================================
CREATE TABLE search_history (
    id SERIAL PRIMARY KEY,
    query TEXT NOT NULL,
    filters JSONB,  -- 적용된 필터 (tournament, player 등)
    results_count INT,

    -- 사용자 정보 (MVP에서는 NULL 가능, 추후 인증 도입 시 활용)
    user_id VARCHAR(100),

    created_at TIMESTAMP DEFAULT NOW()
);

-- 인덱스
CREATE INDEX idx_search_query ON search_history USING gin (query gin_trgm_ops);
CREATE INDEX idx_search_created ON search_history(created_at DESC);

-- ================================================
-- 5. VIEW HISTORY 테이블 (시청 기록)
-- ================================================
CREATE TABLE view_history (
    id SERIAL PRIMARY KEY,
    file_id VARCHAR(200) NOT NULL REFERENCES files(id) ON DELETE CASCADE,

    -- 시청 정보
    last_position_sec FLOAT DEFAULT 0,
    progress_percent FLOAT GENERATED ALWAYS AS (
        CASE
            WHEN (SELECT duration_sec FROM files WHERE id = file_id) > 0
            THEN (last_position_sec / (SELECT duration_sec FROM files WHERE id = file_id)) * 100
            ELSE 0
        END
    ) STORED,

    -- 사용자 정보 (MVP에서는 NULL 가능)
    user_id VARCHAR(100),

    -- 타임스탬프
    started_at TIMESTAMP DEFAULT NOW(),
    last_watched_at TIMESTAMP DEFAULT NOW(),

    CONSTRAINT check_position_positive CHECK (last_position_sec >= 0)
);

-- 인덱스
CREATE INDEX idx_view_file ON view_history(file_id);
CREATE INDEX idx_view_user ON view_history(user_id);
CREATE INDEX idx_view_last_watched ON view_history(last_watched_at DESC);

-- ================================================
-- 6. TRIGGER: updated_at 자동 갱신
-- ================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_files_updated_at BEFORE UPDATE ON files
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_players_updated_at BEFORE UPDATE ON players
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ================================================
-- 7. FUNCTION: 핸드 통계 업데이트
-- ================================================
CREATE OR REPLACE FUNCTION update_file_stats()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' OR TG_OP = 'UPDATE' THEN
        UPDATE files SET
            hands_count = (SELECT COUNT(*) FROM hands WHERE file_id = NEW.file_id),
            total_pot_bb = (SELECT COALESCE(SUM(pot_size_bb), 0) FROM hands WHERE file_id = NEW.file_id),
            avg_pot_bb = (SELECT COALESCE(AVG(pot_size_bb), 0) FROM hands WHERE file_id = NEW.file_id),
            biggest_pot_bb = (SELECT COALESCE(MAX(pot_size_bb), 0) FROM hands WHERE file_id = NEW.file_id),
            updated_at = NOW()
        WHERE id = NEW.file_id;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE files SET
            hands_count = (SELECT COUNT(*) FROM hands WHERE file_id = OLD.file_id),
            total_pot_bb = (SELECT COALESCE(SUM(pot_size_bb), 0) FROM hands WHERE file_id = OLD.file_id),
            avg_pot_bb = (SELECT COALESCE(AVG(pot_size_bb), 0) FROM hands WHERE file_id = OLD.file_id),
            biggest_pot_bb = (SELECT COALESCE(MAX(pot_size_bb), 0) FROM hands WHERE file_id = OLD.file_id),
            updated_at = NOW()
        WHERE id = OLD.file_id;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_file_stats
    AFTER INSERT OR UPDATE OR DELETE ON hands
    FOR EACH ROW EXECUTE FUNCTION update_file_stats();

-- ================================================
-- 8. FUNCTION: 플레이어 통계 업데이트
-- ================================================
CREATE OR REPLACE FUNCTION update_player_stats()
RETURNS TRIGGER AS $$
DECLARE
    player_name TEXT;
BEGIN
    IF TG_OP = 'INSERT' OR TG_OP = 'UPDATE' THEN
        -- Winner 통계 업데이트
        IF NEW.winner IS NOT NULL THEN
            INSERT INTO players (name, total_hands, total_won, total_pot_bb, last_seen)
            VALUES (NEW.winner, 1, 1, COALESCE(NEW.pot_size_bb, 0), NOW())
            ON CONFLICT (name) DO UPDATE SET
                total_hands = players.total_hands + 1,
                total_won = players.total_won + 1,
                total_pot_bb = players.total_pot_bb + COALESCE(NEW.pot_size_bb, 0),
                avg_pot_bb = (players.total_pot_bb + COALESCE(NEW.pot_size_bb, 0)) / (players.total_hands + 1),
                biggest_pot_bb = GREATEST(players.biggest_pot_bb, COALESCE(NEW.pot_size_bb, 0)),
                last_seen = NOW();
        END IF;

        -- 모든 플레이어 통계 업데이트 (배열 기반)
        IF NEW.players IS NOT NULL THEN
            FOREACH player_name IN ARRAY NEW.players
            LOOP
                INSERT INTO players (name, total_hands, last_seen)
                VALUES (player_name, 1, NOW())
                ON CONFLICT (name) DO UPDATE SET
                    total_hands = players.total_hands + 1,
                    last_seen = NOW();
            END LOOP;
        END IF;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_player_stats
    AFTER INSERT OR UPDATE ON hands
    FOR EACH ROW EXECUTE FUNCTION update_player_stats();

-- ================================================
-- 9. 샘플 데이터 (개발용)
-- ================================================
-- 주석 처리: 프로덕션 환경에서는 제거
/*
INSERT INTO files (id, nas_path, filename, folder_path, duration_sec, resolution, analysis_status)
VALUES
    ('test-001', '/WSOP2024/Day1/table1.mp4', 'table1.mp4', '/WSOP2024/Day1', 7200, '1920x1080', 'completed'),
    ('test-002', '/WSOP2024/Day1/table2.mp4', 'table2.mp4', '/WSOP2024/Day1', 6800, '1920x1080', 'pending');
*/

-- ================================================
-- 10. 권한 설정
-- ================================================
-- pokervod 사용자에게 모든 테이블 권한 부여
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO pokervod;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO pokervod;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO pokervod;

-- ================================================
-- 완료 메시지
-- ================================================
DO $$
BEGIN
    RAISE NOTICE 'PokerVOD MVP Database initialized successfully!';
    RAISE NOTICE 'Tables created: files, hands, players, search_history, view_history';
    RAISE NOTICE 'Triggers enabled: auto update stats';
END $$;
