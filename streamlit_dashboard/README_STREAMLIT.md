# 🎬 Wistia Video Analytics - Streamlit Dashboard

Production-grade interactive dashboard for visualizing Wistia video analytics data stored in AWS Redshift.

---

## ✨ Features

### 📊 Dashboard Sections

1. **Key Performance Indicators**
   - Total videos, viewers, plays
   - Average watch percentage
   - Total watch time

2. **Top Videos by Engagement**
   - Top 10 performing videos
   - Plays and engagement metrics
   - Interactive bar charts

3. **Geographic Distribution**
   - Viewers by country and state
   - Interactive world map visualization
   - Country-level filtering

4. **Engagement Trends**
   - Daily plays and viewers over time
   - Dual-axis time series charts
   - Customizable date ranges (7-90 days)

5. **Video Performance Comparison**
   - Detailed metrics by video
   - Scatter plot: Plays vs Watch %
   - Filter by specific videos

6. **Watch Completion Analysis**
   - Completion rate distribution (0-25%, 25-50%, etc.)
   - Pie chart visualization
   - Engagement quality insights

7. **Channel Performance** (Bonus)
   - Metrics aggregated by channel
   - Channel comparison charts

### 🚀 Technical Features

- **Real-time Data**: 5-minute cache refresh
- **Interactive Filters**: Date range, country, video selection
- **Download Data**: Export any table to CSV
- **Responsive Design**: Works on desktop and mobile
- **Error Handling**: User-friendly error messages
- **Performance**: Optimized queries with caching
- **Production Ready**: Logging, monitoring, retry logic

---

## 🏃 Quick Start

### Prerequisites

- Python 3.9+
- AWS Redshift cluster with Wistia data
- Database tables: `dim_media`, `dim_visitor`, `fact_media_engagement`

### 1. Install Dependencies

```bash
cd streamlit_dashboard
pip install -r requirements.txt
```

### 2. Configure Secrets

```bash
# Copy template
cp .streamlit/secrets.toml.example .streamlit/secrets.toml

# Edit with your Redshift credentials
nano .streamlit/secrets.toml
```

Add your credentials:

```toml
[redshift]
host = "your-cluster.us-east-1.redshift.amazonaws.com"
port = 5439
database = "wistia_analytics"
user = "your_username"
password = "your_password"
```

### 3. Run the Dashboard

```bash
streamlit run streamlit_app.py
```

The dashboard will open at **http://localhost:8501** 🎉

---

## 📁 Project Structure

```
streamlit_dashboard/
├── streamlit_app.py              # Main dashboard application
├── sql_queries.py                # Database query functions
├── streamlit_utils.py            # Utility functions
├── requirements.txt              # Python dependencies
├── .streamlit/
│   ├── secrets.toml.example     # Credentials template
│   └── config.toml              # Streamlit configuration (optional)
├── STREAMLIT_DEPLOYMENT.md      # Deployment guide
└── README_STREAMLIT.md          # This file
```

---

## 🎨 Dashboard Sections Overview

### Section A: Key Metrics

Displays high-level KPIs in a 5-column layout:

```python
col1, col2, col3, col4, col5 = st.columns(5)
# Shows: Total Videos | Total Viewers | Total Plays | Avg Watch % | Total Watch Time
```

### Section B: Top Videos

Top 10 videos by engagement with:
- Interactive data table
- Horizontal bar chart colored by watch percentage
- CSV download option

### Section C: Geographic Distribution

Viewers and engagement by location:
- Filterable by country
- Top 20 countries visualization
- State-level breakdown

### Section D: Engagement Trends

Time series analysis:
- Dual-axis chart (plays + viewers)
- Customizable lookback period (7-90 days)
- Expandable data table

### Section E: Video Performance

Detailed video metrics:
- Scatter plot: Plays vs Watch %
- Bubble size = Unique viewers
- Color = Channel
- Filter by specific video

### Section F: Watch Completion

Audience retention analysis:
- Completion buckets (0-25%, 25-50%, 50-75%, 75-100%)
- Pie chart visualization
- Percentage breakdown

### Bonus: Channel Performance

Aggregate metrics by channel:
- Videos, plays, viewers per channel
- Average watch percentage
- Total watch time

---

## 🔧 Configuration

### Sidebar Filters

1. **Date Range**: Select start and end dates
   - Default: Last 30 days
   - Maximum range: 365 days

2. **Geography**: Filter by country
   - Default: "All"
   - Populated from `dim_visitor` table

3. **Video**: Filter by specific video
   - Default: "All"
   - Populated from `dim_media` table

4. **Trend Analysis**: Days to analyze
   - Range: 7-90 days
   - Default: 30 days

### Refresh Data

Click the **🔄 Refresh Data** button in the sidebar to clear cache and reload all data.

---

## 📊 Data Requirements

The dashboard expects the following Redshift tables:

### `dim_media`

```sql
CREATE TABLE dim_media (
    media_id VARCHAR(50) PRIMARY KEY,
    title VARCHAR(500),
    channel VARCHAR(100),
    created_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);
```

### `dim_visitor`

```sql
CREATE TABLE dim_visitor (
    visitor_id VARCHAR(100) PRIMARY KEY,
    country VARCHAR(100),
    state VARCHAR(100)
);
```

