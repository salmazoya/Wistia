# AWS Lambda + PySpark Setup Guide

Complete guide for deploying Wistia Analytics transformation pipeline on AWS Lambda with PySpark.

## Architecture Overview

```
┌─────────────────┐
│ Wistia API      │
└────────┬────────┘
         │ (Python ingestion script)
         ▼
┌─────────────────────────────────────┐
│ S3: wistia-raw                      │
│ - raw/media/year=YYYY/month=MM/... │
│ - raw/visitor/year=YYYY/month=MM/..│
└────────┬────────────────────────────┘
         │
         │ (EventBridge trigger - Weekly)
         ▼
┌─────────────────────────────────────┐
│ Lambda: wistia-transformation       │
│ - PySpark (local[*] mode)           │
│ - 3GB memory, 900s timeout          │
│ - Reads from S3 (s3a://)            │
│ - Transforms data                   │
│ - Writes Parquet to S3              │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────┐
│ S3: wistia-transformed              │
│ - transformed/dim_media/            │
│ - transformed/dim_visitor/          │
│ - transformed/fact_media_engagement/│
└─────────────────────────────────────┘
```

---

## Prerequisites

### Required AWS Services
- ✅ S3 Buckets (2): `wistia-raw` and `wistia-transformed`
- ✅ Lambda Function
- ✅ IAM Roles and Policies
- ✅ EventBridge (for scheduling)
- ✅ CloudWatch (for logs)

### Required Tools
- AWS CLI v2
- Python 3.9+
- Docker (for building Lambda layers)
- Git

---

## Step 1: Create S3 Buckets

```bash
# Set variables
RAW_BUCKET="wistia-raw"
TRANSFORMED_BUCKET="wistia-transformed"
AWS_REGION="us-east-1"

# Create buckets
aws s3api create-bucket \
    --bucket $RAW_BUCKET \
    --region $AWS_REGION

aws s3api create-bucket \
    --bucket $TRANSFORMED_BUCKET \
    --region $AWS_REGION

# Enable versioning
aws s3api put-bucket-versioning \
    --bucket $RAW_BUCKET \
    --versioning-configuration Status=Enabled

aws s3api put-bucket-versioning \
    --bucket $TRANSFORMED_BUCKET \
    --versioning-configuration Status=Enabled

# Enable encryption
aws s3api put-bucket-encryption \
    --bucket $RAW_BUCKET \
    --server-side-encryption-configuration '{
        "Rules": [{
            "ApplyServerSideEncryptionByDefault": {
                "SSEAlgorithm": "AES256"
            },
            "BucketKeyEnabled": true
        }]
    }'

aws s3api put-bucket-encryption \
    --bucket $TRANSFORMED_BUCKET \
    --server-side-encryption-configuration '{
        "Rules": [{
            "ApplyServerSideEncryptionByDefault": {
                "SSEAlgorithm": "AES256"
            },
            "BucketKeyEnabled": true
        }]
    }'

# Block public access (security)
for BUCKET in $RAW_BUCKET $TRANSFORMED_BUCKET; do
    aws s3api put-public-access-block \
        --bucket $BUCKET \
        --public-access-block-configuration \
        "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
done

echo "✅ S3 buckets created successfully"
```

---

## Step 2: Create IAM Role for Lambda

### Create Trust Policy

```bash
cat > lambda-trust-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "lambda.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
```

### Create IAM Role

```bash
aws iam create-role \
    --role-name wistia-lambda-transformation-role \
    --assume-role-policy-document file://lambda-trust-policy.json

echo "✅ IAM role created"
```

### Create IAM Policy for S3 Access

