# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2025-01-19

### Added

- **Firestore Integration** [PRD-0001]
  - `FirestoreService` class with complete CRUD operations for videos, hands, and players
  - Dual-write pattern: writes to both in-memory and Firestore simultaneously
  - Three read modes for flexible migration:
    - Mode 1: In-memory only (`ENABLE_FIRESTORE=false`)
    - Mode 2: Dual-write with in-memory reads (`ENABLE_FIRESTORE=true`, `FIRESTORE_PRIORITY=false`)
    - Mode 3: Dual-write with Firestore-priority reads (`ENABLE_FIRESTORE=true`, `FIRESTORE_PRIORITY=true`)
  - Automatic retry logic with exponential backoff (3 attempts, 2^n second backoff)
  - Batch operations supporting 500+ document limit handling
  - Graceful fallback: continues with in-memory storage on Firestore failures
  - Environment-controlled integration (no code changes needed to enable/disable)

- **BB Notation Standardization** [PRD-0001]
  - Unified chip display format: `{chips} ({bb} bb)` (e.g., "1500 (15 bb)")
  - Computed fields for all monetary values (pot size, stack size, action amounts)
  - Applied to all Pydantic schemas: `Hand`, `Player`, `PlayerAction`, and flat variants
  - Improved readability for poker analysis and hand review

- **Data Persistence** [PRD-0001]
  - Jobs survive server restarts via Firestore storage
  - Historical data retention for analytics and review
  - Video metadata storage (file path, size, status, timestamps)
  - Hand-level data storage with player actions and board states
  - Player statistics tracking across multiple videos

- **Comprehensive Testing** [PRD-0001]
  - 74 total tests with 80%+ coverage for service files
  - 31 `FirestoreService` unit tests (100% passing)
  - 33 `JobService` unit tests (100% passing)
  - 10 concurrency/thread-safety tests (100% passing)
  - Thread-safety tests for singleton patterns
  - Concurrency stress tests (50 concurrent threads)
  - Mock-based testing (no real Firestore calls in tests)
  - Test fixtures for singleton reset and state isolation

- **Documentation** [PRD-0001]
  - `docs/FIRESTORE_SCHEMA.md` - Firestore schema design and collections structure
  - `docs/PHASE1.5_DUAL_WRITE_IMPLEMENTATION.md` - Dual-write migration guide
  - `docs/THREAD_SAFETY_FIX.md` - Thread-safety fix documentation
  - `docs/FIRESTORE_PRIORITY_MODE.md` - Firestore-priority read mode guide
  - `docs/FIRESTORE_VALIDATION_GUIDE.md` - Validation scripts documentation
  - `FIRESTORE_PRIORITY_IMPLEMENTATION_SUMMARY.md` - Phase 1.6 summary
  - `TEST_SUMMARY.md` - Comprehensive test results

- **Validation Scripts** [PRD-0001]
  - `scripts/validate-phase-1.5.sh` - Firestore integration validation
  - `scripts/validate_firestore_consistency.py` - Data consistency verification
  - `scripts/validate_firestore_priority.py` - Firestore-priority mode validation
  - `scripts/test_firestore_priority_mode.py` - Integration test script

### Changed

- **JobService Refactoring** [PRD-0001]
  - Added Firestore integration alongside in-memory storage
  - Implemented dual-write for `create_job()`, `update_progress()`, `start_job()`, `complete_job()`, and `fail_job()`
  - Added helper methods:
    - `_firestore_to_job()` - Converts Firestore video document to Job object
    - `_job_to_firestore()` - Converts Job object to Firestore document format
    - `_verify_consistency()` - Compares Firestore vs in-memory job data
  - Enhanced logging for dual-write operations and error tracking
  - Lazy-loaded Firestore dependency to avoid circular imports

- **Pydantic Schema Updates** [PRD-0001]
  - Added `@computed_field` decorators for BB notation display fields
  - Standardized all monetary value displays across models
  - Improved schema documentation with field descriptions
  - Enhanced type hints for better IDE support

- **API Response Formats** [PRD-0001]
  - Job status responses now include both chip counts and BB notation
  - Hand analysis results show standardized monetary displays
  - Player action displays include contextual BB information

### Fixed

- **CRITICAL: Thread-Safety Issues** [Code Review]
  - Fixed `FirestoreService` singleton race condition with double-checked locking pattern
  - Fixed `JobService` singleton race condition in `get_job_service()` getter
  - Added `threading.Lock()` for thread-safe singleton initialization
  - Verified with 50-thread concurrency stress tests
  - Ensures single instance even under high concurrent access

- **Test Reliability** [Phase 2.1]
  - Fixed 14 failing `JobService` tests due to incorrect mock patching
  - Corrected patch locations for lazy-loaded Firestore dependencies
  - Added singleton reset fixtures to prevent test state leakage
  - Improved test isolation with proper setup/teardown

### Performance

- **Batch Operations** [PRD-0001]
  - Efficient handling of 500+ document batches in Firestore
  - Automatic batch splitting for large hand datasets
  - Verified with batch save tests (500+ hands)

- **Singleton Fast Path** [Code Review]
  - <0.5ms per singleton access after initialization
  - Lock overhead only paid once during startup
  - No lock contention on subsequent calls (verified with 1000-call benchmark)

- **Firestore Retry Logic** [PRD-0001]
  - Exponential backoff prevents cascading failures
  - Automatic recovery from transient network errors
  - Graceful degradation to in-memory on persistent failures

### Security

- **Environment Variables** [PRD-0001]
  - All credentials loaded from environment variables (no hardcoded secrets)
  - Firebase credentials file path validation
  - `.env.example` template provided for setup
  - Input validation for all string inputs to prevent injection

- **Firestore Security** [PRD-0001]
  - No SQL injection risk (Firestore NoSQL)
  - Firestore security rules template provided (`firestore.rules`)
  - User authentication preparation (rules support)

## [0.1.0] - 2025-01-18

### Added

- **Initial Project Setup** [PRD-0001]
  - Project structure and repository initialization
  - PRD documentation (`tasks/prds/0001-prd-poker-video-analyzer.md`)
  - Task list creation (`tasks/0001-tasks-poker-video-analyzer.md`)

- **Gemini 2.5 Flash Integration** [PRD-0001]
  - Video analysis using Gemini 2.5 Flash API
  - Natural language card description parsing
  - Tournament metadata extraction
  - Context caching optimization (75% cost reduction)
  - File URI caching (48-hour reuse for uploaded videos)

- **Backend API** [PRD-0001]
  - FastAPI server with CORS middleware
  - `/api/analyze` endpoint for video upload and analysis
  - `/api/jobs/{job_id}` endpoint for job status tracking
  - `/ws/progress/{job_id}` WebSocket for real-time progress updates

- **Job Management** [PRD-0001]
  - In-memory job storage with `JobService`
  - Job lifecycle: pending → processing → completed/failed
  - Progress tracking with percentage and status messages
  - Error handling and retry logic

- **Pydantic Schemas** [PRD-0001]
  - `Job` - Job status and metadata
  - `Hand` - Poker hand data with player actions
  - `Player` - Player information and statistics
  - `PlayerAction` - Individual player actions (fold, call, raise, bet)
  - Flat variants for API responses

- **Context Caching Optimization** [PRD-0001]
  - File-based caching for Gemini API uploads
  - 48-hour cache retention for uploaded videos
  - Automatic cache expiration and cleanup
  - 75% cost reduction on repeated analysis

[0.2.0]: https://github.com/yourusername/qwen_hand_analysis/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/yourusername/qwen_hand_analysis/releases/tag/v0.1.0