### `fact_media_engagement`

```sql
CREATE TABLE fact_media_engagement (
    engagement_id VARCHAR(100) PRIMARY KEY,
    media_id VARCHAR(50),
    visitor_id VARCHAR(100),
    engagement_date DATE,
    play_count INTEGER,
    watched_percent DECIMAL(5,4),
    total_watch_time_seconds INTEGER,
    FOREIGN KEY (media_id) REFERENCES dim_media(media_id),
    FOREIGN KEY (visitor_id) REFERENCES dim_visitor(visitor_id)
);
```

See [../sql/ddl_schema.sql](../sql/ddl_schema.sql) for complete schema.

---

## 🚀 Deployment

### Streamlit Cloud (Recommended)

1. **Push to GitHub**
2. **Connect Streamlit Cloud** to your repository
3. **Configure secrets** in Streamlit Cloud dashboard
4. **Deploy!**

See [STREAMLIT_DEPLOYMENT.md](STREAMLIT_DEPLOYMENT.md) for detailed deployment instructions.

### Other Options

- **Local**: Run with `streamlit run streamlit_app.py`
- **Docker**: Use provided Dockerfile
- **AWS EC2**: Deploy with systemd service
- **Kubernetes**: Deploy as containerized service

---

## 🔒 Security

### Best Practices

1. **Never commit secrets**: `.streamlit/secrets.toml` is in `.gitignore`
2. **Use environment variables** in production
3. **Restrict Redshift access**: Configure security groups
4. **Enable SSL/TLS**: For database connections
5. **Add authentication**: Use Streamlit's built-in auth

### Redshift Security

Ensure your Redshift security group allows connections from:
- Your local IP (for testing)
- Streamlit Cloud IPs (for production)

---

## 📈 Performance Optimization

### Caching

All data queries are cached with `@st.cache_data(ttl=300)`:

```python
@st.cache_data(ttl=300)  # 5 minutes
def load_key_metrics(_conn):
    return sql_queries.get_key_metrics(_conn)
```

Adjust TTL based on your needs:
- Static data: `ttl=3600` (1 hour)
- Real-time data: `ttl=60` (1 minute)

### Query Optimization

- Queries use indexes on `engagement_date`, `media_id`, `visitor_id`
- Results limited to reasonable defaults (top 10, 20, etc.)
- Optional date filtering to reduce data scanned

### Connection Pooling

The `handle_redshift_connection()` context manager includes:
- Automatic retry logic (3 attempts)
- Connection timeout (10 seconds)
- Proper connection cleanup

---

## 🐛 Troubleshooting

### Common Issues

#### "Unable to connect to database"

**Solutions:**
- Verify Redshift cluster is running
- Check security group allows your IP
- Confirm credentials in `secrets.toml`
- Test connection with `psql` or SQL client

#### "No data available"

**Solutions:**
- Verify data exists in Redshift tables
- Check date filters aren't too restrictive
- Run SQL queries manually to verify data

#### "ModuleNotFoundError"

**Solution:**
```bash
pip install -r requirements.txt
```

#### Dashboard is slow

**Solutions:**
- Increase cache TTL
- Add database indexes
- Reduce date ranges
- Upgrade Redshift cluster

---

## 📚 Documentation

- [STREAMLIT_DEPLOYMENT.md](STREAMLIT_DEPLOYMENT.md) - Deployment guide
- [../docs/00_PROJECT_GUIDE.md](../docs/00_PROJECT_GUIDE.md) - Project overview
- [../sql/queries_reporting.sql](../sql/queries_reporting.sql) - SQL query examples

---

## 🤝 Contributing

### Adding New Sections

1. **Create SQL query** in `sql_queries.py`:
```python
def get_new_metric(conn):
    query = "SELECT ... FROM ..."
    return pd.read_sql_query(query, conn)
```

2. **Add caching function** in `streamlit_app.py`:
```python
@st.cache_data(ttl=300)
def load_new_metric(_conn):
    return sql_queries.get_new_metric(_conn)
```

3. **Display in dashboard**:
```python
st.header("New Section")
data = load_new_metric(conn)
st.dataframe(data)
```

### Adding Visualizations

Use Plotly for interactive charts:

```python
import plotly.express as px

fig = px.bar(df, x='category', y='value', color='metric')
st.plotly_chart(fig, use_container_width=True)
```

---

## 🔗 Useful Links

- [Streamlit Documentation](https://docs.streamlit.io/)
- [Plotly Graphing Library](https://plotly.com/python/)
- [AWS Redshift Documentation](https://docs.aws.amazon.com/redshift/)
- [Streamlit Cloud](https://streamlit.io/cloud)

---

## 📝 License

This dashboard is part of the Wistia Analytics Pipeline project.

---

## 🆘 Support

For issues or questions:
1. Check [STREAMLIT_DEPLOYMENT.md](STREAMLIT_DEPLOYMENT.md) troubleshooting section
2. Review [Streamlit Community Forum](https://discuss.streamlit.io/)
3. Open an issue on GitHub

---

**Dashboard Version:** 1.0.0
**Last Updated:** December 2024
**Built with:** Streamlit 1.28+ | Plotly 5.17+ | AWS Redshift