```bash
cat > lambda-s3-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::wistia-raw",
        "arn:aws:s3:::wistia-raw/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:DeleteObject"
      ],
      "Resource": [
        "arn:aws:s3:::wistia-transformed/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:*:*:*"
    }
  ]
}
EOF

# Create policy
aws iam create-policy \
    --policy-name wistia-lambda-s3-access \
    --policy-document file://lambda-s3-policy.json

# Get your AWS account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# Attach policy to role
aws iam attach-role-policy \
    --role-name wistia-lambda-transformation-role \
    --policy-arn arn:aws:iam::${ACCOUNT_ID}:policy/wistia-lambda-s3-access

# Attach AWS managed policies
aws iam attach-role-policy \
    --role-name wistia-lambda-transformation-role \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

echo "✅ IAM policies attached"
```

---

## Step 3: Build Lambda Layer (PySpark + Dependencies)

Lambda layers allow you to package large dependencies separately from your code.

### Option A: Build Locally with Docker (Recommended)

```bash
# Create layer builder script
cat > build-lambda-layer.sh << 'EOF'
#!/bin/bash
set -e

echo "🏗️  Building Lambda layer for PySpark..."

# Create temp directory
mkdir -p lambda-layer/python

# Install dependencies using Docker (ensures Linux compatibility)
docker run --rm \
    -v $(pwd):/workspace \
    -w /workspace \
    public.ecr.aws/lambda/python:3.9 \
    pip install -r requirements-lambda.txt -t lambda-layer/python

# Package layer
cd lambda-layer
zip -r9 ../pyspark-layer.zip .
cd ..

echo "✅ Lambda layer built: pyspark-layer.zip ($(du -h pyspark-layer.zip | cut -f1))"
EOF

chmod +x build-lambda-layer.sh
./build-lambda-layer.sh
```

### Option B: Use Pre-built Layer (Faster, but may be outdated)

```bash
# AWS provides some pre-built layers
# Check: https://github.com/keithrozario/Klayers
# For us-east-1: arn:aws:lambda:us-east-1:770693421928:layer:Klayers-p39-pandas:1
```

### Upload Layer to Lambda

```bash
aws lambda publish-layer-version \
    --layer-name wistia-pyspark-layer \
    --description "PySpark 3.3.2 + dependencies for Wistia transformation" \
    --zip-file fileb://pyspark-layer.zip \
    --compatible-runtimes python3.9 \
    --region $AWS_REGION

# Get layer ARN (save this!)
LAYER_ARN=$(aws lambda list-layer-versions \
    --layer-name wistia-pyspark-layer \
    --region $AWS_REGION \
    --query 'LayerVersions[0].LayerVersionArn' \
    --output text)

echo "✅ Layer ARN: $LAYER_ARN"
```

---

## Step 4: Package and Deploy Lambda Function

### Package Lambda Code

```bash
# Create deployment package
mkdir -p lambda-package
cp lambda_transformation.py lambda-package/
cp -r src lambda-package/

# Create ZIP file
cd lambda-package
zip -r9 ../lambda-function.zip .
cd ..

echo "✅ Lambda function packaged: lambda-function.zip"
```

### Create Lambda Function

```bash
# Create function
aws lambda create-function \
    --function-name wistia-transformation \
    --runtime python3.9 \
    --role arn:aws:iam::${ACCOUNT_ID}:role/wistia-lambda-transformation-role \
    --handler lambda_transformation.lambda_handler \
    --zip-file fileb://lambda-function.zip \
    --timeout 900 \
    --memory-size 3008 \
    --environment Variables="{
        AWS_BUCKET_NAME_RAW=wistia-raw,
        AWS_BUCKET_NAME_TRANSFORMED=wistia-transformed,
        AWS_REGION=us-east-1
    }" \
    --layers $LAYER_ARN \
    --region $AWS_REGION

echo "✅ Lambda function created"
```

### Update Lambda Function (for future updates)

```bash
# Update code
aws lambda update-function-code \
    --function-name wistia-transformation \
    --zip-file fileb://lambda-function.zip \
    --region $AWS_REGION

# Update configuration
aws lambda update-function-configuration \
    --function-name wistia-transformation \
    --timeout 900 \
    --memory-size 3008 \
    --environment Variables="{
        AWS_BUCKET_NAME_RAW=wistia-raw,
        AWS_BUCKET_NAME_TRANSFORMED=wistia-transformed,
        AWS_REGION=us-east-1
    }" \
    --region $AWS_REGION

echo "✅ Lambda function updated"
```

