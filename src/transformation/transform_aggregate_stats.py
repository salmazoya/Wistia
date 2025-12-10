#!/usr/bin/env python3
"""
PySpark Transformation - Aggregate Stats
Transforms raw Wistia JSON data into dimensional model
"""

import os
import sys
from datetime import datetime, date
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, lit, to_date, to_timestamp, concat_ws, md5,
    round as spark_round, when, coalesce
)
from pyspark.sql.types import *
import psycopg2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AggregateStatsTransformation:
    """Transform Wistia aggregate stats data"""

    def __init__(self, spark: SparkSession, s3_bucket_raw: str, s3_bucket_transformed: str):
        self.spark = spark
        self.s3_bucket_raw = s3_bucket_raw
        self.s3_bucket_transformed = s3_bucket_transformed

    def read_raw_data(self, run_date: date = None) -> "DataFrame":
        """Read raw JSON data from S3"""

        if run_date is None:
            run_date = date.today()

        s3_path = (
            f"s3a://{self.s3_bucket_raw}/raw/aggregate_stats/"
            f"year={run_date.year}/"
            f"month={run_date.month:02d}/"
            f"day={run_date.day:02d}/"
        )

        logger.info(f"Reading from: {s3_path}")

        df = self.spark.read.json(s3_path)
        logger.info(f"✅ Read {df.count()} records")

        return df

    def transform_dim_media(self, raw_df: "DataFrame") -> "DataFrame":
        """Transform to dim_media table"""

        logger.info("Transforming dim_media...")

        dim_media = raw_df.select(
            col("media_id"),
            col("name"),
            col("type").alias("media_type"),
            col("duration").alias("duration_seconds"),
            to_timestamp("created").alias("created_at"),
            to_timestamp("updated").alias("updated_at"),
            col("status"),
            lit(None).alias("thumbnail_url"),  # Can add if needed
            lit(None).alias("embed_url"),       # Can add if needed
            col("project.hashed_id").alias("project_id"),
            col("description"),
            lit(datetime.utcnow()).alias("dw_load_timestamp"),
            lit(datetime.utcnow()).alias("dw_update_timestamp")
        ).distinct()

        logger.info(f"✅ dim_media: {dim_media.count()} records")

        return dim_media

    def transform_fact_media_daily_stats(self, raw_df: "DataFrame", run_date: date) -> "DataFrame":
        """Transform to fact_media_daily_stats table"""

        logger.info("Transforming fact_media_daily_stats...")

        # Extract stats from nested structure
        fact_stats = raw_df.select(
            col("media_id"),
            col("duration"),
            col("stats.load_count").alias("load_count"),
            col("stats.play_count").alias("play_count"),
            col("stats.hours_watched").alias("hours_watched"),
            col("stats.engagement").alias("engagement_rate"),
            col("stats.average_percent_watched").alias("avg_percent_watched"),
            col("stats.unique_visitor_count").alias("unique_viewers"),
            col("ingestion_date")
        )

        # Add calculated fields
        fact_stats = fact_stats.withColumn(
            "stat_date",
            to_date(col("ingestion_date"))
        ).withColumn(
            "stat_id",
            md5(concat_ws("_", col("media_id"), col("stat_date")))
        ).withColumn(
            "data_source",
            lit("wistia_api")
        ).withColumn(
            "dw_load_timestamp",
            lit(datetime.utcnow())
        )

        # Select final columns
        fact_stats = fact_stats.select(
            "stat_id",
            "media_id",
            "stat_date",
            coalesce(col("load_count"), lit(0)).alias("load_count"),
            coalesce(col("play_count"), lit(0)).alias("play_count"),
            coalesce(col("hours_watched"), lit(0.0)).alias("hours_watched"),
            coalesce(col("engagement_rate"), lit(0.0)).alias("engagement_rate"),
            coalesce(col("avg_percent_watched"), lit(0.0)).alias("avg_percent_watched"),
            coalesce(col("unique_viewers"), lit(0)).alias("unique_viewers"),
            "data_source",
            "dw_load_timestamp"
        )

        logger.info(f"✅ fact_media_daily_stats: {fact_stats.count()} records")

        return fact_stats

    def write_to_s3(self, df: "DataFrame", table_name: str):
        """Write transformed data to S3 as Parquet"""

        s3_path = f"s3a://{self.s3_bucket_transformed}/transformed/{table_name}/"

        logger.info(f"Writing {table_name} to: {s3_path}")

        df.write \
            .mode("overwrite") \
            .parquet(s3_path)

        logger.info(f"✅ {table_name} written to S3")

    def load_to_redshift(self, table_name: str, redshift_conn_params: dict):
        """Load data from S3 Parquet to Redshift"""

        logger.info(f"Loading {table_name} to Redshift...")

        conn = psycopg2.connect(**redshift_conn_params)
        cursor = conn.cursor()

        # S3 path
        s3_path = f"s3://{self.s3_bucket_transformed}/transformed/{table_name}/"

        # IAM role (you'll need to configure this)
        iam_role = os.getenv("REDSHIFT_IAM_ROLE", "")

        try:
            # For dim_media, use upsert logic
            if table_name == "dim_media":
                # Create temp table
                cursor.execute(f"""
                    CREATE TEMP TABLE {table_name}_temp (LIKE {table_name});
                """)

                # Copy from S3 to temp table
                copy_sql = f"""
                    COPY {table_name}_temp
                    FROM '{s3_path}'
                    IAM_ROLE '{iam_role}'
                    FORMAT AS PARQUET;
                """
                cursor.execute(copy_sql)

                # Upsert: Delete existing, insert new
                cursor.execute(f"""
                    DELETE FROM {table_name}
                    USING {table_name}_temp
                    WHERE {table_name}.media_id = {table_name}_temp.media_id;
                """)

                cursor.execute(f"""
                    INSERT INTO {table_name}
                    SELECT * FROM {table_name}_temp;
                """)

            else:
                # For fact table, append (or delete duplicates first)
                cursor.execute(f"""
                    DELETE FROM {table_name}
                    WHERE stat_date = CURRENT_DATE;
                """)

                copy_sql = f"""
                    COPY {table_name}
                    FROM '{s3_path}'
                    IAM_ROLE '{iam_role}'
                    FORMAT AS PARQUET;
                """
                cursor.execute(copy_sql)

            conn.commit()
            logger.info(f"✅ {table_name} loaded to Redshift")

        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Failed to load {table_name}: {e}")
            raise

        finally:
            cursor.close()
            conn.close()

    def run(self, run_date: date = None, load_to_redshift: bool = True):
        """Execute full transformation pipeline"""

        logger.info("=" * 60)
        logger.info("Starting Aggregate Stats Transformation")
        logger.info("=" * 60)

        if run_date is None:
            run_date = date.today()

        try:
            # Step 1: Read raw data
            raw_df = self.read_raw_data(run_date)

            # Step 2: Transform dimensions
            dim_media = self.transform_dim_media(raw_df)

            # Step 3: Transform facts
            fact_stats = self.transform_fact_media_daily_stats(raw_df, run_date)

            # Step 4: Write to S3
            self.write_to_s3(dim_media, "dim_media")
            self.write_to_s3(fact_stats, "fact_media_daily_stats")

            # Step 5: Load to Redshift (if enabled)
            if load_to_redshift:
                redshift_params = {
                    'host': os.getenv('REDSHIFT_HOST'),
                    'port': int(os.getenv('REDSHIFT_PORT', 5439)),
                    'database': os.getenv('REDSHIFT_DATABASE'),
                    'user': os.getenv('REDSHIFT_USER'),
                    'password': os.getenv('REDSHIFT_PASSWORD')
                }

                self.load_to_redshift("dim_media", redshift_params)
                self.load_to_redshift("fact_media_daily_stats", redshift_params)

            logger.info("=" * 60)
            logger.info("✅ Transformation completed successfully")
            logger.info("=" * 60)

            return {
                'status': 'success',
                'dim_media_count': dim_media.count(),
                'fact_stats_count': fact_stats.count()
            }

        except Exception as e:
            logger.error(f"❌ Transformation failed: {e}", exc_info=True)
            return {
                'status': 'failed',
                'error': str(e)
            }


