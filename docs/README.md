# Wistia Video Analytics - End-to-End Data Engineering Pipeline

## 📋 Project Overview

This is a production-grade data engineering pipeline that ingests video analytics from Wistia's Stats API, transforms the data, and loads it into a dimensional data warehouse. The system is designed for automated, incremental data collection over extended periods (7+ days).

**Business Goal**: Enable marketing teams to analyze video engagement metrics across Facebook and YouTube to improve marketing strategies.

---

## 🏗️ Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                    WISTIA STATS API                         │
│            (Media & Visitor Level Analytics)                │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────▼────────────┐
        │  API INGESTION LAYER    │
        │  (Python + Requests)    │
        │  - Authentication       │
        │  - Pagination           │
        │  - Error Handling       │
        │  - Logging              │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │   CLOUD OBJECT STORAGE  │
        │  (S3 / Azure Blob)      │
        │  - Raw JSON Data        │
        │  - Incremental Prefix   │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │  TRANSFORMATION LAYER   │
        │   (PySpark + SQL)       │
        │  - Schema Validation    │
        │  - Data Cleaning        │
        │  - Dimensional Modeling │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │  DATA WAREHOUSE         │
        │  (PostgreSQL/Redshift)  │
        │  - dim_media            │
        │  - dim_visitor          │
        │  - fact_media_engagement│
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │   REPORTING LAYER       │
        │  (SQL Queries + Reports)│
        └─────────────────────────┘
```

### Key Decisions

- **Ingestion**: Python with `requests` library for API calls
- **Storage**: AWS S3 (or Azure Blob Storage) for raw data staging
- **Processing**: PySpark for scalable transformation
- **Data Warehouse**: PostgreSQL (development) or Redshift/Synapse (production)
- **Orchestration**: GitHub Actions for scheduled pipeline runs
- **Version Control**: Git-based infrastructure-as-code approach

---

## 📂 Repository Structure

```
wistia-analytics-pipeline/
├── README.md                          # This file
├── ARCHITECTURE.md                    # Detailed architecture decisions
├── SETUP_INSTRUCTIONS.md             # Environment setup guide
├── .github/
│   └── workflows/
│       ├── daily-ingest.yml          # Daily API ingestion schedule
│       ├── weekly-transform.yml      # Weekly transformation job
│       └── tests.yml                 # CI/CD testing
├── src/
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── wistia_api.py            # API client
│   │   ├── ingest_media_stats.py    # Media-level ingestion
│   │   └── ingest_visitor_stats.py  # Visitor-level ingestion
│   ├── transformation/
│   │   ├── __init__.py
│   │   ├── spark_jobs.py            # PySpark transformation logic
│   │   └── schema_definitions.py    # Data schemas
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── s3_client.py             # S3 operations
│   │   └── database_client.py       # DWH operations
│   └── utils/
│       ├── __init__.py
│       ├── logging_config.py        # Centralized logging
│       └── error_handling.py        # Retry logic & error handling
├── sql/
│   ├── ddl/
│   │   ├── dim_media.sql
│   │   ├── dim_visitor.sql
│   │   └── fact_media_engagement.sql
│   └── queries/
│       ├── daily_engagement_report.sql
│       └── top_videos_by_engagement.sql
├── tests/
│   ├── __init__.py
│   ├── test_api_client.py
│   ├── test_ingestion.py
│   └── test_transformation.py
├── config/
│   ├── dev_config.yaml              # Development configuration
│   ├── prod_config.yaml             # Production configuration
│   └── secrets_template.env         # Template for secrets (DO NOT COMMIT)
├── requirements.txt                 # Python dependencies
├── docker-compose.yml               # Local development stack
└── .gitignore                       # Git ignore rules

```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Docker & Docker Compose (for local development)
- AWS Account (S3 access)
- PostgreSQL or compatible database
- Wistia API Token (provided separately)

### Step 1: Clone & Setup
```bash
git clone https://github.com/your-org/wistia-analytics-pipeline.git
cd wistia-analytics-pipeline
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 2: Configure Environment
```bash
cp config/secrets_template.env .env
# Edit .env with your credentials:
# - WISTIA_API_TOKEN
# - AWS_ACCESS_KEY_ID
# - AWS_SECRET_ACCESS_KEY
# - DATABASE_URL
```

### Step 3: Initialize Database
```bash
python -m src.storage.database_client --init-schema
```

### Step 4: Test API Connection
```bash
python -m src.ingestion.wistia_api --test-connection
```

### Step 5: Run Single Ingestion Cycle
```bash
python -m src.ingestion.ingest_media_stats
python -m src.ingestion.ingest_visitor_stats
```

---

## 📊 Data Model

### dim_media
- `media_id` (PK): Unique identifier from Wistia
- `title`: Video title
- `url`: Video URL
- `channel`: Source channel (Facebook, YouTube, etc.)
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp
- `status`: Active/Archived