---

## Step 5: Create EventBridge Schedule

### Create EventBridge Rule (Weekly Trigger)

```bash
# Create rule for weekly execution (Monday 6 AM UTC)
aws events put-rule \
    --name wistia-weekly-transform \
    --description "Trigger Wistia transformation every Monday at 6 AM UTC" \
    --schedule-expression "cron(0 6 ? * MON *)" \
    --region $AWS_REGION

# Add Lambda permission to be invoked by EventBridge
aws lambda add-permission \
    --function-name wistia-transformation \
    --statement-id wistia-weekly-transform \
    --action 'lambda:InvokeFunction' \
    --principal events.amazonaws.com \
    --source-arn arn:aws:events:${AWS_REGION}:${ACCOUNT_ID}:rule/wistia-weekly-transform \
    --region $AWS_REGION

# Create target (link rule to Lambda)
aws events put-targets \
    --rule wistia-weekly-transform \
    --targets "Id"="1","Arn"="arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:wistia-transformation" \
    --region $AWS_REGION

echo "✅ EventBridge schedule created (Weekly: Monday 6 AM UTC)"
```

### Alternative: Daily Trigger

```bash
# For daily execution at 2 AM UTC
aws events put-rule \
    --name wistia-daily-transform \
    --schedule-expression "cron(0 2 * * ? *)" \
    --region $AWS_REGION
```

---

## Step 6: Test Lambda Function

### Manual Invocation

```bash
# Test Lambda function manually
aws lambda invoke \
    --function-name wistia-transformation \
    --payload '{}' \
    --region $AWS_REGION \
    response.json

# Check response
cat response.json | jq '.'

echo "✅ Lambda function invoked. Check CloudWatch logs for details."
```

### View Logs

```bash
# Get log streams
aws logs describe-log-streams \
    --log-group-name /aws/lambda/wistia-transformation \
    --order-by LastEventTime \
    --descending \
    --max-items 1 \
    --region $AWS_REGION

# Get latest log stream name
LOG_STREAM=$(aws logs describe-log-streams \
    --log-group-name /aws/lambda/wistia-transformation \
    --order-by LastEventTime \
    --descending \
    --max-items 1 \
    --region $AWS_REGION \
    --query 'logStreams[0].logStreamName' \
    --output text)

# View logs
aws logs get-log-events \
    --log-group-name /aws/lambda/wistia-transformation \
    --log-stream-name "$LOG_STREAM" \
    --region $AWS_REGION \
    --output text
```

---

## Step 7: Monitoring and Alerts

### CloudWatch Metrics

```bash
# View Lambda metrics
aws cloudwatch get-metric-statistics \
    --namespace AWS/Lambda \
    --metric-name Duration \
    --dimensions Name=FunctionName,Value=wistia-transformation \
    --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
    --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
    --period 3600 \
    --statistics Average,Maximum \
    --region $AWS_REGION
```

### Create CloudWatch Alarm for Failures

```bash
aws cloudwatch put-metric-alarm \
    --alarm-name wistia-transformation-errors \
    --alarm-description "Alert when Lambda transformation fails" \
    --metric-name Errors \
    --namespace AWS/Lambda \
    --statistic Sum \
    --period 300 \
    --evaluation-periods 1 \
    --threshold 1 \
    --comparison-operator GreaterThanOrEqualToThreshold \
    --dimensions Name=FunctionName,Value=wistia-transformation \
    --region $AWS_REGION

echo "✅ CloudWatch alarm created"
```

---

## Step 8: Verify End-to-End

### Upload Test Data to S3

```bash
# Upload test files to S3 raw bucket
aws s3 cp tests/fixtures/sample_media_data.json \
    s3://wistia-raw/raw/media/year=2024/month=01/day=15/

aws s3 cp tests/fixtures/sample_visitor_data.json \
    s3://wistia-raw/raw/visitor/year=2024/month=01/day=15/

echo "✅ Test data uploaded"
```

