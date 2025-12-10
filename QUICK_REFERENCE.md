# ⚡ Quick Reference - Wistia Analytics Pipeline

**One-page cheat sheet for common commands and workflows.**

---

## 🎯 What to Run First (New Setup)

```bash
# 1. Setup environment (ONE TIME)
cd /Users/salmaahmed/Desktop/DEA/EndToEnd/Wistia
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp config/config_secrets_template.env .env
# Edit .env with your credentials

# 2. Create AWS resources (ONE TIME)
aws s3 mb s3://wistia-raw
aws s3 mb s3://wistia-transformed
psql -h your-cluster -U admin -d wistia_dw -f sql/ddl_schema.sql

# 3. Run the pipeline (EVERY TIME)
python -m src.ingestion.ingest_media_stats        # Fetch from Wistia API
python -m src.transformation.spark_jobs           # Transform with PySpark
cd streamlit_dashboard && streamlit run streamlit_app.py  # View dashboard
```

---

## 📁 Requirements Files (What to Use When)

| File | Purpose | When to Use |
|------|---------|-------------|
| **`requirements.txt`** (root) | Main pipeline + dev tools | Local development, testing, API ingestion, PySpark transformation |
| **`streamlit_dashboard/requirements.txt`** | Dashboard only | Running Streamlit locally or in Docker |
| **`lambda/requirements-lambda.txt`** | Lambda layer only | Building Lambda deployment package |

**Installation:**
```bash
# For pipeline development
pip install -r requirements.txt

# For dashboard only
pip install -r streamlit_dashboard/requirements.txt

# For Lambda (use build script)
./scripts/build-lambda-layer.sh
```

---

## 🔄 Common Workflows

### Workflow 1: Daily Data Update

```bash
# Activate environment
source venv/bin/activate

# Ingest new data
python -m src.ingestion.ingest_media_stats

# Transform and load to Redshift
python -m src.transformation.spark_jobs

# Verify data
psql -h your-cluster -U admin -d wistia_dw \
     -c "SELECT MAX(engagement_date) FROM fact_media_engagement;"
```

### Workflow 2: Dashboard Development

```bash
# Activate environment
source venv/bin/activate

# Install dashboard dependencies
cd streamlit_dashboard
pip install -r requirements.txt

# Configure secrets
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
nano .streamlit/secrets.toml  # Add Redshift credentials

# Run dashboard
streamlit run streamlit_app.py
# Access: http://localhost:8501
```

### Workflow 3: Docker Dashboard Deployment

```bash
cd streamlit_dashboard

# Local testing with self-signed SSL
mkdir -p ssl/self-signed
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout ssl/self-signed/key.pem \
    -out ssl/self-signed/cert.pem \
    -subj "/CN=localhost"

# Start services
docker-compose up -d

# Check status
docker-compose ps
docker-compose logs -f

# Stop services
docker-compose down
```

### Workflow 4: Production EC2 Deployment

```bash
# SSH to EC2
ssh -i your-key.pem ubuntu@your-ec2-ip

# Setup SSL
cd streamlit_dashboard
SSL_DOMAIN=analytics.your-domain.com \
SSL_EMAIL=admin@your-domain.com \
./setup_ssl.sh

# Configure and deploy
cp .env.example .env
nano .env  # Add production credentials
docker-compose up -d
```

### Workflow 5: Lambda Deployment

```bash
# Build layer
./scripts/build-lambda-layer.sh

# Deploy function
./scripts/deploy-lambda.sh create

# Test
aws lambda invoke \
    --function-name wistia-transformation \
    --payload '{}' \
    response.json

cat response.json
```

---

## 🐳 Docker Commands

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f                  # All services
docker-compose logs -f streamlit        # Streamlit only
docker-compose logs -f nginx            # Nginx only

# Check status
docker-compose ps

# Restart service
docker-compose restart streamlit

# Rebuild and restart
docker-compose up -d --build --force-recreate

# Clean up
docker-compose down -v                  # Remove volumes
docker image prune -a                   # Remove old images
docker system prune -a                  # Clean everything
```

---

## 🔐 Authentication Setup

```bash
# Generate password hash
python3 << EOF
import streamlit_authenticator as stauth
passwords = ['your_secure_password']
hashed = stauth.Hasher(passwords).generate()
print(hashed[0])
EOF

# Copy output and update credentials.yaml
nano .streamlit/credentials.yaml

# Generate secure cookie key (32+ chars)
openssl rand -base64 32

# Add to credentials.yaml under cookie.key
```

---

## 🔒 SSL Certificate Commands

```bash
# Automated setup (recommended)
chmod +x setup_ssl.sh
SSL_DOMAIN=your-domain.com SSL_EMAIL=admin@example.com ./setup_ssl.sh

# Manual Let's Encrypt
docker run --rm -p 80:80 \
    -v "${PWD}/ssl/certbot/conf:/etc/letsencrypt" \
    -v "${PWD}/ssl/certbot/www:/var/www/certbot" \
    certbot/certbot certonly --standalone \
    --email admin@example.com --agree-tos \
    -d analytics.your-domain.com

