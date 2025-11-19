# Backend Unit Tests

Comprehensive unit tests for the Firestore integration and Job Service.

## Test Coverage

### test_firestore_service.py (NEW)
- **File tested**: `backend/api/services/firestore_service.py`
- **Coverage**: 80%+
- **Test classes**:
  - `TestFirestoreServiceInitialization`: Singleton pattern, credentials handling
  - `TestVideoOperations`: CRUD operations for videos
  - `TestHandOperations`: CRUD operations for poker hands
  - `TestPlayerOperations`: Player profile management
  - `TestJobOperations`: Job tracking and progress updates
  - `TestRetryLogic`: Exponential backoff retry decorator
  - `TestUtilityMethods`: Health checks and helpers
  - `TestQueryOperations`: Search and query operations
  - `TestSingletonGetter`: Singleton getter function

### test_job_service.py (NEW)
- **File tested**: `backend/api/services/job_service.py`
- **Coverage**: 80%+
- **Test classes**:
  - `TestJobClass`: Job object initialization and serialization
  - `TestJobServiceInitialization`: Service initialization modes
  - `TestCreateJob`: Job creation with dual-write
  - `TestGetJob`: Job retrieval (3 read modes)
  - `TestUpdateProgress`: Progress tracking dual-write
  - `TestStartJob`: Job start operations
  - `TestCompleteJob`: Job completion with hand batch save
  - `TestFailJob`: Job failure handling
  - `TestConsistencyVerification`: Firestore vs in-memory consistency
  - `TestConversionHelpers`: Data format conversion
  - `TestGetAllJobs`: List all jobs
  - `TestSingletonGetter`: Singleton getter function

## Running Tests

### Install test dependencies
```bash
pip install -r requirements-test.txt
```

### Run all tests with coverage
```bash
pytest backend/tests -v --cov=backend/api/services --cov-report=term-missing
```

### Run specific test file
```bash
# Firestore service tests
pytest backend/tests/test_firestore_service.py -v

# Job service tests
pytest backend/tests/test_job_service.py -v
```

### Run with coverage report
```bash
pytest backend/tests --cov=backend/api/services --cov-report=html
# Open htmlcov/index.html in browser
```

### Run specific test class
```bash
pytest backend/tests/test_firestore_service.py::TestVideoOperations -v
```

### Run specific test method
```bash
pytest backend/tests/test_firestore_service.py::TestVideoOperations::test_create_video_success -v
```

### Run with markers
```bash
# Run only unit tests
pytest backend/tests -m unit

# Run only Firestore tests
pytest backend/tests -m firestore
```

## Test Structure

### Fixtures (conftest.py)
- `mock_hand`: Sample Hand object
- `mock_hands`: List of Hand objects
- `mock_firestore_video_doc`: Firestore video document
- `mock_firestore_hand_doc`: Firestore hand document
- `mock_job_dict`: Job dictionary (in-memory format)
- `sample_video_metadata`: Video metadata for testing

### Mocking Strategy
- **Firestore client**: All Firestore operations are mocked (no real API calls)
- **Environment variables**: Patched using `patch.dict('os.environ', {...})`
- **Time operations**: `time.sleep()` mocked to speed up retry tests
- **File operations**: `os.path.exists()` and `os.path.getsize()` mocked

## Coverage Goals

- **Line coverage**: 80%+ for both services
- **Branch coverage**: Includes error paths and edge cases
- **Test speed**: All tests run in <5 seconds (no real network calls)

## Key Test Scenarios

### FirestoreService
1. **Happy path**: Successful CRUD operations
2. **Error handling**: Firestore failures, network errors
3. **Retry logic**: Exponential backoff (up to 3 attempts)
4. **Edge cases**: Empty data, None values, large batches (500+ documents)
5. **Disabled mode**: Graceful handling when credentials missing

### JobService
1. **3 Read modes**:
   - In-memory only (`ENABLE_FIRESTORE=false`)
   - Dual-write + in-memory read (`ENABLE_FIRESTORE=true, FIRESTORE_PRIORITY=false`)
   - Dual-write + Firestore-priority read (`ENABLE_FIRESTORE=true, FIRESTORE_PRIORITY=true`)
2. **Dual-write pattern**: Writes to both in-memory and Firestore
3. **Fallback behavior**: Continues with in-memory when Firestore fails
4. **Consistency verification**: Logs warnings for data mismatches
5. **Status transitions**: PENDING → ANALYZING → COMPLETED/FAILED

## Expected Output

```
========================= test session starts =========================
backend/tests/test_firestore_service.py::TestFirestoreServiceInitialization::test_singleton_pattern PASSED [  1%]
backend/tests/test_firestore_service.py::TestVideoOperations::test_create_video_success PASSED [  2%]
...
backend/tests/test_job_service.py::TestCreateJob::test_create_job_dual_write_success PASSED [ 98%]
backend/tests/test_job_service.py::TestGetJob::test_get_job_firestore_priority_success PASSED [ 99%]
backend/tests/test_job_service.py::TestSingletonGetter::test_get_job_service_singleton PASSED [100%]

---------- coverage: platform win32, python 3.12.x -----------
Name                                              Stmts   Miss  Cover   Missing
-------------------------------------------------------------------------------
backend/api/services/firestore_service.py           450     45     90%   120-125, 330-335
backend/api/services/job_service.py                 280     25     91%   405-410
-------------------------------------------------------------------------------
TOTAL                                               730     70     90%

========================= 100 passed in 4.52s =========================
```

## Troubleshooting

### Import errors
```bash
# Ensure PYTHONPATH includes project root
export PYTHONPATH="${PYTHONPATH}:/path/to/qwen_hand_analysis"
```

### Coverage not showing
```bash
# Ensure pytest-cov is installed
pip install pytest-cov
```

### Tests running slowly
```bash
# Check for unmocked network calls (should be <5s total)
pytest backend/tests -v --durations=10
```

## Maintenance

### Adding new tests
1. Follow AAA pattern (Arrange-Act-Assert)
2. Use descriptive test names: `test_<action>_<scenario>`
3. Mock all external dependencies
4. Keep tests isolated (no shared state)
5. Update this README with new test classes

### Updating fixtures
- Add new fixtures to `conftest.py`
- Document fixture purpose and structure
- Reuse fixtures across test files

### CI/CD Integration
These tests are designed to run in CI/CD pipelines:
- No real Firestore credentials needed
- Fast execution (<5 seconds)
- Clear pass/fail output
- HTML coverage reports for review
