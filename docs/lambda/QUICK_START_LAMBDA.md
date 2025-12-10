# Quick Start: Lambda Transformation - 5 Minutes

## Prerequisites
- AWS CLI configured
- Docker installed
- AWS account with permissions

---

## 🚀 Deploy in 5 Steps

### Step 1: Build Layer (5-10 min)
```bash
./build-lambda-layer.sh
```
**Output:** `pyspark-layer.zip` (~150-200 MB)

### Step 2: Upload Layer to AWS
```bash
aws lambda publish-layer-version \
    --layer-name wistia-pyspark-layer \
    --zip-file fileb://pyspark-layer.zip \
    --compatible-runtimes python3.9 \
    --region us-east-1
```

### Step 3: Create S3 Buckets
```bash
aws s3 mb s3://wistia-raw
aws s3 mb s3://wistia-transformed
```

### Step 4: Create IAM Role
```bash
# Create trust policy
cat > trust-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "lambda.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
EOF

# Create role
aws iam create-role \
    --role-name wistia-lambda-transformation-role \
    --assume-role-policy-document file://trust-policy.json

# Attach managed policies
aws iam attach-role-policy \
    --role-name wistia-lambda-transformation-role \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

### Step 5: Deploy Function
```bash
./deploy-lambda.sh create
```

---

## 🧪 Test

```bash
# Upload test data
aws s3 cp tests/fixtures/sample_media_data.json \
    s3://wistia-raw/raw/media/year=2024/month=01/day=15/

# Invoke Lambda
aws lambda invoke \
    --function-name wistia-transformation \
    --payload '{}' \
    response.json

# Check response
cat response.json | jq '.'
```

---

## 📅 Schedule (Weekly Trigger)

```bash
# Create EventBridge rule (Monday 6 AM UTC)
aws events put-rule \
    --name wistia-weekly-transform \
    --schedule-expression "cron(0 6 ? * MON *)"

# Add permission
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

aws lambda add-permission \
    --function-name wistia-transformation \
    --statement-id wistia-weekly-transform \
    --action 'lambda:InvokeFunction' \
    --principal events.amazonaws.com \
    --source-arn arn:aws:events:us-east-1:${ACCOUNT_ID}:rule/wistia-weekly-transform

# Link rule to Lambda
aws events put-targets \
    --rule wistia-weekly-transform \
    --targets Id=1,Arn=arn:aws:lambda:us-east-1:${ACCOUNT_ID}:function:wistia-transformation
```

---

## 📊 Monitor

```bash
# View logs (live)
aws logs tail /aws/lambda/wistia-transformation --follow

# Check transformed files
aws s3 ls s3://wistia-transformed/transformed/ --recursive
```

---

## 🔧 Update Code

```bash
# After making changes to transformation code
./deploy-lambda.sh update
```

---

## 💰 Cost

**~$1/year** for weekly transformations

---

## 📚 Full Documentation

- **Setup Guide:** [AWS_LAMBDA_SETUP.md](AWS_LAMBDA_SETUP.md)
- **Summary:** [LAMBDA_REFACTOR_SUMMARY.md](LAMBDA_REFACTOR_SUMMARY.md)
- **Troubleshooting:** See AWS_LAMBDA_SETUP.md

---

## ✅ Checklist

- [ ] Layer built and uploaded
- [ ] S3 buckets created
- [ ] IAM role created with S3 permissions
- [ ] Lambda function deployed
- [ ] Test data uploaded
- [ ] Manual test successful
- [ ] EventBridge schedule configured
- [ ] Monitoring set up

---

**That's it! Your serverless transformation is live! 🎉**
