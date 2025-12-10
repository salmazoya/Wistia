"""
Media Stats Ingestion Module
Handles incremental ingestion of media-level analytics from Wistia API
"""

import json
import logging
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import hashlib

logger = logging.getLogger(__name__)


class MediaStatsIngestion:
    """
    Manages incremental ingestion of media-level statistics
    
    Features:
    - Incremental fetching based on last ingestion timestamp
    - Raw data storage with partitioning by date
    - Tracking of ingestion metadata (checkpoints)
    - Deduplication handling
    """
    
    def __init__(self, api_client, storage_client, config: Dict):
        """
        Initialize media stats ingestion
        
        Args:
            api_client: WistiaAPIClient instance
            storage_client: S3StorageClient or local storage instance
            config: Configuration dictionary with paths and settings
        """
        self.api_client = api_client
        self.storage_client = storage_client
        self.config = config
        self.raw_data_path = config.get("raw_data_path", "/tmp/wistia/raw")
        self.checkpoint_path = config.get("checkpoint_path", "/tmp/wistia/checkpoints")
        
        # Create directories if they don't exist
        os.makedirs(self.raw_data_path, exist_ok=True)
        os.makedirs(self.checkpoint_path, exist_ok=True)
    
    def _get_last_checkpoint(self, media_id: str) -> Optional[datetime]:
        """
        Retrieve the last successful ingestion timestamp for a media
        
        Args:
            media_id: Wistia media ID
            
        Returns:
            Last checkpoint datetime or None if no previous checkpoint
        """
        checkpoint_file = os.path.join(
            self.checkpoint_path, 
            f"{media_id}_media_checkpoint.json"
        )
        
        try:
            if os.path.exists(checkpoint_file):
                with open(checkpoint_file, 'r') as f:
                    checkpoint_data = json.load(f)
                    last_timestamp = checkpoint_data.get("last_ingestion_time")
                    if last_timestamp:
                        return datetime.fromisoformat(last_timestamp)
        except Exception as e:
            logger.warning(f"Failed to load checkpoint for {media_id}: {str(e)}")
        
        return None
    
    def _save_checkpoint(self, media_id: str, timestamp: datetime, record_count: int):
        """
        Save ingestion checkpoint
        
        Args:
            media_id: Wistia media ID
            timestamp: Ingestion completion timestamp
            record_count: Number of records ingested
        """
        checkpoint_file = os.path.join(
            self.checkpoint_path,
            f"{media_id}_media_checkpoint.json"
        )
        
        checkpoint_data = {
            "media_id": media_id,
            "last_ingestion_time": timestamp.isoformat(),
            "record_count": record_count,
            "checkpoint_saved_at": datetime.utcnow().isoformat()
        }
        
        try:
            with open(checkpoint_file, 'w') as f:
                json.dump(checkpoint_data, f, indent=2)
            logger.info(f"✅ Checkpoint saved for {media_id}: {record_count} records")
        except Exception as e:
            logger.error(f"Failed to save checkpoint for {media_id}: {str(e)}")
    
    def _get_partition_path(self, media_id: str, timestamp: datetime) -> str:
        """
        Get S3/storage path with date-based partitioning
        
        Format: raw/media/year=YYYY/month=MM/day=DD/media_id/
        
        Args:
            media_id: Wistia media ID
            timestamp: Timestamp for partitioning
            
        Returns:
            Partitioned path string
        """
        year = timestamp.strftime("%Y")
        month = timestamp.strftime("%m")
        day = timestamp.strftime("%d")
        
        return f"raw/media/year={year}/month={month}/day={day}/{media_id}"
    
    def _save_raw_data(self, media_id: str, records: List[Dict], 
                      timestamp: datetime) -> Tuple[str, bool]:
        """
        Save raw API response to storage
        
        Args:
            media_id: Wistia media ID
            records: List of record dictionaries
            timestamp: Ingestion timestamp for partitioning
            
        Returns:
            Tuple of (file_path, success_flag)
        """
        partition_path = self._get_partition_path(media_id, timestamp)
        
        # Create filename with timestamp
        filename = f"{media_id}_media_stats_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"
        file_path = os.path.join(self.raw_data_path, partition_path, filename)
        
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        raw_data = {
            "media_id": media_id,
            "ingestion_timestamp": timestamp.isoformat(),
            "record_count": len(records),
            "records": records,
            "data_type": "media_stats"
        }
        
        try:
            with open(file_path, 'w') as f:
                json.dump(raw_data, f, indent=2)
            
            logger.info(f"✅ Saved {len(records)} media stats to {file_path}")
            
            # Upload to S3 if storage client available
            if hasattr(self.storage_client, 'upload_file'):
                s3_path = f"{partition_path}/{filename}"
                success = self.storage_client.upload_file(file_path, s3_path)
                if success:
                    logger.info(f"✅ Uploaded to S3: s3://{self.config.get('bucket_name')}/{s3_path}")
                    return s3_path, True
            
            return file_path, True
            
        except Exception as e:
            logger.error(f"❌ Failed to save raw data: {str(e)}")
            return "", False
    
    def ingest_media_stats(self, media_ids: List[str], 
                          incremental: bool = True) -> Dict:
        """
        Perform incremental ingestion of media stats
        
        Args:
            media_ids: List of media IDs to ingest
            incremental: If True, only fetch updated records
            
        Returns:
            Ingestion summary dictionary
        """
        summary = {
            "start_time": datetime.utcnow().isoformat(),
            "media_count": len(media_ids),
            "total_records": 0,
            "successful_media": [],
            "failed_media": [],
            "status": "in_progress"
        }
        
        logger.info(f"Starting media stats ingestion for {len(media_ids)} media(s)")
        
        for media_id in media_ids:
            try:
                # Determine since timestamp for incremental fetch
                since = None
                if incremental:
                    last_checkpoint = self._get_last_checkpoint(media_id)
                    if last_checkpoint:
                        # Fetch data since last successful ingestion
                        since = last_checkpoint
                        logger.info(f"Incremental fetch for {media_id} since {since.isoformat()}")
                    else:
                        logger.info(f"First-time full fetch for {media_id}")
                
                # Fetch all records with pagination
                records, success = self.api_client.get_all_media_stats(
                    media_id=media_id,
                    per_page=100,
                    since=since
                )
                
                if not success or not records:
                    logger.warning(f"⚠️ No records retrieved for {media_id}")
                    summary["failed_media"].append(media_id)
                    continue
                
                # Save raw data
                ingestion_time = datetime.utcnow()
                file_path, save_success = self._save_raw_data(
                    media_id, records, ingestion_time
                )
                
                if save_success:
                    # Update checkpoint
                    self._save_checkpoint(media_id, ingestion_time, len(records))
                    summary["successful_media"].append(media_id)
                    summary["total_records"] += len(records)
                    logger.info(f"✅ Successfully ingested {len(records)} records for {media_id}")
                else:
                    summary["failed_media"].append(media_id)
                    logger.error(f"❌ Failed to save data for {media_id}")
                
            except Exception as e:
                logger.error(f"❌ Exception during ingestion of {media_id}: {str(e)}")
                summary["failed_media"].append(media_id)
        
        summary["end_time"] = datetime.utcnow().isoformat()
        summary["status"] = "completed"
        summary["success_rate"] = len(summary["successful_media"]) / len(media_ids) if media_ids else 0
        
        logger.info(f"\n{'='*60}")
        logger.info(f"Media Stats Ingestion Summary:")
        logger.info(f"Total Media: {summary['media_count']}")
        logger.info(f"Successful: {len(summary['successful_media'])}")
        logger.info(f"Failed: {len(summary['failed_media'])}")
        logger.info(f"Total Records: {summary['total_records']}")
        logger.info(f"Success Rate: {summary['success_rate']*100:.1f}%")
        logger.info(f"{'='*60}\n")
        
        return summary
    
    def get_ingestion_stats(self, media_id: str) -> Optional[Dict]:
        """
        Get ingestion statistics for a specific media
        
        Args:
            media_id: Wistia media ID
            
        Returns:
            Statistics dictionary or None
        """
        checkpoint_file = os.path.join(
            self.checkpoint_path,
            f"{media_id}_media_checkpoint.json"
        )
        
        try:
            if os.path.exists(checkpoint_file):
                with open(checkpoint_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read statistics: {str(e)}")
        
        return None


def main():
    """
    Test the media stats ingestion
    Run with: python -m src.ingestion.ingest_media_stats
    """
    import logging
    from dotenv import load_dotenv
    from src.ingestion.wistia_api import WistiaAPIClient
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    load_dotenv()
    api_token = os.getenv("WISTIA_API_TOKEN")
    
    if not api_token:
        print("❌ WISTIA_API_TOKEN environment variable not set")
        return
    
    # Initialize API client
    api_client = WistiaAPIClient(api_token)
    
    # Mock storage client for local testing
    class MockStorageClient:
        def upload_file(self, local_path, s3_path):
            return True
    
    storage_client = MockStorageClient()
    
    # Initialize ingestion
    config = {
        "raw_data_path": "/tmp/wistia/raw",
        "checkpoint_path": "/tmp/wistia/checkpoints",
        "bucket_name": "wistia-analytics"
    }
    
    ingestion = MediaStatsIngestion(api_client, storage_client, config)
    
    # Run ingestion
    media_ids = ["v08dlrgr7v", "gskhw4w4lm"]
    summary = ingestion.ingest_media_stats(media_ids, incremental=True)
    
    # Print summary
    print("\n" + "="*60)
    print("INGESTION SUMMARY")
    print("="*60)
    for key, value in summary.items():
        print(f"{key}: {value}")
    
    api_client.close()


if __name__ == "__main__":
    main()
