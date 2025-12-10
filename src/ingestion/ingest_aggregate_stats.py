#!/usr/bin/env python3
"""
Wistia Aggregate Stats Ingestion
Fetches aggregate video statistics and uploads to S3
"""

import json
import logging
import os
from datetime import datetime, date
from typing import List, Dict, Optional
import boto3
from pathlib import Path

logger = logging.getLogger(__name__)


class AggregateStatsIngestion:
    """
    Ingests aggregate video statistics from Wistia API
    Stores raw JSON in S3 with date partitioning
    """

    def __init__(self, api_client, s3_bucket_raw: str):
        self.api_client = api_client
        self.s3_bucket_raw = s3_bucket_raw
        self.s3_client = boto3.client('s3')

    def fetch_all_media(self) -> List[Dict]:
        """Fetch all media items from Wistia"""
        logger.info("Fetching all media from Wistia...")

        all_media = []
        page = 1
        per_page = 100

        while True:
            response = self.api_client.session.get(
                "https://api.wistia.com/v1/medias.json",
                params={"page": page, "per_page": per_page}
            )
            response.raise_for_status()
            media_batch = response.json()

            if not media_batch:
                break

            all_media.extend(media_batch)
            logger.info(f"  Fetched page {page}: {len(media_batch)} media items")

            if len(media_batch) < per_page:
                break

            page += 1

        logger.info(f"✅ Total media fetched: {len(all_media)}")
        return all_media

    def fetch_media_stats(self, media_id: str) -> Optional[Dict]:
        """Fetch aggregate stats for a specific media"""
        try:
            url = f"https://api.wistia.com/v1/stats/medias/{media_id}.json"
            response = self.api_client.session.get(url)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.warning(f"Could not fetch stats for {media_id}: {e}")
            return None

    def combine_media_and_stats(self, media_list: List[Dict]) -> List[Dict]:
        """Combine media metadata with their statistics"""
        combined = []

        for media in media_list:
            media_id = media.get('hashed_id')
            if not media_id:
                continue

            logger.info(f"Processing {media_id}: {media.get('name', 'Untitled')}")

            # Get stats
            stats = self.fetch_media_stats(media_id)

            # Combine
            combined_record = {
                # Media metadata
                'media_id': media_id,
                'name': media.get('name'),
                'type': media.get('type'),
                'duration': media.get('duration'),
                'created': media.get('created'),
                'updated': media.get('updated'),
                'status': media.get('status'),
                'description': media.get('description'),
                'project': media.get('project', {}),

                # Stats (if available)
                'stats': stats if stats else {},

                # Metadata
                'ingestion_timestamp': datetime.utcnow().isoformat(),
                'ingestion_date': date.today().isoformat()
            }

            combined.append(combined_record)

        logger.info(f"✅ Combined {len(combined)} media records with stats")
        return combined

    def upload_to_s3(self, data: List[Dict], run_date: date) -> str:
        """Upload data to S3 with date partitioning"""

        # Create S3 key with partitioning
        s3_key = (
            f"raw/aggregate_stats/"
            f"year={run_date.year}/"
            f"month={run_date.month:02d}/"
            f"day={run_date.day:02d}/"
            f"media_stats_{run_date.isoformat()}.json"
        )

        # Convert to JSON
        json_data = json.dumps(data, indent=2, default=str)

        # Upload
        logger.info(f"Uploading to s3://{self.s3_bucket_raw}/{s3_key}")
        self.s3_client.put_object(
            Bucket=self.s3_bucket_raw,
            Key=s3_key,
            Body=json_data.encode('utf-8'),
            ContentType='application/json'
        )

        logger.info(f"✅ Uploaded {len(data)} records to S3")
        return f"s3://{self.s3_bucket_raw}/{s3_key}"

    def run(self) -> Dict:
        """Execute the full ingestion pipeline"""

        start_time = datetime.utcnow()
        run_date = date.today()

        logger.info("=" * 60)
        logger.info("Starting Wistia Aggregate Stats Ingestion")
        logger.info(f"Run Date: {run_date}")
        logger.info("=" * 60)

        try:
            # Step 1: Fetch all media
            media_list = self.fetch_all_media()

            if not media_list:
                logger.warning("No media found!")
                return {
                    'status': 'completed',
                    'media_count': 0,
                    'success': True,
                    'message': 'No media to ingest'
                }

            # Step 2: Combine with stats
            combined_data = self.combine_media_and_stats(media_list)

            # Step 3: Upload to S3
            s3_path = self.upload_to_s3(combined_data, run_date)

            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds()

            summary = {
                'status': 'completed',
                'success': True,
                'media_count': len(combined_data),
                'with_stats': sum(1 for x in combined_data if x.get('stats')),
                's3_path': s3_path,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat(),
                'duration_seconds': duration
            }

            logger.info("\n" + "=" * 60)
            logger.info("INGESTION SUMMARY")
            logger.info("=" * 60)
            for key, value in summary.items():
                logger.info(f"{key}: {value}")
            logger.info("=" * 60)

            return summary

        except Exception as e:
            logger.error(f"❌ Ingestion failed: {e}", exc_info=True)
            return {
                'status': 'failed',
                'success': False,
                'error': str(e)
            }


def main():
    """Main entry point"""
    import logging
    from dotenv import load_dotenv
    from src.ingestion.wistia_api import WistiaAPIClient

    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    load_dotenv()

    # Get configuration
    api_token = os.getenv("WISTIA_API_TOKEN")
    s3_bucket = os.getenv("AWS_BUCKET_NAME_RAW", "wistia-raw")

    if not api_token:
        print("❌ WISTIA_API_TOKEN environment variable not set")
        return

    # Initialize clients
    api_client = WistiaAPIClient(api_token)
    ingestion = AggregateStatsIngestion(api_client, s3_bucket)

    # Run ingestion
    summary = ingestion.run()

    # Cleanup
    api_client.close()

    # Exit with appropriate code
    exit(0 if summary.get('success') else 1)


if __name__ == "__main__":
    main()
