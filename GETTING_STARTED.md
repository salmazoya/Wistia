# 🚀 Wistia Analytics Pipeline - Getting Started Guide

**Complete step-by-step instructions to set up and run the entire project.**

---

## 📋 Table of Contents

1. [Project Overview](#project-overview)
2. [Prerequisites](#prerequisites)
3. [Setup Instructions](#setup-instructions)
4. [What to Run First](#what-to-run-first)
5. [Deployment Options](#deployment-options)
6. [Troubleshooting](#troubleshooting)

---

## 🎯 Project Overview

This project has **3 main components**:

1. **Data Ingestion** - Fetch data from Wistia API → S3
2. **Data Transformation** - Transform raw JSON → Dimensional tables (PySpark)
3. **Streamlit Dashboard** - Visualize analytics data from Redshift

**Data Flow:**
```
Wistia API → [Ingestion] → S3 (raw JSON)
    ↓
S3 → [Lambda/PySpark Transform] → S3 (Parquet) → Redshift
    ↓
Redshift → [Streamlit Dashboard] → Web Browser
```

---

## ✅ Prerequisites

### Required Software

- **Python 3.9+** - [Download](https://www.python.org/downloads/)
- **Docker Desktop** - [Download](https://www.docker.com/products/docker-desktop/)
- **Git** - [Download](https://git-scm.com/downloads)

### Required AWS Services

- **S3 Buckets** (2):
  - `wistia-raw` - For raw JSON data
  - `wistia-transformed` - For processed Parquet files
- **Redshift Cluster** - Data warehouse
- **Lambda** (optional) - For serverless transformations
- **EC2** (optional) - For dashboard hosting

### Required Credentials

- Wistia API token
- AWS access keys (with S3, Redshift, Lambda permissions)
- Redshift database credentials

---

## 🛠️ Setup Instructions

### Step 1: Clone Repository

```bash
# Clone the repository
git clone https://github.com/your-username/wistia-analytics.git
cd wistia-analytics

# Or if already cloned, navigate to directory
cd /Users/salmaahmed/Desktop/DEA/EndToEnd/Wistia
```

### Step 2: Create Python Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
# venv\Scripts\activate

# Verify activation (should show venv path)
which python
```

### Step 3: Install Core Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install main project dependencies
pip install -r requirements.txt

# This installs:
# - Data ingestion libraries (requests, boto3)
# - PySpark for transformations
# - Database connectors (psycopg2, sqlalchemy)
# - Testing tools (pytest)
# - Code quality tools (black, flake8)
```

### Step 4: Configure Environment Variables

```bash
# Copy template
cp config/config_secrets_template.env .env

# Edit with your credentials
nano .env  # or use any text editor
```

**Update these values in `.env`:**

```bash
# Wistia API
WISTIA_API_TOKEN=your_wistia_api_token_here

# AWS Credentials
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_REGION=us-east-1

# S3 Buckets
AWS_BUCKET_NAME_RAW=wistia-raw
AWS_BUCKET_NAME_TRANSFORMED=wistia-transformed

# Redshift
REDSHIFT_HOST=your-cluster.us-east-1.redshift.amazonaws.com
REDSHIFT_PORT=5439
REDSHIFT_DATABASE=wistia_dw
REDSHIFT_USER=admin
REDSHIFT_PASSWORD=your_password
```

### Step 5: Create AWS Resources

#### Create S3 Buckets

```bash
# Create buckets
aws s3 mb s3://wistia-raw
aws s3 mb s3://wistia-transformed

# Verify
aws s3 ls
```

#### Create Redshift Database Schema

```bash
# Connect to Redshift
psql -h your-cluster.us-east-1.redshift.amazonaws.com \
     -U admin \
     -d wistia_dw \
     -p 5439

# Or run SQL file directly
psql -h your-cluster.us-east-1.redshift.amazonaws.com \
     -U admin \
     -d wistia_dw \
     -p 5439 \
     -f sql/ddl_schema.sql
```

The schema creates:
- `dim_media` - Video metadata
- `dim_visitor` - Visitor geography
- `fact_media_engagement` - Engagement metrics

### Step 6: Verify Setup

```bash
# Test AWS credentials
aws s3 ls

# Test Redshift connection
python3 << EOF
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(
    host=os.getenv('REDSHIFT_HOST'),
    port=os.getenv('REDSHIFT_PORT'),
    database=os.getenv('REDSHIFT_DATABASE'),
    user=os.getenv('REDSHIFT_USER'),
    password=os.getenv('REDSHIFT_PASSWORD')
)
print("✅ Redshift connection successful!")
conn.close()
EOF
```

---

## 🎬 What to Run First

### Option A: Quick Start (Local Development)

**Run components in this order:**

#### 1. Data Ingestion (Fetch from Wistia API)

```bash
# Activate virtual environment if not already active
source venv/bin/activate

# Run ingestion script
python -m src.ingestion.ingest_media_stats

# This will:
# - Fetch video data from Wistia API
# - Upload raw JSON to S3 (wistia-raw bucket)
# - Take 5-10 minutes depending on data volume
```

**Expected output:**
```
INFO - Starting Wistia media stats ingestion
INFO - Fetched 150 media items
INFO - Uploaded to s3://wistia-raw/raw/media/year=2024/month=12/...
INFO - Ingestion completed successfully
```

#### 2. Data Transformation (PySpark)

```bash
# Run local PySpark transformation
python -m src.transformation.spark_jobs

# This will:
# - Read raw JSON from S3
# - Transform into dimensional model
# - Write Parquet files to S3
# - Load data into Redshift
# - Take 10-20 minutes for initial run
```

**Expected output:**
```
INFO - Starting PySpark transformation
INFO - Reading from s3://wistia-raw/raw/media/
INFO - Creating dim_media (150 records)
INFO - Creating dim_visitor (1,234 records)
INFO - Creating fact_media_engagement (5,678 records)
INFO - Writing to s3://wistia-transformed/
INFO - Loading to Redshift
INFO - Transformation completed successfully
```

#### 3. Verify Data in Redshift

```bash
# Quick data check
psql -h your-cluster.us-east-1.redshift.amazonaws.com \
     -U admin \
     -d wistia_dw \
     -c "SELECT COUNT(*) FROM dim_media;"

psql -h your-cluster.us-east-1.redshift.amazonaws.com \
     -U admin \
     -d wistia_dw \
     -c "SELECT COUNT(*) FROM fact_media_engagement;"
```

#### 4. Run Streamlit Dashboard (Local)

```bash
# Navigate to dashboard directory
cd streamlit_dashboard

# Install dashboard-specific dependencies
pip install -r requirements.txt

# Configure dashboard secrets
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
nano .streamlit/secrets.toml

# Add Redshift credentials:
# [redshift]
# host = "your-cluster.us-east-1.redshift.amazonaws.com"
# port = 5439
# database = "wistia_dw"
# user = "admin"
# password = "your_password"

# Run dashboard
streamlit run streamlit_app.py
```

**Access**: http://localhost:8501

---

### Option B: Production Deployment

#### 1. Deploy Lambda Transformation (Serverless)

```bash
# Build Lambda layer
cd Wistia
chmod +x scripts/build-lambda-layer.sh
./scripts/build-lambda-layer.sh

# Deploy Lambda function
chmod +x scripts/deploy-lambda.sh
./scripts/deploy-lambda.sh create

# Test Lambda
aws lambda invoke \
    --function-name wistia-transformation \
    --payload '{}' \
    response.json

cat response.json
```

See: [docs/lambda/QUICK_START_LAMBDA.md](docs/lambda/QUICK_START_LAMBDA.md)

#### 2. Deploy Dashboard with Docker

```bash
cd streamlit_dashboard

# Configure environment
cp .env.example .env
nano .env

# Setup SSL (for production)
chmod +x setup_ssl.sh
SSL_DOMAIN=analytics.your-domain.com \
SSL_EMAIL=admin@your-domain.com \
./setup_ssl.sh

# Configure authentication
cp .streamlit/credentials.yaml.example .streamlit/credentials.yaml

# Generate password hash
python3 << EOF
import streamlit_authenticator as stauth
passwords = ['your_secure_password']
hashed = stauth.Hasher(passwords).generate()
print(hashed[0])
EOF

# Update credentials.yaml with hash

# Deploy with Docker
docker-compose up -d

# Check status
docker-compose ps
docker-compose logs -f
```

**Access**: https://analytics.your-domain.com

See: [streamlit_dashboard/README_DOCKER.md](streamlit_dashboard/README_DOCKER.md)

---

## 📊 Deployment Options Summary

| Component | Local Development | Production (AWS) |
|-----------|------------------|------------------|
| **Ingestion** | `python -m src.ingestion.ingest_media_stats` | GitHub Actions (daily) |
| **Transformation** | `python -m src.transformation.spark_jobs` | AWS Lambda (weekly) |
| **Dashboard** | `streamlit run streamlit_app.py` | Docker on EC2 |

---

## 🔄 Automated Workflows (GitHub Actions)

Once setup is complete, GitHub Actions will run automatically:

1. **Daily Ingestion** - Runs at 2 AM UTC
   - Workflow: `.github/workflows/daily_ingest.yml`
   - Fetches new data from Wistia API

2. **Weekly Transformation** - Runs Monday 6 AM UTC
   - Workflow: `.github/workflows/weekly_transform.yml`
   - Triggers Lambda to transform data

3. **Dashboard Deployment** - On code push
   - Workflow: `.github/workflows/docker-deploy.yml`
   - Deploys dashboard to EC2

**Configure GitHub Secrets:**
```
Settings → Secrets → Actions → New repository secret

Add:
- WISTIA_API_TOKEN
- AWS_ACCESS_KEY_ID
- AWS_SECRET_ACCESS_KEY
- REDSHIFT_PASSWORD
- EC2_SSH_KEY (for dashboard deployment)
- EC2_HOST
- DOCKER_USERNAME
- DOCKER_PASSWORD
```

---

## 🧪 Running Tests

```bash
# Activate virtual environment
source venv/bin/activate

# Run all tests
./scripts/run_tests.sh

# Or use pytest directly
pytest tests/ -v

# Run specific test suite
pytest tests/unit/test_wistia_api.py -v
pytest tests/integration/test_pipeline.py -v

# Check coverage
pytest tests/ --cov=src --cov-report=html
open htmlcov/index.html
```

---

## 🐛 Troubleshooting

### Issue: "ModuleNotFoundError"

**Solution:**
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: "AWS credentials not found"

**Solution:**
```bash
# Check .env file exists and has credentials
cat .env | grep AWS

# Or set environment variables directly
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret

# Test AWS CLI
aws s3 ls
```

### Issue: "Cannot connect to Redshift"

**Solutions:**

1. **Check security group allows your IP:**
```bash
# Get your IP
curl ifconfig.me

# Add to Redshift security group (AWS Console)
# Or via CLI:
aws redshift modify-cluster \
    --cluster-identifier your-cluster \
    --vpc-security-group-ids sg-xxxxxxxx
```

2. **Verify credentials:**
```bash
# Test connection
psql -h your-cluster.us-east-1.redshift.amazonaws.com \
     -U admin \
     -d wistia_dw \
     -p 5439

# If password fails, reset in AWS Console
```

3. **Check if cluster is publicly accessible:**
```bash
aws redshift describe-clusters \
    --cluster-identifier your-cluster \
    --query 'Clusters[0].PubliclyAccessible'
```

### Issue: "PySpark S3 access denied"

**Solution:**
```bash
# Verify AWS credentials have S3 access
aws s3 ls s3://wistia-raw/

# Check IAM policy includes:
# - s3:GetObject
# - s3:PutObject
# - s3:ListBucket
```

### Issue: "Lambda deployment fails"

**Solution:**
```bash
# Check layer size (must be < 250 MB)
ls -lh pyspark-layer.zip

# If too large, reduce dependencies in lambda/requirements-lambda.txt

# Verify Lambda execution role has permissions:
# - S3 read/write
# - CloudWatch Logs write
```

---

## 📚 Additional Documentation

- **Project Structure**: [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
- **Architecture Decisions**: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- **Lambda Setup**: [docs/lambda/QUICK_START_LAMBDA.md](docs/lambda/QUICK_START_LAMBDA.md)
- **Docker Deployment**: [streamlit_dashboard/DOCKER_DEPLOYMENT.md](streamlit_dashboard/DOCKER_DEPLOYMENT.md)
- **Testing Guide**: [docs/TESTING.md](docs/TESTING.md)
- **SQL Queries**: [sql/queries_reporting.sql](sql/queries_reporting.sql)

---

## 🎯 Quick Command Reference

| Task | Command |
|------|---------|
| **Setup** | `python -m venv venv && source venv/bin/activate && pip install -r requirements.txt` |
| **Ingest Data** | `python -m src.ingestion.ingest_media_stats` |
| **Transform Data** | `python -m src.transformation.spark_jobs` |
| **Run Dashboard** | `cd streamlit_dashboard && streamlit run streamlit_app.py` |
| **Run Tests** | `./scripts/run_tests.sh` |
| **Deploy Lambda** | `./scripts/deploy-lambda.sh create` |
| **Docker Dashboard** | `cd streamlit_dashboard && docker-compose up -d` |

---

## ✅ Success Checklist

- [ ] Virtual environment created and activated
- [ ] Dependencies installed (`requirements.txt`)
- [ ] `.env` file configured with credentials
- [ ] S3 buckets created (`wistia-raw`, `wistia-transformed`)
- [ ] Redshift cluster running and schema created
- [ ] Data ingestion completed successfully
- [ ] Data transformation completed successfully
- [ ] Data visible in Redshift tables
- [ ] Dashboard running and showing data
- [ ] Tests passing
- [ ] (Optional) Lambda deployed
- [ ] (Optional) Docker dashboard deployed

---

**Need Help?**
- Check [docs/](docs/) folder for detailed documentation
- Run `./scripts/run_tests.sh` to verify setup
- Review logs in GitHub Actions for automated workflows

---

**Last Updated**: December 2024
**Project Version**: 1.0.0
