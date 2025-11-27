-- PostgreSQL OTT Platform Initialization Script
-- This runs before schema.sql

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Set timezone
SET timezone = 'Asia/Seoul';

-- Grant permissions (for pokervod user created by Docker)
-- Note: User is already created by Docker via POSTGRES_USER env var
