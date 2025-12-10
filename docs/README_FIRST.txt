# 📑 Wistia Analytics Pipeline - Quick Reference Index

## 🎯 Start Here: The 5-Minute Overview

You have received a **complete, production-ready data engineering pipeline** for Wistia video analytics. Here's what you need to know:

### What You Got
✅ API ingestion code (Python)  
✅ Data transformation code (PySpark)  
✅ Database schema (SQL)  
✅ CI/CD workflows (GitHub Actions)  
✅ Complete documentation  
✅ Reporting queries (15+ pre-built)  
✅ Local development stack (Docker)  

### What You Need to Do
1. Read **00_PROJECT_GUIDE.md** (10 min)
2. Follow **SETUP_INSTRUCTIONS.md** (1-2 hours)
3. Deploy to GitHub and watch it go! ✨

### Key Files in Order of Importance

| Priority | File | Size | Purpose |
|----------|------|------|---------|
| 🔴 **1st** | **00_PROJECT_GUIDE.md** | 15 KB | **START HERE - Complete project overview** |
| 🔴 **2nd** | **README.md** | 12 KB | Architecture diagram, quick start |
| 🔴 **3rd** | **SETUP_INSTRUCTIONS.md** | 12 KB | Step-by-step implementation guide |
| 🟡 **4th** | **ARCHITECTURE.md** | 13 KB | Design decisions and rationale |
| 🟢 **5th** | Source code files | 43 KB | Python/PySpark/SQL implementation |
| 🟢 **6th** | Workflow files | 13 KB | GitHub Actions CI/CD |
| 🔵 | Config files | 11 KB | Environment setup |

---

## 📁 Complete File Listing

### 📄 Documentation (Read These First!)
```
00_PROJECT_GUIDE.md              (15 KB) ⭐ Master guide - start here
README.md                         (12 KB) ⭐ Project overview
ARCHITECTURE.md                   (13 KB) ⭐ Design decisions
SETUP_INSTRUCTIONS.md             (12 KB) ⭐ Implementation steps
DELIVERABLES_SUMMARY.md           (17 KB) Project contents breakdown
```

### 🐍 Python Source Code
```
src_ingestion_wistia_api.py       (13 KB) Wistia API client
src_ingestion_ingest_media_stats.py (12 KB) Media ingestion logic
src_transformation_spark_jobs.py  (18 KB) PySpark transformations
```

### 🗄️ SQL Databases
```
sql_ddl_schema.sql                (9.5 KB) Create tables (dim + fact)
sql_queries_reporting.sql         (14 KB) 15 pre-built reporting queries
```

### ⚙️ CI/CD & Workflows
```
github_workflows_daily_ingest.yml (4.8 KB) Daily API ingestion
github_workflows_weekly_transform.yml (8.4 KB) Weekly transform & load
```

### 📦 Configuration & Setup
```
requirements.txt                  (0.7 KB) Python dependencies
config_secrets_template.env       (6.5 KB) Environment variables
docker-compose.yml                (3.0 KB) Local dev stack
.gitignore                        (1.5 KB) Git ignore rules
```

**Total Size**: ~167 KB of production code and docs
**Total Files**: 18 files (everything you need!)

---

## 🚀 Quick Start (3 Steps)

### Step 1: Understand the Project (10 minutes)
```bash
# Read these files in order:
1. Open: 00_PROJECT_GUIDE.md
2. Read: README.md
3. Skim: ARCHITECTURE.md
```

### Step 2: Setup Environment (1-2 hours)
```bash
# Follow SETUP_INSTRUCTIONS.md section by section:
1. Clone repository
2. Create Python virtual environment
3. Install dependencies (pip install -r requirements.txt)
4. Configure .env file
5. Start Docker database (docker-compose up -d)
6. Initialize schema (psql < sql_ddl_schema.sql)
7. Test API (python -m src_ingestion_wistia_api --test-connection)
```

### Step 3: Deploy (30 minutes)
```bash
# Push to GitHub and configure workflows
1. git add . && git commit && git push
2. Go to GitHub Settings > Secrets and add:
   - WISTIA_API_TOKEN
   - AWS_ACCESS_KEY_ID
   - AWS_SECRET_ACCESS_KEY
   - DATABASE_URL
3. Copy workflows to .github/workflows/
4. Enable GitHub Actions
5. Watch it go! ✨
```

---

## 📊 Architecture at a Glance

```
Wistia API → Python Ingestion → AWS S3 (Raw JSON)
                                    ↓
                            PySpark Transformation
                                    ↓
                    PostgreSQL/Redshift (DWH)
                                    ↓
                            SQL Reporting Queries
```

**Pattern**: ELT (Extract-Load-Transform)  
**Frequency**: Daily ingestion, weekly transformation  
**Language**: Python, PySpark, SQL  
**Cloud**: AWS (S3, RDS, Redshift)  
**CI/CD**: GitHub Actions  

---

## 🔑 Key Components

### 1️⃣ API Ingestion (`src_ingestion_wistia_api.py`)
- Connects to Wistia Stats API with Bearer token
- Automatically handles pagination
- Implements exponential backoff (3 retries)
- Rate limiting aware (429 handling)
- Comprehensive error logging

