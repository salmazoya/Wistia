# Wistia Analytics Pipeline - Complete Project Guide

## 📦 Project Deliverables

This comprehensive end-to-end data engineering project includes everything needed to build, test, deploy, and operate a production-grade data pipeline for Wistia video analytics.

---

## 📁 Project Structure & Files

### 📋 Documentation Files (START HERE!)

| File | Purpose | Priority |
|------|---------|----------|
| **README.md** | Project overview, architecture diagram, quick start | ⭐⭐⭐ START HERE |
| **SETUP_INSTRUCTIONS.md** | Step-by-step setup guide for local development and production | ⭐⭐⭐ |
| **ARCHITECTURE.md** | Detailed architecture decisions, design patterns, tradeoffs | ⭐⭐ |
| **.gitignore** | Git configuration - prevents committing secrets | ⭐⭐⭐ |
| **config/secrets_template.env** | Template for environment variables | ⭐⭐⭐ |

### 🐍 Python Source Code

#### API Ingestion Layer
| File | Purpose |
|------|---------|
| **src_ingestion_wistia_api.py** | Wistia API client with authentication, pagination, retry logic |
| **src_ingestion_ingest_media_stats.py** | Media-level stats ingestion with checkpoint/incremental support |

#### Transformation Layer
| File | Purpose |
|------|---------|
| **src_transformation_spark_jobs.py** | PySpark transformations and dimensional modeling |

### 🗄️ SQL Scripts

| File | Purpose |
|------|---------|
| **sql_ddl_schema.sql** | Complete data warehouse schema (dim_media, dim_visitor, fact_engagement) |
| **sql_queries_reporting.sql** | 15+ pre-built reporting queries for analytics |

### ⚙️ CI/CD & Deployment

| File | Purpose |
|------|---------|
| **github_workflows_daily_ingest.yml** | GitHub Actions workflow for daily media/visitor stats ingestion |
| **github_workflows_weekly_transform.yml** | GitHub Actions workflow for weekly transformation and DWH load |

### 📦 Configuration & Dependencies

| File | Purpose |
|------|---------|
| **requirements.txt** | Python dependencies (requests, pandas, pyspark, boto3, etc.) |

---

## 🚀 Quick Start Guide

### Step 1: Review Documentation
```bash
# Read in this order:
1. README.md              # Overview & architecture
2. ARCHITECTURE.md        # Design decisions
3. SETUP_INSTRUCTIONS.md  # Implementation steps
```

### Step 2: Set Up Local Environment
```bash
# Clone the repository
git clone <your-repo>
cd wistia-analytics-pipeline

# Create virtual environment
python3.9 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp config/secrets_template.env .env
# Edit .env with your Wistia API token and AWS credentials
```

### Step 3: Verify Setup
```bash
# Test Wistia API connection
python -m src_ingestion_wistia_api --test-connection

# Initialize database schema
psql postgresql://postgres:postgres@localhost:5432/wistia_analytics < sql_ddl_schema.sql

# Run media stats ingestion (test)
python -m src_ingestion_ingest_media_stats
```

### Step 4: Deploy to Production
```bash
# Push to GitHub
git add .
git commit -m "Initial project setup"
git push

# Configure GitHub Secrets (in GitHub UI)
# Then CI/CD workflows will run automatically
```

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    WISTIA STATS API                         │
│            (Media & Visitor Level Analytics)                │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────▼────────────┐
        │  API INGESTION LAYER    │  ← Python + requests
        │  ✅ Authentication       │
        │  ✅ Pagination           │
        │  ✅ Error Handling       │
        │  ✅ Incremental Logic    │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │   CLOUD STORAGE (S3)    │  ← Raw JSON files
        │  ✅ Date partitioning    │
        │  ✅ Encryption at rest   │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │  TRANSFORMATION LAYER   │  ← PySpark + SQL
        │  ✅ Schema validation    │
        │  ✅ Deduplication        │
        │  ✅ Dimensional modeling │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │  DATA WAREHOUSE         │  ← PostgreSQL/Redshift
        │  ✅ dim_media            │
        │  ✅ dim_visitor          │
        │  ✅ fact_media_engagement│
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │   REPORTING & ANALYTICS │  ← SQL Queries
        │  ✅ 15+ Pre-built reports│
        │  ✅ Custom dashboards    │
        └─────────────────────────┘
