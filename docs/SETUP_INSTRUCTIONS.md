# Wistia Analytics Pipeline - Setup Instructions

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Local Development Setup](#local-development-setup)
3. [Environment Configuration](#environment-configuration)
4. [Database Setup](#database-setup)
5. [AWS Configuration](#aws-configuration)
6. [GitHub Configuration](#github-configuration)
7. [Running the Pipeline](#running-the-pipeline)
8. [Deployment](#deployment)
9. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements
- Python 3.9+
- Docker & Docker Compose (for local database)
- Git
- 4GB RAM minimum, 8GB recommended
- 10GB disk space for data staging

### Required Accounts
- AWS Account with S3 access
- Wistia Account with API token
- GitHub Account with repository access
- PostgreSQL or Redshift database

### Software Installation

#### macOS
```bash
# Install Python 3.9+
brew install python@3.9

# Install Docker
brew install docker

# Install Git
brew install git
```

#### Ubuntu/Debian
```bash
# Update package manager
sudo apt-get update

# Install Python 3.9+
sudo apt-get install python3.9 python3.9-venv python3.9-dev

# Install Docker
sudo apt-get install docker.io docker-compose

# Install Git
sudo apt-get install git
```

#### Windows
1. Install Python 3.9+ from [python.org](https://www.python.org/downloads/)
2. Install Docker Desktop from [docker.com](https://www.docker.com/products/docker-desktop)
3. Install Git from [git-scm.com](https://git-scm.com/download/win)

---

## Local Development Setup

### 1. Clone Repository
```bash
git clone https://github.com/your-org/wistia-analytics-pipeline.git
cd wistia-analytics-pipeline
```

### 2. Create Virtual Environment
```bash
# Create venv
python3.9 -m venv venv

# Activate venv
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Verify Installation
```bash
# Check Python version
python --version

# Check pip packages
pip list | grep -E "requests|pandas|pyspark"
```

---

## Environment Configuration

### 1. Create Environment File
```bash
# Copy template
cp config/secrets_template.env .env

# Edit with your credentials
nano .env  # or use your preferred editor
```

### 2. Configure Credentials

Edit `.env` with the following variables:

```env
# ============================================================
# WISTIA API CONFIGURATION
# ============================================================
WISTIA_API_TOKEN=0323ade64e13f79821bdc0f2a9410d9ec3873aa9df01f8a4a54d4e0f3dd2e6b4
WISTIA_MEDIA_IDS=v08dlrgr7v,gskhw4w4lm

# ============================================================
# AWS CONFIGURATION
# ============================================================
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
AWS_BUCKET_NAME=wistia-analytics-dev

# ============================================================
# DATABASE CONFIGURATION
# ============================================================
# For PostgreSQL (local development)
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/wistia_analytics

# For Redshift (production)
# REDSHIFT_HOST=your-cluster.region.redshift.amazonaws.com
# REDSHIFT_PORT=5439
# REDSHIFT_USER=admin
# REDSHIFT_PASSWORD=YourSecurePassword123!
# REDSHIFT_DATABASE=wistia_dw

# ============================================================
# LOGGING CONFIGURATION
# ============================================================
LOG_LEVEL=INFO
LOG_OUTPUT_PATH=./logs

# ============================================================
# PIPELINE CONFIGURATION
# ============================================================
INCREMENTAL_INGEST=true
BATCH_SIZE=100
MAX_RETRIES=3
REQUEST_TIMEOUT=30

# ============================================================
# SLACK NOTIFICATIONS (Optional)
# ============================================================
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
SLACK_NOTIFY_ON_FAILURE=true
```

### 3. Security Best Practices

⚠️ **IMPORTANT**: Never commit `.env` to version control!

```bash
# Verify .env is in .gitignore
cat .gitignore | grep ".env"

# This should output: .env
```

---

## Database Setup

### Option 1: Local PostgreSQL with Docker (Recommended for Development)

```bash
# Start PostgreSQL container
docker-compose up -d postgres

# Wait for database to be ready
sleep 10

# Initialize schema
psql postgresql://postgres:postgres@localhost:5432/wistia_analytics < sql/ddl/schema.sql

# Verify connection
psql postgresql://postgres:postgres@localhost:5432/wistia_analytics \
    -c "SELECT count(*) as tables FROM information_schema.tables;"
```

### Option 2: AWS Redshift (Production)

```bash
# 1. Create Redshift cluster via AWS Console
# 2. Get connection details
# 3. Update DATABASE_URL in .env
# 4. Create schema
psql -h your-cluster.region.redshift.amazonaws.com \
     -U admin \
     -d wistia_dw \
     -f sql/ddl/schema.sql

# 5. Test connection
python -m src.storage.database_client --test-connection
```

### Option 3: Azure SQL Database (Alternative)

```bash
# Update connection string in .env
DATABASE_URL=mssql+pyodbc://user:password@server.database.windows.net:1433/wistia_dw?driver=ODBC+Driver+17+for+SQL+Server

# Initialize schema (adjust SQL syntax for Azure)
# Use SQL Server Management Studio or Azure Portal
```

---

## AWS Configuration

### 1. Create S3 Bucket
```bash
# Set your bucket name
BUCKET_NAME="wistia-analytics-prod-$(date +%s)"

# Create bucket
aws s3api create-bucket \
    --bucket $BUCKET_NAME \
    --region us-east-1

# Enable versioning
aws s3api put-bucket-versioning \
    --bucket $BUCKET_NAME \
    --versioning-configuration Status=Enabled

# Enable encryption
aws s3api put-bucket-encryption \
    --bucket $BUCKET_NAME \
    --server-side-encryption-configuration '{
        "Rules": [{
            "ApplyServerSideEncryptionByDefault": {
                "SSEAlgorithm": "AES256"
            }
        }]
    }'

# Block public access
aws s3api put-public-access-block \
    --bucket $BUCKET_NAME \
    --public-access-block-configuration \
    "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"

# Update .env with bucket name
sed -i "s/AWS_BUCKET_NAME=.*/AWS_BUCKET_NAME=$BUCKET_NAME/" .env
```

### 2. Create IAM Role for GitHub Actions
```bash
# Create trust policy file
cat > trust-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::YOUR_ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:YOUR_ORG/wistia-analytics-pipeline:*"
        }
      }
    }
  ]
}
EOF

# Create role
aws iam create-role \
    --role-name wistia-analytics-github \
    --assume-role-policy-document file://trust-policy.json

# Attach policy for S3 and Redshift access
aws iam put-role-policy \
    --role-name wistia-analytics-github \
    --policy-name wistia-analytics-access \
    --policy-document file://policy.json
```

---

## GitHub Configuration

### 1. Store Secrets in GitHub
```bash
# Navigate to repository
# Settings > Secrets and variables > Actions

# Add these secrets:
WISTIA_API_TOKEN=<your_token>
AWS_ACCESS_KEY_ID=<your_key>
AWS_SECRET_ACCESS_KEY=<your_secret>
AWS_ROLE_ARN=arn:aws:iam::ACCOUNT_ID:role/wistia-analytics-github
AWS_BUCKET_NAME=wistia-analytics-prod
DATABASE_URL=postgresql://user:pass@host:5432/wistia_dw
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

### 2. Create GitHub Workflows
```bash
# Copy workflow files to .github/workflows
mkdir -p .github/workflows
cp github_workflows_daily_ingest.yml .github/workflows/daily-ingest.yml
cp github_workflows_weekly_transform.yml .github/workflows/weekly-transform.yml

# Commit and push
git add .github/workflows/
git commit -m "feat: Add GitHub Actions CI/CD workflows"
git push
```

### 3. Enable Actions
- Go to GitHub repository
- Navigate to "Actions" tab
- Enable GitHub Actions for this repository

---

## Running the Pipeline

### 1. Test API Connection
```bash
python -m src.ingestion.wistia_api --test-connection
```

Expected output:
```
✅ Wistia API connection successful
```

### 2. Run Media Stats Ingestion (Single Run)
```bash
python -m src.ingestion.ingest_media_stats \
    --media-ids "v08dlrgr7v,gskhw4w4lm" \
    --incremental \
    --log-level INFO
```

### 3. Run Visitor Stats Ingestion
```bash
python -m src.ingestion.ingest_visitor_stats \
    --media-ids "v08dlrgr7v,gskhw4w4lm" \
    --incremental \
    --log-level INFO
```

### 4. Run Transformation (Requires PySpark)
```bash
python -m src.transformation.spark_jobs \
    --input-path /tmp/wistia/raw \
    --output-path /tmp/wistia/transformed \
    --mode local
```

### 5. Load Data to DWH
```bash
python -m src.storage.database_client \
    --load-table dim_media \
    --data-path /tmp/wistia/transformed/dim_media \
    --mode upsert
```

---

## Deployment

### 1. Automated Deployment via GitHub Actions

Once workflows are enabled, they'll run automatically on schedule:
- **Daily Ingestion**: 2 AM UTC daily
- **Weekly Transformation**: 6 AM UTC every Monday

### 2. Manual Deployment

```bash
# Trigger daily ingestion manually
gh workflow run daily-ingest.yml

# Trigger weekly transformation manually
gh workflow run weekly-transform.yml

# Check workflow status
gh run list --workflow=daily-ingest.yml
```

### 3. Production Checklist

- [ ] Secrets configured in GitHub
- [ ] Database schema initialized
- [ ] S3 bucket created and encrypted
- [ ] Workflows enabled and tested
- [ ] Slack notifications configured
- [ ] Monitoring/alerting set up
- [ ] Backup strategy implemented
- [ ] Documentation updated

---

## Troubleshooting

### API Connection Issues

**Problem**: `401 Unauthorized`
```bash
# Check API token
echo $WISTIA_API_TOKEN

# Verify token in Wistia admin console
# Settings > API Tokens
```

**Problem**: `429 Too Many Requests`
```
# The pipeline has automatic retry with exponential backoff
# Check logs for rate limit details
grep "429" logs/*.log
```

### Database Connection Issues

**Problem**: `psycopg2.OperationalError: could not connect to server`
```bash
# Check database is running
docker ps | grep postgres

# Check connection string
cat .env | grep DATABASE_URL

# Test connection manually
psql $DATABASE_URL -c "SELECT 1"
```

### S3 Upload Issues

**Problem**: `NoCredentialsError`
```bash
# Check AWS credentials
aws sts get-caller-identity

# Verify bucket exists
aws s3 ls s3://$AWS_BUCKET_NAME
```

### PySpark Issues

**Problem**: `ModuleNotFoundError: No module named 'pyspark'`
```bash
# Install PySpark
pip install pyspark>=3.3.0

# Verify installation
python -c "import pyspark; print(pyspark.__version__)"
```

### Log Inspection

```bash
# View recent logs
tail -f logs/pipeline.log

# Search for errors
grep -i "error\|exception\|failed" logs/pipeline.log

# Filter by level
grep "ERROR" logs/pipeline.log
```

---

## Additional Resources

- [Wistia API Documentation](https://docs.wistia.com/reference/get_stats-medias-mediaid)
- [AWS S3 Documentation](https://docs.aws.amazon.com/s3/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [PySpark Documentation](https://spark.apache.org/docs/latest/api/python/)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)

---

## Support

For issues or questions:
1. Check the [Troubleshooting](#troubleshooting) section
2. Review logs in `logs/` directory
3. Check GitHub Actions workflow runs
4. Create an issue in the repository

---

**Last Updated**: December 2024
**Version**: 1.0
