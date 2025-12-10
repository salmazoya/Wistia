# Wistia Analytics Pipeline - Test Suite

## Overview

Comprehensive test suite for the Wistia Analytics Pipeline, including unit tests, integration tests, and fixtures.

## Test Structure

```
tests/
├── __init__.py                      # Test package initialization
├── conftest.py                      # Shared pytest fixtures and configuration
├── README.md                        # This file
│
├── unit/                            # Unit tests (test individual components)
│   ├── __init__.py
│   ├── test_wistia_api.py          # Tests for API client
│   ├── test_ingestion.py           # Tests for ingestion module
│   └── test_transformations.py     # Tests for PySpark transformations
│
├── integration/                     # Integration tests (test component interactions)
│   ├── __init__.py
│   └── test_pipeline.py            # End-to-end pipeline tests
│
└── fixtures/                        # Test data fixtures
    ├── sample_media_data.json      # Sample media statistics
    └── sample_visitor_data.json    # Sample visitor statistics
```

## Running Tests

### Run All Tests
```bash
pytest
```

### Run Unit Tests Only
```bash
pytest tests/unit/ -m unit
```

### Run Integration Tests Only
```bash
pytest tests/integration/ -m integration
```

### Run Tests with Coverage Report
```bash
pytest --cov=src --cov-report=html
```

### Run Specific Test File
```bash
pytest tests/unit/test_wistia_api.py
```

### Run Specific Test Function
```bash
pytest tests/unit/test_wistia_api.py::TestWistiaAPIClient::test_initialization
```

### Run Tests with Verbose Output
```bash
pytest -v
```

### Run Fast Tests Only (Skip Slow Tests)
```bash
pytest -m "not slow"
```

## Test Markers

Tests are organized using pytest markers:

- `@pytest.mark.unit` - Unit tests
- `@pytest.mark.integration` - Integration tests
- `@pytest.mark.slow` - Slow-running tests
- `@pytest.mark.requires_api` - Tests requiring actual API connection
- `@pytest.mark.requires_spark` - Tests requiring PySpark

### Example Usage
```bash
# Run only unit tests
pytest -m unit

# Run everything except slow tests
pytest -m "not slow"

# Run integration tests that don't require API
pytest -m "integration and not requires_api"
```

## Test Coverage

The test suite covers:

### API Client (`test_wistia_api.py`)
- ✅ Client initialization
- ✅ Authentication and connection testing
- ✅ Request/response handling
- ✅ Pagination logic
- ✅ Rate limiting and retry logic
- ✅ Error handling (401, 404, 429, 500+)
- ✅ Exponential backoff
- ✅ Media stats fetching
- ✅ Visitor stats fetching

### Ingestion Module (`test_ingestion.py`)
- ✅ Ingestion initialization
- ✅ Checkpoint management (load/save)
- ✅ Partition path generation
- ✅ Raw data storage
- ✅ Incremental ingestion logic
- ✅ Multi-media ingestion
- ✅ Error handling and recovery
- ✅ Success rate calculation
- ✅ Statistics retrieval

### Transformations (`test_transformations.py`)
- ✅ Spark session initialization
- ✅ Schema definitions (media & visitor)
- ✅ JSON loading with schema validation
- ✅ Data quality validation
- ✅ Dimensional modeling (conceptual tests)
- ✅ IP address hashing for privacy
- ✅ Null value handling
- ✅ End-to-end transformation flow

### Integration Tests (`test_pipeline.py`)
- ✅ Complete API-to-storage flow
- ✅ Incremental ingestion over multiple runs
- ✅ Error recovery and retry mechanisms
- ✅ Multi-media parallel ingestion
- ✅ Data quality through pipeline
- ✅ Pagination integration
- ✅ Rate limit handling
- ✅ File partitioning structure
- ✅ Checkpoint persistence
- ✅ Concurrent ingestion safety
- ✅ Large dataset handling

## Writing New Tests