### 2️⃣ Data Staging (`src_ingestion_ingest_media_stats.py`)
- Fetches data incrementally (only updates since last run)
- Saves raw JSON to S3 with date partitioning
- Maintains checkpoints for recovery
- Tracks ingestion history

### 3️⃣ Transformation (`src_transformation_spark_jobs.py`)
- Creates star schema (dimension + fact tables)
- Deduplicates records
- Generates surrogate keys (hashed for privacy)
- Data quality validation
- Supports distributed processing

### 4️⃣ Data Warehouse (`sql_ddl_schema.sql`)
```
dim_media (video metadata)
    ↓
fact_media_engagement (metrics)
    ↑
dim_visitor (geography, privacy-hashed IP)
```

### 5️⃣ Reporting (`sql_queries_reporting.sql`)
- 15 pre-built queries
- Video performance analysis
- Geographic segmentation
- Engagement trends
- Visitor cohorts

### 6️⃣ Automation (`github_workflows_*.yml`)
- Daily ingestion (2 AM UTC)
- Weekly transformation (6 AM UTC Monday)
- Automated testing
- Slack notifications
- Error handling

---

## 💾 Data Flow

```
                    DAY 1
    ┌─────────────────────────────────────┐
    │ Wistia API (media + visitor stats)  │
    └──────────────┬──────────────────────┘
                   │ (Python requests)
    ┌──────────────▼──────────────────────┐
    │ S3 Raw Data (/raw/media/.../*.json) │
    │ Checkpoints saved locally/S3        │
    └──────────────┬──────────────────────┘
                   │
                   ↓ (Incremental: only new/updated records)
    ┌──────────────────────────────────────┐
    │ Next Ingestion (Daily at 2 AM UTC)   │
    └──────────────────────────────────────┘

                    WEEK 1
    ┌──────────────────────────────────────┐
    │ All Raw Data from S3 (7 days)       │
    └──────────────┬──────────────────────┘
                   │ (PySpark transformation)
    ┌──────────────▼──────────────────────┐
    │ Dimensional Tables (Parquet)         │
    │ - dim_media                          │
    │ - dim_visitor                        │
    │ - fact_media_engagement              │
    └──────────────┬──────────────────────┘
                   │ (SQL INSERT/UPSERT)
    ┌──────────────▼──────────────────────┐
    │ PostgreSQL / Redshift (DWH)         │
    └──────────────┬──────────────────────┘
                   │ (SQL Queries)
    ┌──────────────▼──────────────────────┐
    │ Reports & Analytics                  │
    │ - Top videos                         │
    │ - Geographic breakdown               │
    │ - Engagement trends                  │
    │ - Watch completion                   │
    └──────────────────────────────────────┘
```

---

## 🎯 What Each File Does

### API Integration
- **wistia_api.py**: Handles all communication with Wistia
  ```python
  client = WistiaAPIClient(token)
  media_stats, success = client.get_all_media_stats("v08dlrgr7v")
  visitor_stats, success = client.get_all_visitor_stats("v08dlrgr7v")
  ```

### Data Ingestion
- **ingest_media_stats.py**: Orchestrates daily fetch
  ```python
  ingestion = MediaStatsIngestion(api_client, storage_client, config)
  summary = ingestion.ingest_media_stats(["v08dlrgr7v", "gskhw4w4lm"])
  ```

### Transformation
- **spark_jobs.py**: PySpark dimensional modeling
  ```python
  transformer = SparkTransformer()
  dim_media = transformer.create_dim_media(raw_df)
  fact_engagement = transformer.create_fact_media_engagement(media_df, visitor_df)
  ```

### Database
- **schema.sql**: Define tables
  ```sql
  CREATE TABLE dim_media (media_id VARCHAR(50) PRIMARY KEY, ...);
  CREATE TABLE fact_media_engagement (...);
  ```

### Reporting
- **queries.sql**: Analytics queries
  ```sql
  SELECT title, COUNT(*) as viewers FROM fact_media_engagement
  GROUP BY title ORDER BY viewers DESC;
  ```

---

## 🛠️ Technology Stack

| Layer | Tool | Why This? |
|-------|------|-----------|
| **API** | Python requests | Simple, widely used, great error handling |
| **Ingestion** | Python | Flexible, good for I/O operations |
| **Transform** | PySpark | Scalable, SQL-like, distributed |
| **Storage** | AWS S3 | Durable, affordable, audit trail |
| **Database** | PostgreSQL (dev) / Redshift (prod) | SQL, proven at scale |
| **CI/CD** | GitHub Actions | Native GitHub, free, simple |
| **Language** | Python 3.9+ | Data science standard, great libraries |

---

## 📈 Performance Expectations

**Daily Ingestion**
- 2 media IDs × 1,000 visitor records = 2,000 rows/day
- ~200 KB raw JSON
- ~5 minutes to complete
- 3 retries for rate limiting

**Weekly Transformation**
- 7 days × 2,000 rows = 14,000 total rows
- PySpark single-machine: ~5-10 minutes
- Output: Parquet format (~50 KB compressed)