# Renew certificates
docker-compose run --rm certbot renew
docker-compose exec nginx nginx -s reload

# Check certificate expiry
openssl x509 -in ssl/certbot/conf/live/wistia-analytics/fullchain.pem -noout -dates
```

---

## 🧪 Testing Commands

```bash
# All tests
./scripts/run_tests.sh

# Unit tests only
pytest tests/unit/ -v

# Integration tests only
pytest tests/integration/ -v

# Specific test file
pytest tests/unit/test_wistia_api.py -v

# With coverage
pytest tests/ --cov=src --cov-report=html
open htmlcov/index.html

# Fast tests (skip slow)
pytest tests/ -m "not slow"
```

---

## 📊 Database Commands

```bash
# Connect to Redshift
psql -h your-cluster.us-east-1.redshift.amazonaws.com \
     -U admin \
     -d wistia_dw \
     -p 5439

# Quick data checks
psql -h your-cluster -U admin -d wistia_dw \
     -c "SELECT COUNT(*) FROM dim_media;"

psql -h your-cluster -U admin -d wistia_dw \
     -c "SELECT COUNT(*) FROM fact_media_engagement;"

# Run SQL file
psql -h your-cluster -U admin -d wistia_dw \
     -f sql/queries_reporting.sql

# Export query results to CSV
psql -h your-cluster -U admin -d wistia_dw \
     -c "SELECT * FROM dim_media;" \
     --csv > media_export.csv
```

---

## 🌐 AWS Commands

```bash
# List S3 buckets
aws s3 ls

# Check bucket contents
aws s3 ls s3://wistia-raw/raw/media/
aws s3 ls s3://wistia-transformed/transformed/

# Copy data from S3
aws s3 cp s3://wistia-raw/raw/media/year=2024/month=12/day=01/ . --recursive

# Lambda functions
aws lambda list-functions
aws lambda get-function --function-name wistia-transformation
aws lambda invoke --function-name wistia-transformation --payload '{}' response.json

# EC2 instances
aws ec2 describe-instances --filters "Name=tag:Name,Values=Wistia*"
```

---

## 🔍 Troubleshooting Commands

```bash
# Check Python environment
which python
python --version
pip list

# Test AWS credentials
aws s3 ls
aws sts get-caller-identity

# Test Redshift connection
python3 << EOF
import psycopg2, os
from dotenv import load_dotenv
load_dotenv()
conn = psycopg2.connect(
    host=os.getenv('REDSHIFT_HOST'),
    port=5439,
    database=os.getenv('REDSHIFT_DATABASE'),
    user=os.getenv('REDSHIFT_USER'),
    password=os.getenv('REDSHIFT_PASSWORD')
)
print("✅ Connected!")
conn.close()
EOF

# Check Docker
docker --version
docker-compose --version
docker ps
docker stats

# View application logs
tail -f logs/streamlit.log
docker-compose logs --tail=100 streamlit
```

---

## 📝 Environment Variables Quick Reference

```bash
# Required in .env
WISTIA_API_TOKEN=your_token
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_BUCKET_NAME_RAW=wistia-raw
AWS_BUCKET_NAME_TRANSFORMED=wistia-transformed
REDSHIFT_HOST=your-cluster.us-east-1.redshift.amazonaws.com
REDSHIFT_DATABASE=wistia_dw
REDSHIFT_USER=admin
REDSHIFT_PASSWORD=your_password

# Optional for dashboard
SSL_DOMAIN=analytics.your-domain.com
SSL_EMAIL=admin@example.com
ENABLE_AUTHENTICATION=true
```

---

## 🚀 Deployment Checklist

### Local Development
- [ ] Virtual environment created
- [ ] Dependencies installed
- [ ] `.env` configured
- [ ] AWS credentials valid
- [ ] Redshift accessible
- [ ] Data ingestion tested
- [ ] Transformation tested
- [ ] Dashboard running

### Production Dashboard
- [ ] Domain DNS configured
- [ ] EC2 instance launched
- [ ] Docker installed
- [ ] SSL certificates generated
- [ ] Authentication configured
- [ ] Environment variables set
- [ ] Health checks passing
- [ ] Firewall rules configured

### Lambda Deployment
- [ ] Lambda layer built
- [ ] Function deployed
- [ ] IAM role configured
- [ ] S3 permissions granted
- [ ] EventBridge trigger set
- [ ] CloudWatch logs enabled
- [ ] Test invocation successful

---

## 📞 Quick Links

- **Main Guide**: [GETTING_STARTED.md](GETTING_STARTED.md)
- **Docker Guide**: [streamlit_dashboard/README_DOCKER.md](streamlit_dashboard/README_DOCKER.md)
- **Project Structure**: [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
- **SQL Queries**: [sql/queries_reporting.sql](sql/queries_reporting.sql)

---

**Print this page for quick reference! 📄**
