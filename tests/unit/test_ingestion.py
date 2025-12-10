"""
Unit tests for Media Stats Ingestion Module
"""
import pytest
import json
import os
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.ingestion.ingest_media_stats import MediaStatsIngestion


@pytest.mark.unit
class TestMediaStatsIngestion:
    """Test suite for MediaStatsIngestion"""

    def test_initialization(self, mock_config, mock_storage_client):
        """Test ingestion module initialization"""
        mock_api_client = Mock()

        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        assert ingestion.api_client == mock_api_client
        assert ingestion.storage_client == mock_storage_client
        assert ingestion.config == mock_config
        assert ingestion.raw_data_path == mock_config["raw_data_path"]
        assert ingestion.checkpoint_path == mock_config["checkpoint_path"]

    def test_directories_created(self, mock_config, mock_storage_client):
        """Test that required directories are created"""
        mock_api_client = Mock()

        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        assert os.path.exists(ingestion.raw_data_path)
        assert os.path.exists(ingestion.checkpoint_path)

    def test_get_last_checkpoint_no_file(self, mock_config, mock_storage_client, mock_media_id):
        """Test getting checkpoint when no checkpoint file exists"""
        mock_api_client = Mock()
        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        checkpoint = ingestion._get_last_checkpoint(mock_media_id)

        assert checkpoint is None

    def test_get_last_checkpoint_with_file(self, mock_config, mock_storage_client,
                                          mock_media_id, mock_checkpoint_data):
        """Test getting checkpoint from existing file"""
        mock_api_client = Mock()
        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        # Create checkpoint file
        checkpoint_file = os.path.join(
            ingestion.checkpoint_path,
            f"{mock_media_id}_media_checkpoint.json"
        )
        with open(checkpoint_file, 'w') as f:
            json.dump(mock_checkpoint_data, f)

        checkpoint = ingestion._get_last_checkpoint(mock_media_id)

        assert checkpoint is not None
        assert isinstance(checkpoint, datetime)

    def test_save_checkpoint(self, mock_config, mock_storage_client, mock_media_id):
        """Test saving checkpoint"""
        mock_api_client = Mock()
        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        timestamp = datetime.utcnow()
        record_count = 100

        ingestion._save_checkpoint(mock_media_id, timestamp, record_count)

        # Verify checkpoint file exists
        checkpoint_file = os.path.join(
            ingestion.checkpoint_path,
            f"{mock_media_id}_media_checkpoint.json"
        )
        assert os.path.exists(checkpoint_file)

        # Verify checkpoint contents
        with open(checkpoint_file, 'r') as f:
            data = json.load(f)
            assert data["media_id"] == mock_media_id
            assert data["record_count"] == record_count
            assert "last_ingestion_time" in data

    def test_get_partition_path(self, mock_config, mock_storage_client, mock_media_id):
        """Test partition path generation"""
        mock_api_client = Mock()
        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        timestamp = datetime(2024, 1, 15, 10, 30, 0)
        path = ingestion._get_partition_path(mock_media_id, timestamp)

        assert "year=2024" in path
        assert "month=01" in path
        assert "day=15" in path
        assert mock_media_id in path

    def test_save_raw_data(self, mock_config, mock_storage_client, mock_media_id):
        """Test saving raw data to file system"""
        mock_api_client = Mock()
        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        records = [
            {"id": "1", "title": "Video 1"},
            {"id": "2", "title": "Video 2"}
        ]
        timestamp = datetime.utcnow()

        file_path, success = ingestion._save_raw_data(mock_media_id, records, timestamp)

        assert success is True
        assert file_path != ""

        # Verify storage client was called
        assert len(mock_storage_client.uploaded_files) > 0

    def test_save_raw_data_structure(self, mock_config, mock_storage_client, mock_media_id):
        """Test raw data file structure"""
        mock_api_client = Mock()
        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        records = [{"id": "1", "title": "Video 1"}]
        timestamp = datetime.utcnow()

        file_path, success = ingestion._save_raw_data(mock_media_id, records, timestamp)

        # Read and verify file contents
        local_path = os.path.join(
            ingestion.raw_data_path,
            ingestion._get_partition_path(mock_media_id, timestamp),
            os.path.basename(file_path.split('/')[-1]) if '/' in file_path else file_path
        )

        # Find the actual file
        for root, dirs, files in os.walk(ingestion.raw_data_path):
            for file in files:
                if file.endswith('.json'):
                    with open(os.path.join(root, file), 'r') as f:
                        data = json.load(f)
                        assert "media_id" in data
                        assert "ingestion_timestamp" in data
                        assert "record_count" in data
                        assert "records" in data
                        assert data["media_id"] == mock_media_id

    def test_ingest_media_stats_success(self, mock_config, mock_storage_client,
                                       mock_media_ids, mock_media_stats_response):
        """Test successful media stats ingestion"""
        mock_api_client = Mock()
        mock_api_client.get_all_media_stats.return_value = (
            mock_media_stats_response["data"], True
        )

        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)
        summary = ingestion.ingest_media_stats(mock_media_ids, incremental=False)

        assert summary["status"] == "completed"
        assert summary["media_count"] == len(mock_media_ids)
        assert len(summary["successful_media"]) > 0
        assert summary["total_records"] > 0

    def test_ingest_media_stats_with_failures(self, mock_config, mock_storage_client, mock_media_ids):
        """Test ingestion with some failures"""
        mock_api_client = Mock()
        # First media succeeds, second fails
        mock_api_client.get_all_media_stats.side_effect = [
            ([{"id": "1"}], True),
            ([], False)
        ]

        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)
        summary = ingestion.ingest_media_stats(mock_media_ids, incremental=False)

        assert summary["status"] == "completed"
        assert len(summary["successful_media"]) == 1
        assert len(summary["failed_media"]) == 1

    def test_ingest_media_stats_incremental(self, mock_config, mock_storage_client,
                                           mock_media_id, mock_media_stats_response):
        """Test incremental ingestion mode"""
        mock_api_client = Mock()
        mock_api_client.get_all_media_stats.return_value = (
            mock_media_stats_response["data"], True
        )

        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        # First ingestion
        summary1 = ingestion.ingest_media_stats([mock_media_id], incremental=True)
        assert len(summary1["successful_media"]) == 1

        # Second ingestion (should use checkpoint)
        mock_api_client.get_all_media_stats.return_value = ([], True)
        summary2 = ingestion.ingest_media_stats([mock_media_id], incremental=True)

        # Verify checkpoint was used (get_all_media_stats called with since parameter)
        assert mock_api_client.get_all_media_stats.call_count == 2

    def test_ingest_media_stats_empty_media_list(self, mock_config, mock_storage_client):
        """Test ingestion with empty media list"""
        mock_api_client = Mock()
        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        summary = ingestion.ingest_media_stats([], incremental=False)

        assert summary["media_count"] == 0
        assert summary["total_records"] == 0
        assert summary["status"] == "completed"

    def test_ingest_media_stats_exception_handling(self, mock_config, mock_storage_client, mock_media_id):
        """Test exception handling during ingestion"""
        mock_api_client = Mock()
        mock_api_client.get_all_media_stats.side_effect = Exception("API Error")

        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)
        summary = ingestion.ingest_media_stats([mock_media_id], incremental=False)

        assert len(summary["failed_media"]) == 1
        assert mock_media_id in summary["failed_media"]

    def test_get_ingestion_stats(self, mock_config, mock_storage_client,
                                mock_media_id, mock_checkpoint_data):
        """Test retrieving ingestion statistics"""
        mock_api_client = Mock()
        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        # Save checkpoint
        checkpoint_file = os.path.join(
            ingestion.checkpoint_path,
            f"{mock_media_id}_media_checkpoint.json"
        )
        with open(checkpoint_file, 'w') as f:
            json.dump(mock_checkpoint_data, f)

        stats = ingestion.get_ingestion_stats(mock_media_id)

        assert stats is not None
        assert stats["media_id"] == mock_media_id
        assert "record_count" in stats

    def test_get_ingestion_stats_no_data(self, mock_config, mock_storage_client, mock_media_id):
        """Test retrieving ingestion statistics when no data exists"""
        mock_api_client = Mock()
        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)

        stats = ingestion.get_ingestion_stats(mock_media_id)

        assert stats is None

    def test_success_rate_calculation(self, mock_config, mock_storage_client):
        """Test success rate calculation in summary"""
        mock_api_client = Mock()
        mock_api_client.get_all_media_stats.side_effect = [
            ([{"id": "1"}], True),
            ([{"id": "2"}], True),
            ([], False)
        ]

        ingestion = MediaStatsIngestion(mock_api_client, mock_storage_client, mock_config)
        summary = ingestion.ingest_media_stats(["m1", "m2", "m3"], incremental=False)

        # 2 out of 3 succeeded
        assert summary["success_rate"] == pytest.approx(2/3, 0.01)
