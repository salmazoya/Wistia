# 🎬 Wistia Analytics Pipeline - Usage Guide

**Your pipeline is now working with aggregate statistics!**

---

## ✅ What's Working

- ✅ **173 videos** tracked from Wistia API
- ✅ **Aggregate stats** (load_count, play_count, hours_watched, engagement_rate)
- ✅ **Data stored in S3** with date partitioning
- ✅ **Data loaded to Redshift** (dim_media + fact_media_daily_stats)
- ✅ **Ready for dashboard visualization**

---

## 🚀 Daily Workflow

### Step 1: Ingest Data from Wistia API

```bash
# Activate virtual environment
source venv/bin/activate  # or: conda activate your_env

# Run ingestion (fetches all media + stats, uploads to S3)
python -m src.ingestion.ingest_aggregate_stats
```

**What it does:**
- Fetches all 173 videos from Wistia API
- Gets aggregate stats for each video
- Uploads JSON to S3: `s3://wistia-raw/raw/aggregate_stats/year=YYYY/month=MM/day=DD/`
- Takes ~30 seconds

### Step 2: Transform and Load to Redshift

```bash
# Load data from S3 to Redshift
python -m src.transformation.load_to_redshift_simple
```

**What it does:**
- Reads JSON from S3
- Transforms into dim_media + fact_media_daily_stats
- Loads to Redshift (upserts dim_media, replaces today's facts)
- Takes ~1-2 minutes for 173 records

### Step 3: View Data in Redshift

```bash
# Query the data
python3 << 'EOF'
import psycopg2, os
from dotenv import load_dotenv
load_dotenv()

conn = psycopg2.connect(
    host=os.getenv('REDSHIFT_HOST'),
    port=int(os.getenv('REDSHIFT_PORT')),
    database=os.getenv('REDSHIFT_DATABASE'),
    user=os.getenv('REDSHIFT_USER'),
    password=os.getenv('REDSHIFT_PASSWORD')
)

cursor = conn.cursor()

# Top 10 videos by plays
cursor.execute("""
    SELECT m.name, f.play_count, f.hours_watched, f.engagement_rate
    FROM fact_media_daily_stats f
    JOIN dim_media m ON f.media_id = m.media_id
    WHERE f.stat_date = CURRENT_DATE
    ORDER BY f.play_count DESC
    LIMIT 10;
""")

print("\n📊 Top 10 Videos by Plays Today:\n")
for row in cursor.fetchall():
    print(f"  {row[0][:50]:50s} | Plays: {row[1]:6d} | Hours: {row[2]:8.2f} | Engagement: {row[3]:5.2f}%")

conn.close()
EOF
```

---

## 📊 Database Schema

### Tables

1. **`dim_media`** - Video metadata (173 records)
   - media_id (PK)
   - name, duration_seconds, created_at, status, etc.

2. **`fact_media_daily_stats`** - Daily aggregate stats per video
   - stat_id (PK)
   - media_id (FK → dim_media)
   - stat_date
   - load_count, play_count, hours_watched, engagement_rate

3. **`etl_pipeline_log`** - Pipeline execution tracking

### Available Views

```sql
-- Video performance summary
SELECT * FROM vw_video_performance LIMIT 10;

-- Daily trends
SELECT * FROM vw_daily_trends ORDER BY stat_date DESC LIMIT 7;

-- Top videos (last 30 days)
SELECT * FROM vw_top_videos_30d LIMIT 10;
```

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| [`src/ingestion/ingest_aggregate_stats.py`](src/ingestion/ingest_aggregate_stats.py) | Fetch data from Wistia API → S3 |
| [`src/transformation/load_to_redshift_simple.py`](src/transformation/load_to_redshift_simple.py) | Transform S3 data → Redshift |
| [`sql/ddl_schema_aggregate.sql`](sql/ddl_schema_aggregate.sql) | Redshift schema definition |
| [`.env`](.env) | Configuration (API keys, AWS credentials) |

---

## 🔄 Automation Options

### Option A: Daily Cron Job (Local)

```bash
# Add to crontab: crontab -e
0 6 * * * cd /Users/salmaahmed/Desktop/DEA/EndToEnd/Wistia && source venv/bin/activate && python -m src.ingestion.ingest_aggregate_stats && python -m src.transformation.load_to_redshift_simple
```

### Option B: GitHub Actions (Already configured)

Your `.github/workflows/daily_ingest.yml` runs daily - just update it to use the new scripts:

```yaml
- name: Run ingestion
  run: python -m src.ingestion.ingest_aggregate_stats

- name: Load to Redshift
  run: python -m src.transformation.load_to_redshift_simple
```

### Option C: AWS Lambda (For transformation only)

Use the PySpark version for Lambda: [`src/transformation/transform_aggregate_stats.py`](src/transformation/transform_aggregate_stats.py)

---

## 📈 What Data is Available

From your test run, you have videos with significant engagement:

- **110K+ loads** on top videos
- **43K+ plays** on popular content
- **2,651+ hours watched** on best performers
- Engagement rates and watch percentages

### Sample Data Points

```
Chris Face VSL The Gap Method Facebook Paid Ads
  - Load count: 110,733
  - Play count: 43,810
  - Hours watched: 2,651.99

Chris Face VSL The Gap Method Youtube Paid Ads
  - Load count: 111,149
  - Play count: 16,680
  - Hours watched: 336.86
```

---

## 🎯 Next Steps

1. **Run Streamlit Dashboard**
   ```bash
   cd streamlit_dashboard
   streamlit run streamlit_app.py
   ```
   - Dashboard queries need to be updated to use new schema
   - See: [`streamlit_dashboard/sql_queries.py`](streamlit_dashboard/sql_queries.py)

2. **Schedule Daily Runs**
   - Choose automation method above
   - Run ingestion + transformation daily

3. **Add More Analytics**
   - Create custom SQL queries
   - Build additional Redshift views
   - Expand dashboard visualizations

---

## 🐛 Troubleshooting

### Ingestion fails
```bash
# Check API token
echo $WISTIA_API_TOKEN

# Test API manually
python test_wistia_api.py
```

### Transformation fails
```bash
# Check S3 data exists
aws s3 ls s3://wistia-raw/raw/aggregate_stats/ --recursive

# Check Redshift connection
python create_redshift_schema.py
```

### "Module not found" errors
```bash
# Reinstall dependencies
pip install -r requirements.txt
```

---

## 📞 Quick Commands

```bash
# Full pipeline run
python -m src.ingestion.ingest_aggregate_stats && python -m src.transformation.load_to_redshift_simple

# Check S3 data
aws s3 ls s3://wistia-raw/raw/aggregate_stats/year=2025/month=12/day=09/

# Query Redshift
psql -h redshift-cluster-1.cogqikmoeqza.us-east-1.redshift.amazonaws.com \
     -U awsuser \
     -d dev \
     -p 5439 \
     -c "SELECT COUNT(*) FROM dim_media;"

# Run dashboard
cd streamlit_dashboard && streamlit run streamlit_app.py
```

---

**Last Updated:** December 9, 2025
**Pipeline Status:** ✅ Fully Operational
**Records:** 173 videos, 173 daily stats
**Data Source:** Wistia API (aggregate statistics)
