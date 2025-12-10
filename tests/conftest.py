"""
Pytest configuration and shared fixtures
"""
import pytest
import os
import json
import tempfile
from datetime import datetime
from pathlib import Path


@pytest.fixture
def mock_api_token():
    """Provide a mock API token"""
    return "test_token_12345"


@pytest.fixture
def mock_media_id():
    """Provide a mock media ID"""
    return "v08dlrgr7v"


@pytest.fixture
def mock_media_ids():
    """Provide a list of mock media IDs"""
    return ["v08dlrgr7v", "gskhw4w4lm"]


@pytest.fixture
def mock_media_stats_response():
    """Mock media stats API response"""
    return {
        "data": [
            {
                "id": "stat_001",
                "mediaId": "v08dlrgr7v",
                "title": "Test Video 1",
                "url": "https://example.wistia.com/v08dlrgr7v",
                "channel": "Website",
                "createdAt": "2024-01-01T00:00:00Z",
                "updatedAt": "2024-01-02T00:00:00Z",
                "plays": 100,
                "playRate": 0.75,
                "totalWatchTime": 5400,
                "averageWatchTime": 54,
                "playersCreated": 150
            },
            {
                "id": "stat_002",
                "mediaId": "v08dlrgr7v",
                "title": "Test Video 1",
                "url": "https://example.wistia.com/v08dlrgr7v",
                "channel": "Website",
                "createdAt": "2024-01-01T00:00:00Z",
                "updatedAt": "2024-01-03T00:00:00Z",
                "plays": 120,
                "playRate": 0.78,
                "totalWatchTime": 6000,
                "averageWatchTime": 50,
                "playersCreated": 160
            }
        ],
        "pagination": {
            "page": 1,
            "pageCount": 1,
            "perPage": 100,
            "total": 2
        }
    }


@pytest.fixture
def mock_visitor_stats_response():
    """Mock visitor stats API response"""
    return {
        "data": [
            {
                "id": "visitor_001",
                "visitorId": "vis_abc123",
                "mediaId": "v08dlrgr7v",
                "plays": 3,
                "playRate": 1.0,
                "totalWatchTime": 180,
                "watchedPercent": 0.85,
                "lastWatchedTime": "2024-01-02T10:30:00Z",
                "ipAddress": "192.168.1.1",
                "country": "United States",
                "state": "California",
                "city": "San Francisco"
            },
            {
                "id": "visitor_002",
                "visitorId": "vis_def456",
                "mediaId": "v08dlrgr7v",
                "plays": 1,
                "playRate": 1.0,
                "totalWatchTime": 90,
                "watchedPercent": 0.45,
                "lastWatchedTime": "2024-01-02T14:15:00Z",
                "ipAddress": "192.168.1.2",
                "country": "Canada",
                "state": "Ontario",
                "city": "Toronto"
            }
        ],
        "pagination": {
            "page": 1,
            "pageCount": 1,
            "perPage": 100,
            "total": 2
        }
    }


@pytest.fixture
def mock_empty_response():
    """Mock empty API response (no data)"""
    return {
        "data": [],
        "pagination": {
            "page": 1,
            "pageCount": 0,
            "perPage": 100,
            "total": 0
        }
    }


@pytest.fixture
def temp_directory():
    """Create a temporary directory for test files"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def mock_config(temp_directory):
    """Mock configuration dictionary"""
    return {
        "raw_data_path": os.path.join(temp_directory, "raw"),
        "checkpoint_path": os.path.join(temp_directory, "checkpoints"),
        "bucket_name": "test-bucket",
        "incremental_ingest": True,
        "batch_size": 100,
        "max_retries": 3
    }


@pytest.fixture
def mock_checkpoint_data():
    """Mock checkpoint data"""
    return {
        "media_id": "v08dlrgr7v",
        "last_ingestion_time": "2024-01-01T00:00:00",
        "record_count": 50,
        "checkpoint_saved_at": "2024-01-01T01:00:00"
    }


@pytest.fixture
def sample_raw_json_file(temp_directory, mock_media_stats_response):
    """Create a sample raw JSON file for testing"""
    file_path = os.path.join(temp_directory, "sample_media_stats.json")

    raw_data = {
        "media_id": "v08dlrgr7v",
        "ingestion_timestamp": datetime.utcnow().isoformat(),
        "record_count": len(mock_media_stats_response["data"]),
        "records": mock_media_stats_response["data"],
        "data_type": "media_stats"
    }

    with open(file_path, 'w') as f:
        json.dump(raw_data, f)

    return file_path


@pytest.fixture
def mock_storage_client():
    """Mock storage client for testing"""
    class MockStorageClient:
        def __init__(self):
            self.uploaded_files = []

        def upload_file(self, local_path, s3_path):
            self.uploaded_files.append((local_path, s3_path))
            return True

        def download_file(self, s3_path, local_path):
            return True

        def list_files(self, prefix):
            return []

    return MockStorageClient()


@pytest.fixture
def mock_database_connection():
    """Mock database connection"""
    class MockConnection:
        def __init__(self):
            self.executed_queries = []

        def execute(self, query, params=None):
            self.executed_queries.append((query, params))
            return self

        def fetchall(self):
            return []

        def fetchone(self):
            return None

        def commit(self):
            pass

        def close(self):
            pass

    return MockConnection()


@pytest.fixture(autouse=True)
def setup_logging():
    """Setup logging for tests"""
    import logging
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


# Pytest configuration
def pytest_configure(config):
    """Configure pytest"""
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