### Unit Test Template
```python
import pytest
from unittest.mock import Mock, patch

@pytest.mark.unit
class TestMyComponent:
    """Test suite for MyComponent"""

    def test_initialization(self):
        """Test component initialization"""
        component = MyComponent()
        assert component is not None

    def test_method_with_mock(self):
        """Test method with mocked dependencies"""
        mock_dep = Mock()
        mock_dep.method.return_value = "expected"

        component = MyComponent(mock_dep)
        result = component.my_method()

        assert result == "expected"
        mock_dep.method.assert_called_once()
```

### Integration Test Template
```python
import pytest

@pytest.mark.integration
class TestMyIntegration:
    """Integration test for multiple components"""

    def test_component_interaction(self, mock_config):
        """Test that components work together"""
        component_a = ComponentA(mock_config)
        component_b = ComponentB(component_a)

        result = component_b.process()

        assert result is not None
```

## Fixtures

Common fixtures are defined in `conftest.py`:

- `mock_api_token` - Mock API token for testing
- `mock_media_id` - Single mock media ID
- `mock_media_ids` - List of mock media IDs
- `mock_media_stats_response` - Mock API response for media stats
- `mock_visitor_stats_response` - Mock API response for visitor stats
- `mock_empty_response` - Mock empty API response
- `temp_directory` - Temporary directory for test files
- `mock_config` - Mock configuration dictionary
- `mock_checkpoint_data` - Mock checkpoint data
- `sample_raw_json_file` - Sample JSON file for testing
- `mock_storage_client` - Mock storage client
- `mock_database_connection` - Mock database connection

## Continuous Integration

Tests are automatically run on:
- Pull requests
- Commits to main branch
- Daily scheduled runs

GitHub Actions workflow runs:
```bash
# Install dependencies
pip install -r requirements.txt

# Run tests with coverage
pytest --cov=src --cov-report=xml

# Upload coverage to Codecov
codecov
```

## Test Data

Sample test data is located in `tests/fixtures/`:

- **sample_media_data.json** - Contains 5 sample media statistics records
- **sample_visitor_data.json** - Contains 10 sample visitor statistics records

These files simulate realistic API responses for testing purposes.

## Troubleshooting

### Issue: PySpark tests are skipped
**Solution**: Install PySpark
```bash
pip install pyspark>=3.3.0
```

### Issue: Import errors in tests
**Solution**: Ensure the src directory is in Python path
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest
```

### Issue: Tests fail due to missing directories
**Solution**: Tests should create directories automatically, but you can manually create:
```bash
mkdir -p /tmp/wistia/raw /tmp/wistia/checkpoints
```

### Issue: Coverage report not generated
**Solution**: Install pytest-cov
```bash
pip install pytest-cov
```

## Best Practices

1. **Write tests first (TDD)** - Define expected behavior before implementation
2. **Use descriptive test names** - Test names should explain what is being tested
3. **One assertion per test** - Keep tests focused and atomic
4. **Use fixtures** - Reuse common setup code via fixtures
5. **Mock external dependencies** - Don't rely on external APIs or databases
6. **Test edge cases** - Include tests for error conditions and boundary values
7. **Keep tests fast** - Unit tests should run in milliseconds
8. **Maintain test independence** - Tests should not depend on each other

## Code Coverage Goals

- **Unit Tests**: > 80% coverage
- **Integration Tests**: > 60% coverage
- **Overall**: > 75% coverage

View current coverage:
```bash
pytest --cov=src --cov-report=term-missing
```

## Contributing

When adding new features:
1. Write tests for the new functionality
2. Ensure all existing tests still pass
3. Maintain or improve code coverage
4. Update this README if adding new test categories

## Resources

- [pytest documentation](https://docs.pytest.org/)
- [unittest.mock documentation](https://docs.python.org/3/library/unittest.mock.html)
- [pytest-cov documentation](https://pytest-cov.readthedocs.io/)
- [Testing Best Practices](https://docs.pytest.org/en/stable/goodpractices.html)
