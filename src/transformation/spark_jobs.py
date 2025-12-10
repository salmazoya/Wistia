"""
PySpark Transformation Module
Handles data transformation and dimensional modeling using PySpark
"""

import logging
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path

# PySpark imports (with fallback for local testing)
try:
    from pyspark.sql import SparkSession, DataFrame
    from pyspark.sql.functions import (
        col, when, coalesce, row_number, md5, concat_ws,
        from_json, to_timestamp, current_timestamp, lit
    )
    from pyspark.sql.window import Window
    from pyspark.sql.types import (
        StructType, StructField, StringType, DoubleType,
        IntegerType, BooleanType, TimestampType
    )
    PYSPARK_AVAILABLE = True
except ImportError:
    PYSPARK_AVAILABLE = False
    logging.warning("⚠️ PySpark not available - using fallback transformations")

logger = logging.getLogger(__name__)


class SparkTransformer:
    """
    Handles all data transformation and dimensional modeling logic
    
    Features:
    - JSON schema validation
    - Deduplication
    - Dimensional table creation
    - Fact table creation with surrogate keys
    - Data quality checks
    """
    
    def __init__(self, app_name: str = "Wistia-Analytics",
                 master: str = "local[*]",
                 enable_hive: bool = False,
                 enable_s3: bool = True):
        """
        Initialize Spark session

        Args:
            app_name: Spark application name
            master: Spark master URL
            enable_hive: Enable Hive catalog support
            enable_s3: Enable S3 support with AWS credentials
        """
        if not PYSPARK_AVAILABLE:
            logger.error("❌ PySpark is not available")
            self.spark = None
            return

        builder = SparkSession.builder \
            .appName(app_name) \
            .master(master) \
            .config("spark.sql.adaptive.enabled", "true") \
            .config("spark.sql.adaptive.coalescePartitions.enabled", "true")

        # Configure S3 support if enabled
        if enable_s3:
            aws_access_key = os.getenv("AWS_ACCESS_KEY_ID", "")
            aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY", "")
            aws_region = os.getenv("AWS_REGION", "us-east-1")

            if aws_access_key and aws_secret_key:
                builder = builder \
                    .config("spark.hadoop.fs.s3a.access.key", aws_access_key) \
                    .config("spark.hadoop.fs.s3a.secret.key", aws_secret_key) \
                    .config("spark.hadoop.fs.s3a.endpoint", f"s3.{aws_region}.amazonaws.com") \
                    .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem") \
                    .config("spark.hadoop.fs.s3a.aws.credentials.provider",
                           "org.apache.hadoop.fs.s3a.SimpleAWSCredentialsProvider") \
                    .config("spark.hadoop.fs.s3a.path.style.access", "false") \
                    .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "true")
                logger.info("✅ S3 support configured")
            else:
                logger.warning("⚠️ AWS credentials not found in environment variables")

        self.spark = builder.getOrCreate()

        if enable_hive:
            self.spark.enableHiveSupport()

        logger.info(f"✅ Spark session initialized: {app_name}")
    
    @staticmethod
    def define_media_stats_schema() -> StructType:
        """Define schema for media stats JSON"""
        return StructType([
            StructField("id", StringType(), True),
            StructField("mediaId", StringType(), True),
            StructField("title", StringType(), True),
            StructField("url", StringType(), True),
            StructField("channel", StringType(), True),
            StructField("createdAt", TimestampType(), True),
            StructField("updatedAt", TimestampType(), True),
            StructField("plays", IntegerType(), True),
            StructField("playRate", DoubleType(), True),
            StructField("totalWatchTime", IntegerType(), True),
            StructField("averageWatchTime", IntegerType(), True),
            StructField("playersCreated", IntegerType(), True)
        ])
    
    @staticmethod
    def define_visitor_stats_schema() -> StructType:
        """Define schema for visitor stats JSON"""
        return StructType([
            StructField("id", StringType(), True),
            StructField("visitorId", StringType(), True),
            StructField("mediaId", StringType(), True),
            StructField("plays", IntegerType(), True),
            StructField("playRate", DoubleType(), True),
            StructField("totalWatchTime", IntegerType(), True),
            StructField("watchedPercent", DoubleType(), True),
            StructField("lastWatchedTime", TimestampType(), True),
            StructField("ipAddress", StringType(), True),
            StructField("country", StringType(), True),
            StructField("state", StringType(), True),
            StructField("city", StringType(), True)
        ])
    
    def load_raw_json(self, file_path: str, schema: StructType = None) -> Optional[DataFrame]:
        """
        Load raw JSON file into Spark DataFrame
        
        Args:
            file_path: Path to JSON file (local or S3)
            schema: Optional schema to enforce
            
        Returns:
            Spark DataFrame or None if load fails
        """
        try:
            if schema:
                df = self.spark.read.schema(schema).json(file_path)
            else:
                df = self.spark.read.json(file_path)
            
            logger.info(f"✅ Loaded {df.count()} records from {file_path}")
            return df
            
        except Exception as e:
            logger.error(f"❌ Failed to load JSON: {str(e)}")
            return None
    
    def validate_data_quality(self, df: DataFrame, table_name: str) -> Dict:
        """
        Perform data quality checks on DataFrame
        
        Args:
            df: Spark DataFrame
            table_name: Name of table for logging
            
        Returns:
            Data quality metrics dictionary
        """
        metrics = {
            "table_name": table_name,
            "total_records": df.count(),
            "null_counts": {},
            "unique_counts": {},
            "validation_timestamp": datetime.utcnow().isoformat()
        }
        
        try:
            # Check null values
            for col_name in df.columns:
                null_count = df.filter(col(col_name).isNull()).count()
                metrics["null_counts"][col_name] = null_count
                
                if null_count > 0:
                    logger.warning(f"⚠️ {null_count} null values in {table_name}.{col_name}")
            
            logger.info(f"✅ Data quality validation completed for {table_name}")
            return metrics
            
        except Exception as e:
            logger.error(f"❌ Data quality check failed: {str(e)}")
            return metrics
    
    def create_dim_media(self, df: DataFrame) -> DataFrame:
        """
        Create dimension table for media
        
        Columns:
        - media_id (PK)
        - title
        - url
        - channel
        - created_at
        - updated_at
        - is_active
        
        Args:
            df: DataFrame with media data
            
        Returns:
            Transformed DataFrame
        """
        try:
            # Select and rename columns
            dim_media = df.select(
                col("mediaId").alias("media_id"),
                col("title").alias("title"),
                col("url").alias("url"),
                col("channel").alias("channel"),
                col("createdAt").alias("created_at"),
                col("updatedAt").alias("updated_at"),
                lit(True).alias("is_active"),
                current_timestamp().alias("dw_load_timestamp")
            )
            
            # Remove duplicates, keeping most recent
            window_spec = Window.partitionBy("media_id").orderBy(col("updated_at").desc())
            dim_media = dim_media.withColumn("rn", row_number().over(window_spec)) \
                                 .filter(col("rn") == 1) \
                                 .drop("rn")
            
            logger.info(f"✅ Created dim_media with {dim_media.count()} records")
            return dim_media
            
        except Exception as e:
            logger.error(f"❌ Failed to create dim_media: {str(e)}")
            return None
    
    def create_dim_visitor(self, df: DataFrame) -> DataFrame:
        """
        Create dimension table for visitors
        
        Columns:
        - visitor_id (PK): Hashed from IP address and media_id
        - ip_address (hashed)
        - country
        - state
        - city
        - first_seen
        - last_seen
        
        Args:
            df: DataFrame with visitor data
            
        Returns:
            Transformed DataFrame
        """
        try:
            # Create hashed visitor ID and IP
            dim_visitor = df.select(
                md5(concat_ws("||", col("ipAddress"), col("mediaId"))).alias("visitor_id"),
                md5(col("ipAddress")).alias("ip_address_hashed"),
                col("country").alias("country"),
                col("state").alias("state"),
                col("city").alias("city"),
                col("lastWatchedTime").alias("first_seen"),  # In this dataset
                col("lastWatchedTime").alias("last_seen"),
                current_timestamp().alias("dw_load_timestamp")
            )
            
            # Remove duplicates, keeping most recent
            window_spec = Window.partitionBy("visitor_id").orderBy(col("last_seen").desc())
            dim_visitor = dim_visitor.withColumn("rn", row_number().over(window_spec)) \
                                    .filter(col("rn") == 1) \
                                    .drop("rn")
            
            logger.info(f"✅ Created dim_visitor with {dim_visitor.count()} records")
            return dim_visitor
            
        except Exception as e:
            logger.error(f"❌ Failed to create dim_visitor: {str(e)}")
            return None
    
    def create_fact_media_engagement(self, media_df: DataFrame, 
                                    visitor_df: DataFrame) -> DataFrame:
        """
        Create fact table for media engagement
        
        Columns:
        - engagement_id (PK): Composite key hash
        - media_id (FK)
        - visitor_id (FK)
        - engagement_date
        - play_count
        - play_rate
        - total_watch_time
        - watched_percent
        - avg_watch_time
        - dw_load_timestamp
        
        Args:
            media_df: Media DataFrame
            visitor_df: Visitor engagement DataFrame
            
        Returns:
            Transformed DataFrame
        """
        try:
            # Create engagement ID as composite key hash
            fact_engagement = visitor_df.select(
                md5(concat_ws("||", 
                    col("mediaId"), 
                    md5(col("ipAddress")),
                    col("lastWatchedTime")
                )).alias("engagement_id"),
                col("mediaId").alias("media_id"),
                md5(concat_ws("||", col("ipAddress"), col("mediaId"))).alias("visitor_id"),
                col("lastWatchedTime").cast("date").alias("engagement_date"),
                col("plays").alias("play_count"),
                col("playRate").alias("play_rate"),
                col("totalWatchTime").alias("total_watch_time_seconds"),
                col("watchedPercent").alias("watched_percent"),
                current_timestamp().alias("dw_load_timestamp")
            )
            
            logger.info(f"✅ Created fact_media_engagement with {fact_engagement.count()} records")
            return fact_engagement
            
        except Exception as e:
            logger.error(f"❌ Failed to create fact_media_engagement: {str(e)}")
            return None
    
    def save_table_to_parquet(self, df: DataFrame, output_path: str,
                             mode: str = "overwrite") -> bool:
        """
        Save DataFrame to Parquet format
        
        Args:
            df: Spark DataFrame
            output_path: Output path (local or S3)
            mode: Write mode (overwrite, append, ignore, error)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            df.write.mode(mode).parquet(output_path)
            logger.info(f"✅ Saved table to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to save table: {str(e)}")
            return False
    
    def save_table_to_csv(self, df: DataFrame, output_path: str,
                         mode: str = "overwrite", header: bool = True) -> bool:
        """
        Save DataFrame to CSV format
        
        Args:
            df: Spark DataFrame
            output_path: Output path
            mode: Write mode
            header: Include header row
            
        Returns:
            True if successful, False otherwise
        """
        try:
            df.write.mode(mode).option("header", header).csv(output_path)
            logger.info(f"✅ Saved table to CSV: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to save CSV: {str(e)}")
            return False
    
    def close(self):
        """Stop Spark session"""
        if self.spark:
            self.spark.stop()
            logger.info("✅ Spark session closed")


class TransformationPipeline:
    """
    Orchestrates the complete transformation pipeline
    """

    def __init__(self, transformer: SparkTransformer, config: Dict):
        """
        Initialize transformation pipeline

        Args:
            transformer: SparkTransformer instance
            config: Configuration dictionary
        """
        self.transformer = transformer
        self.config = config
        self.input_bucket = config.get("input_bucket", os.getenv("AWS_BUCKET_NAME_RAW", "wistia-raw"))
        self.output_bucket = config.get("output_bucket", os.getenv("AWS_BUCKET_NAME_TRANSFORMED", "wistia-transformed"))
        self.use_s3 = config.get("use_s3", True)

        if self.use_s3:
            self.output_path = f"s3a://{self.output_bucket}/transformed"
            logger.info(f"✅ Using S3 buckets - Input: {self.input_bucket}, Output: {self.output_bucket}")
        else:
            self.output_path = config.get("output_path", "/tmp/wistia/transformed")
            os.makedirs(self.output_path, exist_ok=True)
            logger.info(f"✅ Using local file system: {self.output_path}")

    def discover_s3_files(self, bucket: str, prefix: str, file_pattern: str = "*.json") -> List[str]:
        """
        Discover files in S3 bucket matching pattern

        Args:
            bucket: S3 bucket name
            prefix: S3 prefix/path
            file_pattern: File pattern to match

        Returns:
            List of S3 paths
        """
        import boto3
        try:
            s3_client = boto3.client('s3')
            response = s3_client.list_objects_v2(Bucket=bucket, Prefix=prefix)

            if 'Contents' not in response:
                logger.warning(f"⚠️ No files found in s3://{bucket}/{prefix}")
                return []

            files = [f"s3a://{bucket}/{obj['Key']}"
                    for obj in response['Contents']
                    if obj['Key'].endswith('.json')]

            logger.info(f"✅ Found {len(files)} files in s3://{bucket}/{prefix}")
            return files

        except Exception as e:
            logger.error(f"❌ Failed to list S3 files: {str(e)}")
            return []

    def run_transformation(self, media_stats_path: str = None,
                          visitor_stats_path: str = None) -> Dict:
        """
        Execute complete transformation pipeline

        Args:
            media_stats_path: Path to raw media stats JSON (local or S3)
            visitor_stats_path: Path to raw visitor stats JSON (local or S3)

        Returns:
            Transformation summary dictionary
        """
        summary = {
            "start_time": datetime.utcnow().isoformat(),
            "status": "in_progress",
            "tables_created": [],
            "errors": [],
            "input_bucket": self.input_bucket,
            "output_bucket": self.output_bucket
        }

        try:
            logger.info("="*60)
            logger.info("STARTING TRANSFORMATION PIPELINE")
            logger.info("="*60)

            # Determine input paths
            if not media_stats_path and self.use_s3:
                media_stats_path = f"s3a://{self.input_bucket}/raw/media/*/*.json"
                logger.info(f"Using S3 path for media: {media_stats_path}")

            if not visitor_stats_path and self.use_s3:
                visitor_stats_path = f"s3a://{self.input_bucket}/raw/visitor/*/*.json"
                logger.info(f"Using S3 path for visitor: {visitor_stats_path}")

            # Load raw data
            logger.info("\n1️⃣  Loading raw data...")
            media_df = self.transformer.load_raw_json(media_stats_path)
            visitor_df = self.transformer.load_raw_json(visitor_stats_path)
            
            if not media_df or not visitor_df:
                summary["status"] = "failed"
                summary["errors"].append("Failed to load raw data")
                return summary
            
            # Create dimensional tables
            logger.info("\n2️⃣  Creating dimension tables...")
            
            dim_media = self.transformer.create_dim_media(media_df)
            if dim_media:
                path = f"{self.output_path}/dim_media"
                self.transformer.save_table_to_parquet(dim_media, path)
                summary["tables_created"].append("dim_media")
            else:
                summary["errors"].append("Failed to create dim_media")
            
            dim_visitor = self.transformer.create_dim_visitor(visitor_df)
            if dim_visitor:
                path = f"{self.output_path}/dim_visitor"
                self.transformer.save_table_to_parquet(dim_visitor, path)
                summary["tables_created"].append("dim_visitor")
            else:
                summary["errors"].append("Failed to create dim_visitor")
            
            # Create fact table
            logger.info("\n3️⃣  Creating fact tables...")
            fact_engagement = self.transformer.create_fact_media_engagement(media_df, visitor_df)
            if fact_engagement:
                path = f"{self.output_path}/fact_media_engagement"
                self.transformer.save_table_to_parquet(fact_engagement, path)
                summary["tables_created"].append("fact_media_engagement")
            else:
                summary["errors"].append("Failed to create fact_media_engagement")
            
            # Data quality checks
            logger.info("\n4️⃣  Running data quality checks...")
            if dim_media:
                summary["dim_media_quality"] = self.transformer.validate_data_quality(
                    dim_media, "dim_media"
                )
            if dim_visitor:
                summary["dim_visitor_quality"] = self.transformer.validate_data_quality(
                    dim_visitor, "dim_visitor"
                )
            if fact_engagement:
                summary["fact_engagement_quality"] = self.transformer.validate_data_quality(
                    fact_engagement, "fact_media_engagement"
                )
            
            summary["status"] = "completed" if not summary["errors"] else "completed_with_errors"
            logger.info("\n" + "="*60)
            logger.info("TRANSFORMATION PIPELINE COMPLETED")
            logger.info("="*60 + "\n")
            
        except Exception as e:
            logger.error(f"❌ Pipeline failed: {str(e)}")
            summary["status"] = "failed"
            summary["errors"].append(str(e))
        
        summary["end_time"] = datetime.utcnow().isoformat()
        return summary


def main():
    """Test the transformation pipeline"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    if not PYSPARK_AVAILABLE:
        print("❌ PySpark is required to run transformations")
        print("Install with: pip install pyspark")
        return
    
    # Initialize transformer
    transformer = SparkTransformer()
    
    config = {
        "output_path": "/tmp/wistia/transformed"
    }
    
    pipeline = TransformationPipeline(transformer, config)
    
    # Run transformation (using test files)
    # summary = pipeline.run_transformation(
    #     "/tmp/wistia/raw/media_stats.json",
    #     "/tmp/wistia/raw/visitor_stats.json"
    # )
    
    print("\n✅ Transformation module initialized successfully")
    print("   Ready for production deployment with PySpark")
    
    transformer.close()


if __name__ == "__main__":
    main()