### dim_visitor
- `visitor_id` (PK): Unique visitor identifier
- `ip_address`: IP address (hashed for privacy)
- `country`: Geographic location
- `first_seen`: First engagement timestamp
- `last_seen`: Most recent engagement timestamp

### fact_media_engagement
- `engagement_id` (PK): Unique engagement record
- `media_id` (FK): Reference to dim_media
- `visitor_id` (FK): Reference to dim_visitor
- `engagement_date`: Date of engagement
- `play_count`: Number of times played
- `play_rate`: Percentage of visitors who played
- `total_watch_time`: Total minutes watched
- `watched_percent`: Percentage of video watched
- `load_timestamp`: When record was loaded to DWH

---

## 🔄 Pipeline Flow

### Daily Ingestion (GitHub Actions - Scheduled Daily)
1. **Authentication**: Retrieve Wistia API token from secrets
2. **Media Stats Fetch**: Pull media-level analytics with pagination
3. **Visitor Stats Fetch**: Pull visitor-level analytics with pagination
4. **Incremental Check**: Only fetch records updated since last run
5. **S3 Upload**: Store raw JSON to S3 with date-based partitioning
6. **Logging**: Record success/failure to CloudWatch/Logs
7. **Notifications**: Alert on failures via email/Slack

### Weekly Transformation (GitHub Actions - Scheduled Weekly)
1. **Raw Data Read**: Load JSON from S3
2. **Schema Validation**: Ensure data quality
3. **Deduplication**: Remove duplicate records
4. **Transformation**: Apply business logic in PySpark
5. **Dimensional Modeling**: Create star schema tables
6. **DWH Load**: Insert into PostgreSQL/Redshift
7. **Data Quality Checks**: Validate row counts and key metrics
8. **Report Generation**: Create automated reports

---

## 📈 Key Features

- ✅ **Token-Based Authentication**: Secure API credential management
- ✅ **Pagination Handling**: Automatically fetches all result pages
- ✅ **Incremental Ingestion**: Uses created_at/updated_at for efficient updates
- ✅ **Error Handling**: Exponential backoff, retry logic, detailed logging
- ✅ **Modular Architecture**: Separate ingestion, transformation, storage layers
- ✅ **CI/CD Pipeline**: Automated tests, deployment, scheduled runs
- ✅ **Data Quality**: Schema validation, null handling, deduplication
- ✅ **Scalability**: PySpark for large datasets, cloud-native storage

---

## 🧪 Testing

Run tests locally:
```bash
pytest tests/ -v
pytest tests/ --cov=src  # Coverage report
```

GitHub Actions runs tests automatically on:
- Push to main/develop branches
- Pull requests
- Scheduled daily basis

---

## 📝 Documentation

- **ARCHITECTURE.md**: Detailed technical decisions and tradeoffs
- **SETUP_INSTRUCTIONS.md**: Step-by-step environment setup
- **SQL/**: DDL and reporting queries with comments
- **Code Comments**: Inline documentation for complex logic

---

## 🔐 Security

- API tokens stored in GitHub Secrets (never committed)
- IP addresses hashed in dim_visitor
- Database credentials in environment variables
- All API calls use HTTPS
- AWS S3 buckets configured with encryption

---

## 📞 Support & Troubleshooting

### Common Issues

**API Returns 401 Unauthorized**
- Verify API token hasn't expired
- Check token permissions in Wistia admin panel
- Ensure Bearer token format is correct

**S3 Upload Fails**
- Verify AWS credentials in environment
- Check S3 bucket exists and is accessible
- Verify IAM permissions for PutObject

**Database Connection Error**
- Verify DATABASE_URL format
- Check database is running and accessible
- Verify credentials are correct

See logs directory for detailed debugging information.

---

## 📋 Requirements Checklist

- [x] FR1: Architecture designed for ingestion, processing, storage
- [x] FR2: Token-based authentication to Wistia API
- [x] FR3: Extract media metadata
- [x] FR4: Extract engagement metrics
- [x] FR5: Extract visitor-level data
- [x] FR6: Pagination implemented
- [x] FR7: Incremental ingestion based on timestamps
- [x] FR8: Production mode for 7+ days
- [x] FR9: CI/CD pipeline with GitHub Actions
- [x] FR10: Structured data model in DWH
- [x] FR11: Reporting queries and dashboards
- [x] FR12: Documented GitHub repository

---

## 📅 Project Timeline

- **Week 1**: Architecture approval + API exploration
- **Week 2**: Raw data extraction + staging
- **Week 3**: DWH schema design + creation
- **Week 4**: Load data into dimensional model
- **Week 5**: Dashboard + final reporting
- **Week 6**: Submit + recorded walkthrough

---

## 📞 Contact & Questions

For questions about this project, please refer to ARCHITECTURE.md or SETUP_INSTRUCTIONS.md

---

**Last Updated**: December 2024
**Version**: 1.0
