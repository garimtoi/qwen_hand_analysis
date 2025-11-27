-- Migration: 001_initial_schema.sql
-- Description: Initial database schema setup for PokerVOD MVP
-- Date: 2025-11-27
-- Version: 0.1.0

-- This migration is automatically applied by init.sql
-- For manual application, run: psql -U pokervod -d pokervod -f 001_initial_schema.sql

-- Extension 활성화
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Schema version tracking table
CREATE TABLE IF NOT EXISTS schema_migrations (
    version VARCHAR(50) PRIMARY KEY,
    applied_at TIMESTAMP DEFAULT NOW(),
    description TEXT
);

INSERT INTO schema_migrations (version, description)
VALUES ('001', 'Initial schema with files, hands, players, search_history, view_history tables')
ON CONFLICT (version) DO NOTHING;

-- 완료 메시지
DO $$
BEGIN
    RAISE NOTICE 'Migration 001_initial_schema.sql applied successfully!';
END $$;