```

---

## 📊 Data Model (Star Schema)

### Dimension Tables

**dim_media** (Video Metadata)
- `media_id` (PK): Unique Wistia identifier
- `title`: Video title
- `url`: Video URL
- `channel`: Distribution channel (Facebook, YouTube, etc.)
- `created_at`: Creation timestamp
- `is_active`: Active/archived flag

**dim_visitor** (Visitor Geography)
- `visitor_id` (PK): Hashed identifier (privacy-protected)
- `ip_address_hashed`: Hashed IP for privacy
- `country`, `state`, `city`: Geographic location
- `first_seen`, `last_seen`: Engagement timeline

### Fact Table

**fact_media_engagement** (Engagement Metrics)
- `engagement_id` (PK): Composite key hash
- `media_id` (FK): Reference to dim_media
- `visitor_id` (FK): Reference to dim_visitor
- `engagement_date`: Date of engagement
- `play_count`: Number of times played
- `play_rate`: % of visitors who played
- `total_watch_time_seconds`: Watch duration
- `watched_percent`: % of video watched

---

## 🔑 Key Features Implemented

### ✅ API Ingestion
- Token-based Bearer authentication
- Automatic pagination handling
- Exponential backoff retry logic (3 attempts)
- Rate limiting handling (429 status codes)
- Comprehensive error logging

### ✅ Data Pipeline
- **Incremental Ingestion**: Only fetch updates since last run
- **Checkpoint System**: Save ingestion timestamps and status
- **Deduplication**: Remove duplicate records
- **Partition Strategy**: Year/Month/Day partitioning on S3

### ✅ Transformation
- **PySpark Jobs**: Scalable transformation engine
- **Schema Validation**: Ensure data quality
- **Dimensional Modeling**: Star schema design
- **Surrogate Keys**: Privacy-protected visitor IDs

### ✅ Data Quality
- Null value tracking
- Referential integrity checks
- Row count validation
- Anomaly detection

### ✅ CI/CD Pipeline
- GitHub Actions workflows (daily + weekly)
- Automated testing
- Slack notifications
- Error handling and alerts

### ✅ Security
- Environment variable encryption
- GitHub Secrets for credentials
- IP address hashing
- S3 bucket encryption
- Database SSL/TLS

---

## 📈 Reporting & Analytics

### Pre-Built Queries Included

1. **Daily Engagement Summary** - Daily metrics by channel
2. **Top Videos by Engagement** - Ranking by viewers/plays
3. **Geographic Distribution** - Engagement by country/state/city
4. **Engagement Trends** - 90-day trending analysis
5. **Video Performance Comparison** - Side-by-side metrics
6. **Visitor Segmentation** - Engagement levels
7. **Weekly Summary** - Weekly trend aggregation
8. **Most Engaged Videos per Country** - Top video by location
9. **Watch Time Analysis** - Completion rates
10. **Channel Comparison** - Performance across channels
11. **Repeat Visitor Analysis** - Loyalty metrics
12. **Data Quality Report** - Pipeline health check
13. **Cohort Analysis** - Visitor lifecycle tracking
14. **Custom Media Analysis** - Per-video deep dive
15. **Completion Funnel** - Video abandonment patterns

---

## 🔧 Technology Stack

| Layer | Technology | Reason |
|-------|-----------|--------|
| **API Client** | Python + requests | Simple, maintainable, standard |
| **Storage** | AWS S3 | Durable, scalable, cost-effective |
| **Transform** | PySpark + SQL | Distributed processing, scalable |
| **Data Warehouse** | PostgreSQL (dev) / Redshift (prod) | SQL analytics, proven at scale |
| **Orchestration** | GitHub Actions | Native GitHub integration, free tier |
| **Version Control** | Git | Industry standard |
| **Language** | Python 3.9+ | Widely adopted, excellent data libraries |

---

## 📋 Checklist for Implementation

### Phase 1: Local Development
- [ ] Clone repository
- [ ] Create Python virtual environment
- [ ] Install dependencies
- [ ] Configure .env file
- [ ] Test API connection
- [ ] Set up local database (Docker)
- [ ] Run media stats ingestion
- [ ] Verify data in database

### Phase 2: AWS Setup
- [ ] Create S3 bucket
- [ ] Configure AWS credentials
- [ ] Set up Redshift (or use PostgreSQL)
- [ ] Create IAM role for GitHub Actions

### Phase 3: GitHub Configuration
- [ ] Fork/clone repository
- [ ] Add GitHub Secrets (API token, AWS creds, etc.)
- [ ] Enable GitHub Actions
- [ ] Test workflows manually

### Phase 4: Production Deployment
- [ ] Run 7-day test period
- [ ] Monitor logs and metrics
- [ ] Validate data quality
- [ ] Create dashboards
- [ ] Document any customizations
- [ ] Submit final deliverables

---

## 📊 Expected Data Volumes

| Metric | Daily | Monthly | Yearly |
|--------|-------|---------|--------|
| Records/Media | ~1,000 | ~30K | ~365K |
| Raw Data Size | ~200 KB | ~6 MB | ~72 MB |
| Storage (S3) | $0.001 | $0.01 | $0.10 |
| Queries | 100K | 3M | 36M |

**Scales to:** 100+ media = 3.6 GB/year, 1000+ media = 36 GB/year

---

## 🛠️ File Deployment Guide

### For Local Development
```
wistia-analytics-pipeline/
├── README.md                          # Start here!
├── SETUP_INSTRUCTIONS.md              # Implementation guide
├── ARCHITECTURE.md                    # Design decisions
├── .gitignore                         # Git configuration
├── requirements.txt                   # Python dependencies
├── config/
│   └── secrets_template.env           # Copy to .env
├── src_ingestion_*.py                 # API ingestion code
├── src_transformation_*.py            # PySpark transformations
├── sql_ddl_schema.sql                 # Database schema
├── sql_queries_reporting.sql          # Analytics queries
└── github_workflows_*.yml             # Copy to .github/workflows/
```

### For GitHub
```
.github/
└── workflows/
    ├── daily-ingest.yml               # Daily pipeline
    └── weekly-transform.yml           # Weekly transformation