**Reporting**
- 15 pre-built queries
- Query times: <1 second on PostgreSQL

**Scalability**
- Current design: 2 media IDs
- Can easily scale to: 100+ media (3.6 GB/year)
- Redshift handles: 1000+ media (36+ GB/year)

---

## 🔒 Security Checklist

- ✅ API token in .env (never committed)
- ✅ AWS keys in GitHub Secrets
- ✅ IP addresses hashed in database
- ✅ HTTPS for all API calls
- ✅ S3 encryption at rest
- ✅ Database SSL/TLS
- ✅ No secrets in logs
- ✅ .gitignore protects sensitive files

---

## 📋 Deployment Checklist

Before you deploy:
- [ ] Read 00_PROJECT_GUIDE.md
- [ ] Follow SETUP_INSTRUCTIONS.md completely
- [ ] Test local ingestion: `python -m src_ingestion_wistia_api --test-connection`
- [ ] Verify database: `psql $DATABASE_URL -c "SELECT COUNT(*) FROM dim_media;"`
- [ ] Configure .env file
- [ ] Push to GitHub
- [ ] Add GitHub Secrets (6 items)
- [ ] Copy workflows to .github/workflows/
- [ ] Run workflow manually (test)
- [ ] Set schedule for production
- [ ] Enable Slack notifications (optional)

---

## 🎓 Learning Resources

**To understand the code:**
1. Read the docstrings in each Python file
2. Review inline comments in SQL
3. Check ARCHITECTURE.md for design decisions

**To customize:**
1. SQL queries in sql_queries_reporting.sql
2. Spark transformations in src_transformation_spark_jobs.py
3. API fields in src_ingestion_wistia_api.py

**To troubleshoot:**
1. Check logs in logs/ directory
2. Review GitHub Actions run details
3. Consult SETUP_INSTRUCTIONS.md troubleshooting section

---

## 🎯 Success Metrics

You've successfully deployed when:
✅ Daily ingestion runs for 7+ days without errors  
✅ Data appears in PostgreSQL/Redshift  
✅ All 15 reporting queries return results  
✅ Data freshness is <24 hours  
✅ Slack notifications work  
✅ Logs show increasing record counts  
✅ GitHub Actions all show green status  

---

## 💡 Tips & Tricks

**Tip 1**: Start with local testing
```bash
export WISTIA_API_TOKEN=<your_token>
python -m src_ingestion_wistia_api --test-connection
```

**Tip 2**: Debug with smaller batches
```python
# Edit config to limit records
BATCH_SIZE=10  # Default 100
```

**Tip 3**: Monitor with tail -f
```bash
tail -f logs/pipeline.log  # Watch in real-time
```

**Tip 4**: Use pgAdmin for database GUI
```
http://localhost:5050
Login: admin@example.com / admin
```

**Tip 5**: Incremental is your friend
```
First run: Fetch all historical data
Subsequent: Only new/updated records
```

---

## 📞 Getting Help

**Problem: API returns 401**  
→ Check WISTIA_API_TOKEN in .env  

**Problem: S3 upload fails**  
→ Verify AWS credentials and bucket name  

**Problem: Database connection error**  
→ Ensure database is running (docker-compose ps)  

**Problem: PySpark not found**  
→ Run: pip install pyspark>=3.3.0  

**Problem: GitHub Actions fails**  
→ Check SETUP_INSTRUCTIONS.md section 6 (GitHub Configuration)  

---

## 🚀 Next Steps

### Immediate (Now)
1. Read 00_PROJECT_GUIDE.md
2. Review SETUP_INSTRUCTIONS.md
3. Clone the repo locally

### Short-term (Today)
1. Create virtual environment
2. Install dependencies
3. Test API connection
4. Start PostgreSQL with docker-compose

### Medium-term (This week)
1. Initialize database schema
2. Run first ingestion manually
3. Verify data in database
4. Deploy to GitHub

### Long-term (This month)
1. Run 7-day test cycle
2. Monitor data quality
3. Set up dashboards
4. Fine-tune queries

---

## 📚 File Dependencies

```
To use this project, you need:

1. Python 3.9+
   ├── requests (HTTP)
   ├── pandas (data)
   ├── pyspark (transform)
   └── psycopg2 (database)

2. Docker (optional but recommended)
   ├── PostgreSQL image
   ├── pgAdmin image
   └── LocalStack image (optional)

3. AWS Account (production)
   ├── S3 bucket
   ├── IAM credentials
   └── Redshift cluster (optional)

4. GitHub Account
   └── Secrets configured
```

---

## 🎉 You're Ready!

You have a complete, production-ready pipeline. Now:

1. **Read** 00_PROJECT_GUIDE.md (10 min)
2. **Follow** SETUP_INSTRUCTIONS.md (1-2 hours)
3. **Deploy** to GitHub (30 min)
4. **Monitor** first runs (continuous)
5. **Enjoy** automated data pipeline! 🚀

---

**Created**: December 2024  
**Files**: 18 total (code + docs + config)  
**Status**: Production-Ready  
**Next Action**: Read 00_PROJECT_GUIDE.md ⬅️

🎯 **Let's build something awesome!** 🎯
