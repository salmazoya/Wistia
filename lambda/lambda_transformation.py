"""
AWS Lambda Handler for Wistia Analytics Transformation
Triggered by EventBridge weekly to transform raw JSON data using PySpark
"""

import json
import logging
import os
import sys
from datetime import datetime

# Configure logging for Lambda CloudWatch
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Add src directory to Python path
sys.path.insert(0, '/opt/python')  # Lambda layer path
sys.path.insert(0, os.path.dirname(__file__))

def lambda_handler(event, context):
    """
    AWS Lambda handler function for PySpark transformation

    Args:
        event: EventBridge event data
        context: Lambda context object

    Returns:
        dict: Response with status code and execution summary
    """
    logger.info("="*80)
    logger.info("🚀 LAMBDA TRANSFORMATION STARTED")
    logger.info(f"Request ID: {context.request_id}")
    logger.info(f"Function: {context.function_name}")
    logger.info(f"Remaining time: {context.get_remaining_time_in_millis()}ms")
    logger.info("="*80)

    try:
        # Import after path setup
        from src.transformation.spark_jobs import SparkTransformer, TransformationPipeline

        # Get environment variables
        input_bucket = os.environ.get('AWS_BUCKET_NAME_RAW', 'wistia-raw')
        output_bucket = os.environ.get('AWS_BUCKET_NAME_TRANSFORMED', 'wistia-transformed')
        aws_region = os.environ.get('AWS_REGION', 'us-east-1')

        logger.info(f"📦 Input Bucket: {input_bucket}")
        logger.info(f"📦 Output Bucket: {output_bucket}")
        logger.info(f"🌍 AWS Region: {aws_region}")

        # Initialize Spark transformer with S3 support
        logger.info("\n1️⃣  Initializing PySpark session...")
        transformer = SparkTransformer(
            app_name="Wistia-Lambda-Transform",
            master="local[*]",
            enable_s3=True
        )

        if not transformer.spark:
            raise Exception("Failed to initialize Spark session")

        logger.info("✅ PySpark session initialized")

        # Configure transformation pipeline
        config = {
            "input_bucket": input_bucket,
            "output_bucket": output_bucket,
            "use_s3": True
        }

        logger.info("\n2️⃣  Initializing transformation pipeline...")
        pipeline = TransformationPipeline(transformer, config)
        logger.info("✅ Pipeline initialized")

        # Run transformation
        logger.info("\n3️⃣  Running transformation...")
        logger.info(f"📖 Reading from: s3a://{input_bucket}/raw/")
        logger.info(f"💾 Writing to: s3a://{output_bucket}/transformed/")

        summary = pipeline.run_transformation()

        # Clean up Spark session
        logger.info("\n4️⃣  Cleaning up resources...")
        transformer.close()
        logger.info("✅ Spark session closed")

        # Prepare response
        response = {
            "statusCode": 200 if summary["status"] in ["completed", "completed_with_errors"] else 500,
            "body": json.dumps({
                "message": "Transformation completed",
                "summary": {
                    "status": summary["status"],
                    "start_time": summary["start_time"],
                    "end_time": summary["end_time"],
                    "tables_created": summary["tables_created"],
                    "errors": summary["errors"],
                    "input_bucket": input_bucket,
                    "output_bucket": output_bucket
                },
                "lambda_info": {
                    "request_id": context.request_id,
                    "function_name": context.function_name,
                    "memory_limit_mb": context.memory_limit_in_mb,
                    "remaining_time_ms": context.get_remaining_time_in_millis()
                }
            }, indent=2)
        }

        logger.info("\n" + "="*80)
        logger.info("✅ LAMBDA TRANSFORMATION COMPLETED SUCCESSFULLY")
        logger.info(f"Status: {summary['status']}")
        logger.info(f"Tables Created: {', '.join(summary['tables_created'])}")
        if summary["errors"]:
            logger.warning(f"Errors: {summary['errors']}")
        logger.info("="*80)

        return response

    except Exception as e:
        error_message = str(e)
        logger.error("="*80)
        logger.error("❌ LAMBDA TRANSFORMATION FAILED")
        logger.error(f"Error: {error_message}")
        logger.error("="*80, exc_info=True)

        return {
            "statusCode": 500,
            "body": json.dumps({
                "message": "Transformation failed",
                "error": error_message,
                "lambda_info": {
                    "request_id": context.request_id,
                    "function_name": context.function_name
                }
            }, indent=2)
        }


def test_handler_locally():
    """
    Test the Lambda handler locally
    Run with: python lambda_transformation.py
    """
    print("\n" + "="*80)
    print("🧪 TESTING LAMBDA HANDLER LOCALLY")
    print("="*80)

    # Mock Lambda context
    class MockContext:
        request_id = "test-request-123"
        function_name = "wistia-transformation-test"
        memory_limit_in_mb = 3008

        def get_remaining_time_in_millis(self):
            return 900000  # 15 minutes

    # Mock EventBridge event
    event = {
        "version": "0",
        "id": "test-event-id",
        "detail-type": "Scheduled Event",
        "source": "aws.events",
        "account": "123456789012",
        "time": datetime.utcnow().isoformat(),
        "region": "us-east-1",
        "resources": [
            "arn:aws:events:us-east-1:123456789012:rule/wistia-weekly-transform"
        ],
        "detail": {}
    }

    # Set environment variables for testing
    if not os.environ.get('AWS_BUCKET_NAME_RAW'):
        os.environ['AWS_BUCKET_NAME_RAW'] = 'wistia-raw'
    if not os.environ.get('AWS_BUCKET_NAME_TRANSFORMED'):
        os.environ['AWS_BUCKET_NAME_TRANSFORMED'] = 'wistia-transformed'

    # Run handler
    context = MockContext()
    result = lambda_handler(event, context)

    print("\n" + "="*80)
    print("📊 TEST RESULTS")
    print("="*80)
    print(f"Status Code: {result['statusCode']}")
    print(f"Response Body:\n{result['body']}")
    print("="*80)

    return result


if __name__ == "__main__":
    # Configure logging for local testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Load environment variables from .env file for local testing
    try:
        from dotenv import load_dotenv
        load_dotenv()
        print("✅ Loaded environment variables from .env file")
    except ImportError:
        print("⚠️  python-dotenv not installed, using system environment variables")

    # Run local test
    test_handler_locally()