```

---

## 🚨 Important Notes

### ⚠️ Security
- **NEVER** commit `.env` file to Git
- **ALWAYS** use GitHub Secrets for credentials
- **HASH** IP addresses before storing
- **ENCRYPT** all data in transit (HTTPS/TLS)
- **ENCRYPT** data at rest (S3, RDS)

### 📌 Best Practices
- Run ingestion tests before deployment
- Keep detailed audit logs
- Monitor data quality daily
- Set up alerts for failures
- Document any customizations
- Review code before merging

### 🔄 Maintenance
- Check logs weekly
- Monitor data freshness
- Validate data quality metrics
- Update dependencies monthly
- Archive old raw data (policy: 90+ days)

---

## 📞 Support & Troubleshooting

### Common Issues

**API Returns 401 Unauthorized**
→ Check API token validity and permissions in Wistia admin

**S3 Upload Fails**
→ Verify AWS credentials and S3 bucket permissions

**Database Connection Error**
→ Check DATABASE_URL format and database is running

**PySpark Not Found**
→ Install with: `pip install pyspark>=3.3.0`

### Debug Steps
1. Check logs in `logs/` directory
2. Review GitHub Actions workflow runs
3. Verify environment variables with `env | grep -i WISTIA`
4. Test API connection: `python -m src_ingestion_wistia_api --test-connection`

---

## 📚 Additional Resources

- [Wistia API Documentation](https://docs.wistia.com/reference/get_stats-medias-mediaid)
- [AWS S3 Best Practices](https://docs.aws.amazon.com/s3/latest/userguide/best-practices.html)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [PySpark Documentation](https://spark.apache.org/docs/latest/api/python/)
- [GitHub Actions](https://docs.github.com/en/actions)

---

## 📋 Project Requirements Satisfaction

| Requirement | Status | Evidence |
|-------------|--------|----------|
| FR1: Own architecture design | ✅ | ARCHITECTURE.md, README.md |
| FR2: Token-based auth | ✅ | src_ingestion_wistia_api.py |
| FR3: Media metadata extraction | ✅ | src_ingestion_ingest_media_stats.py |
| FR4: Engagement metrics extraction | ✅ | get_media_stats() method |
| FR5: Visitor-level data extraction | ✅ | get_visitor_stats() method |
| FR6: Pagination implementation | ✅ | get_all_media_stats() with while loop |
| FR7: Incremental ingestion | ✅ | Checkpoint system, since parameter |
| FR8: 7-day production mode | ✅ | GitHub Actions scheduling (7+ days) |
| FR9: CI/CD pipeline | ✅ | github_workflows_*.yml files |
| FR10: Structured data model | ✅ | sql_ddl_schema.sql (star schema) |
| FR11: Dashboards & reports | ✅ | sql_queries_reporting.sql (15 queries) |
| FR12: GitHub repo + docs | ✅ | All files provided, fully documented |

---

## 🎯 Success Criteria

Your pipeline is successfully deployed when:
- ✅ API ingestion runs daily without errors
- ✅ Data loads to DWH within 1 hour of API fetch
- ✅ All 15 reporting queries return results
- ✅ Data quality checks pass 100%
- ✅ Slack notifications send on failure
- ✅ GitHub Actions workflows show green status
- ✅ Logs show incrementally increasing record counts
- ✅ No errors in production for 7+ consecutive days

---

## 📝 Final Notes

This is a **production-ready** project that includes:
- ✅ Complete source code
- ✅ Full documentation
- ✅ Database schema
- ✅ CI/CD workflows
- ✅ Error handling
- ✅ Data quality checks
- ✅ Reporting queries
- ✅ Security best practices

You can deploy this immediately or use it as a template for your own variations.

---

**Created**: December 2024  
**Version**: 1.0  
**Status**: Ready for Production  

🎉 **Ready to deploy! Good luck!** 🎉
