#!/usr/bin/env python3
"""
Simple transformation and load to Redshift
Uses pandas instead of PySpark for smaller datasets
"""

import os
import json
import boto3
import pandas as pd
import psycopg2
from datetime import datetime, date
from dotenv import load_dotenv
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_from_s3(bucket: str, key: str) -> dict:
    """Load JSON data from S3"""
    s3 = boto3.client('s3')
    response = s3.get_object(Bucket=bucket, Key=key)
    return json.loads(response['Body'].read())


def transform_to_dim_media(data: list) -> pd.DataFrame:
    """Transform to dim_media DataFrame"""
    logger.info("Transforming dim_media...")

    records = []
    for item in data:
        records.append({
            'media_id': item['media_id'],
            'name': item['name'],
            'media_type': item.get('type'),
            'duration_seconds': item.get('duration'),
            'created_at': item.get('created'),
            'updated_at': item.get('updated'),
            'status': item.get('status'),
            'thumbnail_url': None,
            'embed_url': None,
            'project_id': item.get('project', {}).get('hashed_id'),
            'description': item.get('description'),
            'dw_load_timestamp': datetime.utcnow(),
            'dw_update_timestamp': datetime.utcnow()
        })

    df = pd.DataFrame(records)
    logger.info(f"✅ dim_media: {len(df)} records")
    return df


def transform_to_fact_stats(data: list, run_date: date) -> pd.DataFrame:
    """Transform to fact_media_daily_stats DataFrame"""
    logger.info("Transforming fact_media_daily_stats...")

    records = []
    for item in data:
        stats = item.get('stats', {})

        record = {
            'stat_id': f"{item['media_id']}_{run_date.isoformat()}",
            'media_id': item['media_id'],
            'stat_date': run_date,
            'load_count': stats.get('load_count', 0) or 0,
            'play_count': stats.get('play_count', 0) or 0,
            'hours_watched': stats.get('hours_watched', 0.0) or 0.0,
            'engagement_rate': stats.get('engagement', 0.0) or 0.0,
            'avg_percent_watched': stats.get('average_percent_watched', 0.0) or 0.0,
            'unique_viewers': stats.get('unique_visitor_count', 0) or 0,
            'data_source': 'wistia_api',
            'dw_load_timestamp': datetime.utcnow()
        }
        records.append(record)

    df = pd.DataFrame(records)
    logger.info(f"✅ fact_media_daily_stats: {len(df)} records")
    return df


def load_to_redshift(df: pd.DataFrame, table_name: str, conn):
    """Load DataFrame to Redshift table"""
    logger.info(f"Loading {table_name} to Redshift...")

    cursor = conn.cursor()

    try:
        if table_name == 'dim_media':
            # Upsert logic for dim_media
            for _, row in df.iterrows():
                # Check if exists
                cursor.execute(
                    f"SELECT 1 FROM {table_name} WHERE media_id = %s",
                    (row['media_id'],)
                )

                if cursor.fetchone():
                    # Update
                    cursor.execute(f"""
                        UPDATE {table_name}
                        SET name = %s, media_type = %s, duration_seconds = %s,
                            updated_at = %s, status = %s, project_id = %s,
                            description = %s, dw_update_timestamp = %s
                        WHERE media_id = %s
                    """, (
                        row['name'], row['media_type'], row['duration_seconds'],
                        row['updated_at'], row['status'], row['project_id'],
                        row['description'], row['dw_update_timestamp'],
                        row['media_id']
                    ))
                else:
                    # Insert
                    cursor.execute(f"""
                        INSERT INTO {table_name}
                        (media_id, name, media_type, duration_seconds, created_at,
                         updated_at, status, project_id, description,
                         dw_load_timestamp, dw_update_timestamp)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        row['media_id'], row['name'], row['media_type'],
                        row['duration_seconds'], row['created_at'],
                        row['updated_at'], row['status'], row['project_id'],
                        row['description'], row['dw_load_timestamp'],
                        row['dw_update_timestamp']
                    ))

        else:
            # For fact table, delete today's data first, then insert
            cursor.execute(f"""
                DELETE FROM {table_name}
                WHERE stat_date = CURRENT_DATE
            """)
            logger.info(f"  Deleted existing records for today")

            # Batch insert
            for _, row in df.iterrows():
                cursor.execute(f"""
                    INSERT INTO {table_name}
                    (stat_id, media_id, stat_date, load_count, play_count,
                     hours_watched, engagement_rate, avg_percent_watched,
                     unique_viewers, data_source, dw_load_timestamp)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    row['stat_id'], row['media_id'], row['stat_date'],
                    row['load_count'], row['play_count'], row['hours_watched'],
                    row['engagement_rate'], row['avg_percent_watched'],
                    row['unique_viewers'], row['data_source'],
                    row['dw_load_timestamp']
                ))

        conn.commit()
        logger.info(f"✅ {table_name} loaded successfully ({len(df)} records)")

    except Exception as e:
        conn.rollback()
        logger.error(f"❌ Failed to load {table_name}: {e}")
        raise


def main():
    """Main execution"""
    load_dotenv()

    logger.info("=" * 60)
    logger.info("Starting Data Load to Redshift")
    logger.info("=" * 60)

    # Configuration
    s3_bucket = os.getenv("AWS_BUCKET_NAME_RAW", "wistia-raw")
    run_date = date.today()
    s3_key = (
        f"raw/aggregate_stats/"
        f"year={run_date.year}/"
        f"month={run_date.month:02d}/"
        f"day={run_date.day:02d}/"
        f"media_stats_{run_date.isoformat()}.json"
    )

    # Step 1: Load data from S3
    logger.info(f"Loading data from s3://{s3_bucket}/{s3_key}")
    data = load_from_s3(s3_bucket, s3_key)
    logger.info(f"✅ Loaded {len(data)} records from S3\n")

    # Step 2: Transform
    dim_media = transform_to_dim_media(data)
    fact_stats = transform_to_fact_stats(data, run_date)

    # Step 3: Connect to Redshift
    logger.info("Connecting to Redshift...")
    conn = psycopg2.connect(
        host=os.getenv('REDSHIFT_HOST'),
        port=int(os.getenv('REDSHIFT_PORT', 5439)),
        database=os.getenv('REDSHIFT_DATABASE'),
        user=os.getenv('REDSHIFT_USER'),
        password=os.getenv('REDSHIFT_PASSWORD')
    )
    logger.info("✅ Connected to Redshift\n")

    # Step 4: Load to Redshift
    load_to_redshift(dim_media, 'dim_media', conn)
    load_to_redshift(fact_stats, 'fact_media_daily_stats', conn)

    # Cleanup
    conn.close()

    logger.info("\n" + "=" * 60)
    logger.info("✅ Data load completed successfully!")
    logger.info("=" * 60)

    # Verify
    conn = psycopg2.connect(
        host=os.getenv('REDSHIFT_HOST'),
        port=int(os.getenv('REDSHIFT_PORT', 5439)),
        database=os.getenv('REDSHIFT_DATABASE'),
        user=os.getenv('REDSHIFT_USER'),
        password=os.getenv('REDSHIFT_PASSWORD')
    )
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM dim_media")
    media_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM fact_media_daily_stats")
    stats_count = cursor.fetchone()[0]

    logger.info(f"\n📊 Data in Redshift:")
    logger.info(f"   dim_media: {media_count} records")
    logger.info(f"   fact_media_daily_stats: {stats_count} records")

    conn.close()


if __name__ == "__main__":
    main()
