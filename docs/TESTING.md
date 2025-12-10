# Testing Guide - Wistia Analytics Pipeline

## Quick Start

### Run All Tests
```bash
./run_tests.sh
# or
pytest
```

### Run Specific Test Types
```bash
./run_tests.sh unit           # Unit tests only
./run_tests.sh integration    # Integration tests only
./run_tests.sh fast           # Skip slow tests
./run_tests.sh coverage       # Generate HTML coverage report
```

## Test Suite Overview

### Test Statistics
- **Total Test Files**: 4
- **Unit Test Files**: 3
- **Integration Test Files**: 1
- **Test Fixtures**: 2 JSON files
- **Estimated Test Count**: 50+ tests

### Test Coverage

| Module | Coverage Target | Test File |
|--------|----------------|-----------|
| `src.ingestion.wistia_api` | 90%+ | `tests/unit/test_wistia_api.py` |
| `src.ingestion.ingest_media_stats` | 85%+ | `tests/unit/test_ingestion.py` |
| `src.transformation.spark_jobs` | 70%+ | `tests/unit/test_transformations.py` |
| End-to-End Pipeline | 75%+ | `tests/integration/test_pipeline.py` |

## Test Structure

```
tests/
├── README.md                        # Detailed test documentation
├── conftest.py                      # Shared fixtures (15+ fixtures)
├── unit/                            # Unit tests
│   ├── test_wistia_api.py          # 25+ tests for API client
│   ├── test_ingestion.py           # 20+ tests for ingestion
│   └── test_transformations.py     # 15+ tests for transformations
├── integration/                     # Integration tests
│   └── test_pipeline.py            # 15+ end-to-end tests
└── fixtures/                        # Sample data
    ├── sample_media_data.json      # 5 media records
    └── sample_visitor_data.json    # 10 visitor records
```

## What's Tested

### ✅ API Client (`test_wistia_api.py`)
- Client initialization and configuration
- Authentication and connection testing
- HTTP request/response handling
- Pagination with multiple pages
- Rate limiting (429) and retry logic
- Error handling (401, 404, 500+)
- Exponential backoff calculations
- Media stats retrieval
- Visitor stats retrieval
- Session management

**Test Count**: ~25 tests

### ✅ Ingestion Module (`test_ingestion.py`)
- Module initialization
- Directory creation
- Checkpoint loading and saving
- Partition path generation (year/month/day)
- Raw data storage to filesystem
- Incremental ingestion logic
- Multi-media ingestion
- Error handling and recovery
- Success rate calculations
- Statistics retrieval

**Test Count**: ~20 tests

### ✅ Transformations (`test_transformations.py`)
- Spark session initialization
- Schema definitions for media and visitors
- JSON file loading
- Data quality validation
- Null value handling
- Dimensional modeling concepts
- IP address hashing for privacy
- End-to-end transformation flow

**Test Count**: ~15 tests (some conditional on PySpark)

### ✅ Integration Tests (`test_pipeline.py`)
- Complete API-to-storage flow
- Incremental ingestion across runs
- Error recovery mechanisms
- Multi-media parallel processing
- Data quality through pipeline
- API pagination integration
- Rate limit handling
- File partitioning structure
- Checkpoint persistence
- Concurrent ingestion safety
- Large dataset handling (1000+ records)

**Test Count**: ~15 tests

## Running Tests

### Basic Commands

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/unit/test_wistia_api.py

# Run specific test function
pytest tests/unit/test_wistia_api.py::TestWistiaAPIClient::test_initialization

# Run tests matching pattern
pytest -k "test_pagination"
```

### Using Test Markers

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Skip slow tests
pytest -m "not slow"

# Run tests that don't require actual API
pytest -m "not requires_api"
```

### Coverage Reports

```bash
# Terminal coverage report
pytest --cov=src --cov-report=term-missing

# HTML coverage report (opens in browser)
pytest --cov=src --cov-report=html
open htmlcov/index.html

# XML coverage report (for CI/CD)
pytest --cov=src --cov-report=xml
```

## Test Fixtures

