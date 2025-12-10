"""
Integration tests for the complete data pipeline
"""
import pytest
import os
import json
from datetime import datetime
from unittest.mock import Mock, patch
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.ingestion.wistia_api import WistiaAPIClient
from src.ingestion.ingest_media_stats import MediaStatsIngestion


@pytest.mark.integration
class TestEndToEndPipeline:
    """Integration tests for complete pipeline flow"""

    def test_api_to_storage_flow(self, mock_api_token, mock_media_id,
                                 mock_config, mock_storage_client,
                                 mock_media_stats_response):
        """Test complete flow from API to storage"""
        # Setup
        api_client = Mock()
        api_client.get_all_media_stats.return_value = (
            mock_media_stats_response["data"], True
        )

        ingestion = MediaStatsIngestion(api_client, mock_storage_client, mock_config)

        # Execute
        summary = ingestion.ingest_media_stats([mock_media_id], incremental=False)

        # Verify
        assert summary["status"] == "completed"
        assert len(summary["successful_media"]) == 1
        assert summary["total_records"] > 0
        assert len(mock_storage_client.uploaded_files) > 0

    def test_incremental_ingestion_flow(self, mock_api_token, mock_media_id,
                                       mock_config, mock_storage_client,
                                       mock_media_stats_response):
        """Test incremental ingestion over multiple runs"""
        api_client = Mock()
        api_client.get_all_media_stats.return_value = (
            mock_media_stats_response["data"], True
        )

        ingestion = MediaStatsIngestion(api_client, mock_storage_client, mock_config)

        # First run - full ingestion
        summary1 = ingestion.ingest_media_stats([mock_media_id], incremental=True)
        assert len(summary1["successful_media"]) == 1

        # Second run - incremental (should have checkpoint)
        api_client.get_all_media_stats.return_value = (
            [mock_media_stats_response["data"][0]], True  # Only 1 new record
        )
        summary2 = ingestion.ingest_media_stats([mock_media_id], incremental=True)

        # Verify checkpoint was created and used
        checkpoint = ingestion._get_last_checkpoint(mock_media_id)
        assert checkpoint is not None

    def test_error_recovery_and_retry(self, mock_api_token, mock_media_id,
                                     mock_config, mock_storage_client):
        """Test that pipeline handles errors and retries correctly"""
        api_client = Mock()

        # Simulate API failure then success
        api_client.get_all_media_stats.side_effect = [
            ([], False),  # First attempt fails
            ([{"id": "1"}], True)  # Retry succeeds
        ]

        ingestion = MediaStatsIngestion(api_client, mock_storage_client, mock_config)

        # First attempt
        summary1 = ingestion.ingest_media_stats([mock_media_id], incremental=False)
        assert len(summary1["failed_media"]) == 1

        # Retry
        summary2 = ingestion.ingest_media_stats([mock_media_id], incremental=False)
        assert len(summary2["successful_media"]) == 1

    def test_multi_media_parallel_ingestion(self, mock_media_ids, mock_config,
                                           mock_storage_client, mock_media_stats_response):
        """Test ingesting multiple media IDs in parallel"""
        api_client = Mock()
        api_client.get_all_media_stats.return_value = (
            mock_media_stats_response["data"], True
        )

        ingestion = MediaStatsIngestion(api_client, mock_storage_client, mock_config)

        summary = ingestion.ingest_media_stats(mock_media_ids, incremental=False)

        assert summary["media_count"] == len(mock_media_ids)
        assert len(summary["successful_media"]) == len(mock_media_ids)
        assert api_client.get_all_media_stats.call_count == len(mock_media_ids)

    def test_data_quality_through_pipeline(self, mock_media_id, mock_config,
                                          mock_storage_client, mock_media_stats_response):
        """Test data quality is maintained through the pipeline"""
        api_client = Mock()
        api_client.get_all_media_stats.return_value = (
            mock_media_stats_response["data"], True
        )

        ingestion = MediaStatsIngestion(api_client, mock_storage_client, mock_config)

        summary = ingestion.ingest_media_stats([mock_media_id], incremental=False)

        # Verify data was saved
        assert summary["total_records"] == len(mock_media_stats_response["data"])

        # Find and read the saved file
        for root, dirs, files in os.walk(mock_config["raw_data_path"]):
            for file in files:
                if file.endswith('.json'):
                    with open(os.path.join(root, file), 'r') as f:
                        saved_data = json.load(f)

                        # Verify structure
                        assert "media_id" in saved_data
                        assert "records" in saved_data
                        assert len(saved_data["records"]) == len(mock_media_stats_response["data"])

                        # Verify data integrity
                        assert saved_data["media_id"] == mock_media_id