### Trigger Lambda Manually

```bash
aws lambda invoke \
    --function-name wistia-transformation \
    --payload '{}' \
    response.json

# Check if transformation succeeded
cat response.json
```

### Verify Output in S3

```bash
# List transformed files
aws s3 ls s3://wistia-transformed/transformed/ --recursive

# Expected output:
# transformed/dim_media/
# transformed/dim_visitor/
# transformed/fact_media_engagement/

echo "✅ Transformation verified"
```

---

## Troubleshooting

### Issue: Lambda Timeout

**Problem**: Function times out after 900 seconds

**Solutions**:
1. Reduce data volume (process incrementally)
2. Increase memory (more memory = more CPU)
3. Optimize PySpark transformations
4. Use EMR for very large datasets

### Issue: Out of Memory

**Problem**: Lambda runs out of memory

**Solutions**:
```bash
# Increase memory to max (10GB)
aws lambda update-function-configuration \
    --function-name wistia-transformation \
    --memory-size 10240
```

### Issue: S3 Access Denied

**Problem**: Lambda can't read/write S3

**Solutions**:
1. Check IAM role permissions
2. Verify bucket names in environment variables
3. Check S3 bucket policies

```bash
# Verify Lambda execution role
aws lambda get-function-configuration \
    --function-name wistia-transformation \
    --query 'Role'
```

### Issue: PySpark Not Found

**Problem**: ImportError: No module named 'pyspark'

**Solutions**:
1. Rebuild Lambda layer
2. Verify layer is attached to function
3. Check layer compatibility (Python 3.9)

```bash
# List attached layers
aws lambda get-function-configuration \
    --function-name wistia-transformation \
    --query 'Layers'
```

### View Detailed Logs

```bash
# Enable debug logging
aws lambda update-function-configuration \
    --function-name wistia-transformation \
    --environment Variables="{
        AWS_BUCKET_NAME_RAW=wistia-raw,
        AWS_BUCKET_NAME_TRANSFORMED=wistia-transformed,
        AWS_REGION=us-east-1,
        LOG_LEVEL=DEBUG
    }"
```

---

## Cost Optimization

### Lambda Pricing

- **Compute**: $0.0000166667 per GB-second
- **Requests**: $0.20 per 1M requests
- **Data Transfer**: Free within region

### Weekly Cost Estimate

```
Weekly execution: 1 time
Duration: 5 minutes (300 seconds)
Memory: 3 GB

Cost per execution = 3 GB × 300 sec × $0.0000166667 = $0.015
Monthly cost = $0.015 × 4 = $0.06

✅ Very cheap for weekly transformations!
```

### Tips:
1. Use incremental processing
2. Only transform new data
3. Compress S3 files (gzip)
4. Delete old raw files after 90 days

---

## Production Checklist

- [ ] S3 buckets created with encryption
- [ ] IAM role with least privilege
- [ ] Lambda function deployed
- [ ] EventBridge schedule configured
- [ ] CloudWatch alarms set up
- [ ] Test data uploaded and verified
- [ ] Manual invocation successful
- [ ] Logs reviewed in CloudWatch
- [ ] Cost monitoring enabled
- [ ] Documentation updated

---

## Quick Commands Reference

```bash
# Deploy/Update
./build-lambda-layer.sh
./deploy-lambda.sh

# Test
aws lambda invoke --function-name wistia-transformation response.json

# Logs
aws logs tail /aws/lambda/wistia-transformation --follow

# Metrics
aws cloudwatch get-metric-statistics ...

# Update Schedule
aws events put-rule --name wistia-weekly-transform --schedule-expression "cron(0 6 ? * MON *)"
```

---

**Next Steps**: See [DEPLOY_LAMBDA.md](DEPLOY_LAMBDA.md) for automated deployment scripts.