All fixtures are defined in `tests/conftest.py`:

### API Fixtures
- `mock_api_token` - "test_token_12345"
- `mock_media_id` - "v08dlrgr7v"
- `mock_media_ids` - ["v08dlrgr7v", "gskhw4w4lm"]

### Response Fixtures
- `mock_media_stats_response` - 2 media stat records
- `mock_visitor_stats_response` - 2 visitor stat records
- `mock_empty_response` - Empty API response

### Configuration Fixtures
- `temp_directory` - Temporary test directory
- `mock_config` - Configuration dictionary
- `mock_checkpoint_data` - Sample checkpoint

### Data Fixtures
- `sample_raw_json_file` - Pre-created JSON file
- `mock_storage_client` - Mock S3 client
- `mock_database_connection` - Mock DB connection

## Continuous Integration

Tests run automatically on:
- **Pull Requests** - All tests must pass
- **Push to main/develop** - Full test suite
- **Daily Schedule** - 6 AM UTC
- **Multiple Python versions** - 3.9, 3.10, 3.11

GitHub Actions workflow: [`.github/workflows/run-tests.yml`](.github/workflows/run-tests.yml)

## Writing New Tests

### Unit Test Example
```python
import pytest
from unittest.mock import Mock

@pytest.mark.unit
def test_my_function(mock_api_token):
    """Test description"""
    result = my_function(mock_api_token)
    assert result == expected_value
```

### Integration Test Example
```python
@pytest.mark.integration
def test_pipeline_flow(mock_config, mock_storage_client):
    """Test complete pipeline"""
    # Setup
    component = MyComponent(mock_config)

    # Execute
    result = component.process()

    # Verify
    assert result["status"] == "completed"
```

## Troubleshooting

### Common Issues

**Issue**: `ModuleNotFoundError: No module named 'src'`
```bash
# Solution: Add src to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest
```

**Issue**: PySpark tests are skipped
```bash
# Solution: Install PySpark
pip install pyspark>=3.3.0
```

**Issue**: Tests fail with permission errors
```bash
# Solution: Ensure test directories are writable
chmod -R 755 tests/
```

**Issue**: Coverage report not generated
```bash
# Solution: Install pytest-cov
pip install pytest-cov
```

## Test Best Practices

1. **Keep tests independent** - Each test should run in isolation
2. **Use descriptive names** - Test names should explain what's being tested
3. **Mock external dependencies** - Don't call real APIs or databases
4. **Test edge cases** - Include error conditions and boundary values
5. **Keep tests fast** - Unit tests should run in milliseconds
6. **Use fixtures** - Reuse common setup code
7. **Assert one thing** - Each test should verify one behavior
8. **Write failing tests first** - TDD approach

## Coverage Goals

- ✅ **Unit Tests**: > 80% coverage
- ✅ **Integration Tests**: > 60% coverage
- ✅ **Overall Project**: > 75% coverage

Current coverage can be viewed by running:
```bash
pytest --cov=src --cov-report=term-missing
```

## CI/CD Integration

Tests are integrated into the deployment pipeline:

1. **Pre-commit** - Lint checks
2. **Pull Request** - All tests must pass
3. **Merge to main** - Full test suite + coverage report
4. **Deploy** - Only if tests pass

## Additional Resources

- [Test Suite README](tests/README.md) - Detailed documentation
- [Pytest Documentation](https://docs.pytest.org/)
- [unittest.mock Guide](https://docs.python.org/3/library/unittest.mock.html)
- [Coverage.py Documentation](https://coverage.readthedocs.io/)

## Quick Reference

```bash
# Install test dependencies
pip install -r requirements.txt

# Run all tests
./run_tests.sh

# Run with coverage
./run_tests.sh coverage

# Run specific category
./run_tests.sh unit

# View HTML coverage report
open htmlcov/index.html

# Run tests in watch mode (requires pytest-watch)
ptw
```

---

**Last Updated**: December 2024
**Test Framework**: pytest 7.2+
**Coverage Tool**: pytest-cov 4.0+
**Python Versions**: 3.9, 3.10, 3.11