@pytest.mark.integration
class TestAPIIntegration:
    """Integration tests for API interactions"""

    @patch('requests.Session.get')
    def test_api_pagination_integration(self, mock_get, mock_api_token, mock_media_id):
        """Test that pagination works correctly in real scenario"""
        # Mock paginated responses
        page1 = {
            "data": [{"id": "1"}, {"id": "2"}],
            "pagination": {"page": 1, "pageCount": 3, "perPage": 2, "total": 5}
        }
        page2 = {
            "data": [{"id": "3"}, {"id": "4"}],
            "pagination": {"page": 2, "pageCount": 3, "perPage": 2, "total": 5}
        }
        page3 = {
            "data": [{"id": "5"}],
            "pagination": {"page": 3, "pageCount": 3, "perPage": 2, "total": 5}
        }

        mock_response1 = Mock()
        mock_response1.status_code = 200
        mock_response1.json.return_value = page1

        mock_response2 = Mock()
        mock_response2.status_code = 200
        mock_response2.json.return_value = page2

        mock_response3 = Mock()
        mock_response3.status_code = 200
        mock_response3.json.return_value = page3

        mock_get.side_effect = [mock_response1, mock_response2, mock_response3]

        client = WistiaAPIClient(mock_api_token)
        records, success = client.get_all_media_stats(mock_media_id)

        assert success is True
        assert len(records) == 5
        assert mock_get.call_count == 3

    @patch('requests.Session.get')
    def test_api_rate_limit_handling(self, mock_get, mock_api_token, mock_media_id):
        """Test that rate limiting is handled correctly"""
        # First request hits rate limit
        rate_limit_response = Mock()
        rate_limit_response.status_code = 429
        rate_limit_response.headers = {"Retry-After": "1"}

        # Second request succeeds
        success_response = Mock()
        success_response.status_code = 200
        success_response.json.return_value = {
            "data": [{"id": "1"}],
            "pagination": {"page": 1, "pageCount": 1}
        }

        mock_get.side_effect = [rate_limit_response, success_response]

        client = WistiaAPIClient(mock_api_token)

        with patch('time.sleep'):  # Skip actual sleep
            records, success = client.get_all_media_stats(mock_media_id)

        assert success is True
        assert len(records) == 1
        assert mock_get.call_count == 2


@pytest.mark.integration
class TestStorageIntegration:
    """Integration tests for storage operations"""

    def test_file_partitioning_structure(self, mock_media_id, mock_config,
                                        mock_storage_client, mock_media_stats_response):
        """Test that files are correctly partitioned by date"""
        api_client = Mock()
        api_client.get_all_media_stats.return_value = (
            mock_media_stats_response["data"], True
        )

        ingestion = MediaStatsIngestion(api_client, mock_storage_client, mock_config)
        summary = ingestion.ingest_media_stats([mock_media_id], incremental=False)

        # Verify partition structure exists
        raw_path = mock_config["raw_data_path"]
        assert os.path.exists(raw_path)

        # Check for year/month/day partitioning
        found_partition = False
        for root, dirs, files in os.walk(raw_path):
            if "year=" in root and "month=" in root and "day=" in root:
                found_partition = True
                break

        assert found_partition

    def test_checkpoint_persistence(self, mock_media_id, mock_config,
                                   mock_storage_client, mock_media_stats_response):
        """Test that checkpoints persist across sessions"""
        api_client = Mock()
        api_client.get_all_media_stats.return_value = (
            mock_media_stats_response["data"], True
        )

        # First session
        ingestion1 = MediaStatsIngestion(api_client, mock_storage_client, mock_config)
        summary1 = ingestion1.ingest_media_stats([mock_media_id], incremental=True)

        # Second session (new instance)
        ingestion2 = MediaStatsIngestion(api_client, mock_storage_client, mock_config)
        checkpoint = ingestion2._get_last_checkpoint(mock_media_id)

        assert checkpoint is not None

    def test_concurrent_ingestion_safety(self, mock_media_ids, mock_config,
                                        mock_storage_client, mock_media_stats_response):
        """Test that concurrent ingestions don't interfere with each other"""
        api_client = Mock()
        api_client.get_all_media_stats.return_value = (
            mock_media_stats_response["data"], True
        )

        ingestion = MediaStatsIngestion(api_client, mock_storage_client, mock_config)

        # Ingest multiple media concurrently (simulated)
        summary = ingestion.ingest_media_stats(mock_media_ids, incremental=False)

        # Each media should have its own checkpoint
        for media_id in mock_media_ids:
            checkpoint = ingestion._get_last_checkpoint(media_id)
            # Checkpoint might be None if ingestion failed, but should exist for successful ones
            if media_id in summary["successful_media"]:
                assert checkpoint is not None


@pytest.mark.integration
@pytest.mark.slow
class TestDataVolumeIntegration:
    """Integration tests with realistic data volumes"""

    def test_large_record_set_handling(self, mock_media_id, mock_config, mock_storage_client):
        """Test handling of large record sets"""
        api_client = Mock()

        # Simulate large dataset (1000 records)
        large_dataset = [{"id": f"record_{i}", "title": f"Video {i}"} for i in range(1000)]
        api_client.get_all_media_stats.return_value = (large_dataset, True)

        ingestion = MediaStatsIngestion(api_client, mock_storage_client, mock_config)
        summary = ingestion.ingest_media_stats([mock_media_id], incremental=False)

        assert summary["total_records"] == 1000
        assert len(summary["successful_media"]) == 1

    def test_memory_efficiency_with_streaming(self, mock_media_id, mock_config, mock_storage_client):
        """Test that large datasets are handled efficiently"""
        api_client = Mock()

        # Simulate very large dataset
        large_dataset = [{"id": f"record_{i}"} for i in range(10000)]
        api_client.get_all_media_stats.return_value = (large_dataset, True)

        ingestion = MediaStatsIngestion(api_client, mock_storage_client, mock_config)

        # This should complete without memory errors
        summary = ingestion.ingest_media_stats([mock_media_id], incremental=False)

        assert summary["total_records"] == 10000