def main():
    """Main entry point"""
    from dotenv import load_dotenv
    load_dotenv()

    # AWS configuration
    aws_access_key = os.getenv("AWS_ACCESS_KEY_ID")
    aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
    aws_region = os.getenv("AWS_REGION", "us-east-1")

    # S3 buckets
    s3_bucket_raw = os.getenv("AWS_BUCKET_NAME_RAW", "wistia-raw")
    s3_bucket_transformed = os.getenv("AWS_BUCKET_NAME_TRANSFORMED", "wistia-transformed")

    # Create Spark session
    spark = SparkSession.builder \
        .appName("WistiaAggregateStatsTransformation") \
        .config("spark.jars.packages", "org.apache.hadoop:hadoop-aws:3.3.2") \
        .config("spark.hadoop.fs.s3a.access.key", aws_access_key) \
        .config("spark.hadoop.fs.s3a.secret.key", aws_secret_key) \
        .config("spark.hadoop.fs.s3a.endpoint", f"s3.{aws_region}.amazonaws.com") \
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem") \
        .getOrCreate()

    # Run transformation
    transformation = AggregateStatsTransformation(spark, s3_bucket_raw, s3_bucket_transformed)
    result = transformation.run(load_to_redshift=True)

    # Cleanup
    spark.stop()

    # Exit
    exit(0 if result['status'] == 'success' else 1)


if __name__ == "__main__":
    main()
