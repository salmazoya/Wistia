# Streamlit Dashboard Deployment Guide

## 🎯 Overview

This guide covers deploying the Wistia Video Analytics Streamlit dashboard to production using Streamlit Cloud.

---

## 📋 Prerequisites

Before deploying, ensure you have:

- ✅ AWS Redshift cluster running and accessible
- ✅ Database tables created (`dim_media`, `dim_visitor`, `fact_media_engagement`)
- ✅ GitHub repository with the dashboard code
- ✅ Streamlit Cloud account (free tier available)

---

## 🚀 Deployment Options

### Option 1: Streamlit Cloud (Recommended)

#### Step 1: Prepare Your Repository

1. **Push code to GitHub:**
```bash
cd streamlit_dashboard
git add .
git commit -m "Add Streamlit dashboard"
git push origin main
```

2. **Verify required files:**
```
streamlit_dashboard/
├── streamlit_app.py
├── sql_queries.py
├── streamlit_utils.py
├── requirements.txt
└── .streamlit/
    └── secrets.toml.example
```

#### Step 2: Deploy to Streamlit Cloud

1. **Sign up for Streamlit Cloud:**
   - Go to https://streamlit.io/cloud
   - Sign in with your GitHub account

2. **Create a new app:**
   - Click "New app"
   - Select your repository
   - Branch: `main`
   - Main file path: `streamlit_dashboard/streamlit_app.py`
   - Click "Deploy"

#### Step 3: Configure Secrets

1. **In Streamlit Cloud dashboard:**
   - Go to your app settings
   - Click "Secrets" in the left sidebar

2. **Add your Redshift credentials:**
```toml
[redshift]
host = "your-redshift-cluster.us-east-1.redshift.amazonaws.com"
port = 5439
database = "wistia_analytics"
user = "your_username"
password = "your_password"
```

3. **Save secrets** - The app will automatically restart

#### Step 4: Configure Redshift Security

1. **Update Redshift security group:**
   - Add Streamlit Cloud IP addresses to your Redshift security group
   - Streamlit Cloud IPs: Check https://docs.streamlit.io/streamlit-community-cloud/get-started/trust-and-security

2. **Make cluster publicly accessible (if needed):**
   - In AWS Console → Redshift → Clusters
   - Modify cluster → Enable "Publicly accessible"
   - **Security Note:** Use strong passwords and restrict IP access

---

### Option 2: Local Deployment

#### Step 1: Install Dependencies

```bash
cd streamlit_dashboard
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### Step 2: Configure Secrets

1. **Create secrets file:**
```bash
mkdir -p .streamlit
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

2. **Edit `.streamlit/secrets.toml`:**
```toml
[redshift]
host = "your-redshift-cluster.us-east-1.redshift.amazonaws.com"
port = 5439
database = "wistia_analytics"
user = "your_username"
password = "your_password"
```

#### Step 3: Run Locally

```bash
streamlit run streamlit_app.py
```

The dashboard will open at `http://localhost:8501`

---

### Option 3: Docker Deployment

#### Step 1: Create Dockerfile

Create `streamlit_dashboard/Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY streamlit_app.py .
COPY sql_queries.py .
COPY streamlit_utils.py .

# Expose Streamlit port
EXPOSE 8501

# Health check
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Run the app
CMD ["streamlit", "run", "streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

#### Step 2: Build and Run

```bash
cd streamlit_dashboard

# Build image
docker build -t wistia-dashboard .

# Run container
docker run -p 8501:8501 \
  -e REDSHIFT_HOST="your-cluster.us-east-1.redshift.amazonaws.com" \
  -e REDSHIFT_PORT="5439" \
  -e REDSHIFT_DATABASE="wistia_analytics" \
  -e REDSHIFT_USER="your_user" \
  -e REDSHIFT_PASSWORD="your_password" \
  wistia-dashboard
```

Access at `http://localhost:8501`

---

### Option 4: AWS EC2 Deployment

#### Step 1: Launch EC2 Instance

1. **Launch instance:**
   - AMI: Ubuntu Server 22.04 LTS
   - Instance type: t3.small (minimum)
   - Security group: Allow inbound on port 8501

2. **SSH into instance:**
```bash
ssh -i your-key.pem ubuntu@your-ec2-ip
```

#### Step 2: Install Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and pip
sudo apt install python3-pip python3-venv -y

# Clone repository
git clone https://github.com/your-username/your-repo.git
cd your-repo/streamlit_dashboard

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### Step 3: Configure Secrets

```bash
mkdir -p .streamlit
nano .streamlit/secrets.toml
```

Add your Redshift credentials, then save (Ctrl+X, Y, Enter).

#### Step 4: Run with Systemd (Production)

1. **Create service file:**
```bash
sudo nano /etc/systemd/system/streamlit-dashboard.service
```

2. **Add configuration:**
```ini
[Unit]
Description=Wistia Streamlit Dashboard
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/your-repo/streamlit_dashboard
Environment="PATH=/home/ubuntu/your-repo/streamlit_dashboard/venv/bin"
ExecStart=/home/ubuntu/your-repo/streamlit_dashboard/venv/bin/streamlit run streamlit_app.py --server.port=8501 --server.address=0.0.0.0
Restart=always

[Install]
WantedBy=multi-user.target
```

3. **Enable and start service:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable streamlit-dashboard
sudo systemctl start streamlit-dashboard
sudo systemctl status streamlit-dashboard
```

4. **Access dashboard:**
   - Open `http://your-ec2-ip:8501` in your browser

---

## 🔒 Security Best Practices

### 1. Secrets Management

- ✅ **Never commit secrets to Git**
- ✅ Use `.streamlit/secrets.toml` (added to `.gitignore`)
- ✅ Use environment variables in production
- ✅ Rotate credentials regularly

### 2. Redshift Security

- ✅ Use VPC security groups to restrict access
- ✅ Enable SSL/TLS for connections
- ✅ Use IAM authentication when possible
- ✅ Grant minimal required permissions to database user

### 3. Application Security

- ✅ Add authentication (Streamlit supports OAuth, SAML)
- ✅ Use HTTPS in production (reverse proxy with nginx)
- ✅ Implement rate limiting
- ✅ Monitor access logs

---

## 🔧 Configuration Options

### Streamlit Configuration

Create `.streamlit/config.toml`:

```toml
[server]
port = 8501
enableCORS = false
enableXsrfProtection = true

[browser]
gatherUsageStats = false

[theme]
primaryColor = "#1f77b4"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F0F2F6"
textColor = "#262730"
font = "sans serif"
```

### Environment Variables

For production deployments, you can use environment variables instead of secrets.toml:

```python
# In streamlit_utils.py, modify handle_redshift_connection:
import os

conn = psycopg2.connect(
    host=os.getenv("REDSHIFT_HOST", st.secrets["redshift"]["host"]),
    port=os.getenv("REDSHIFT_PORT", st.secrets["redshift"]["port"]),
    user=os.getenv("REDSHIFT_USER", st.secrets["redshift"]["user"]),
    password=os.getenv("REDSHIFT_PASSWORD", st.secrets["redshift"]["password"]),
    database=os.getenv("REDSHIFT_DATABASE", st.secrets["redshift"]["database"])
)
```

---

## 🔍 Monitoring & Troubleshooting

### Check Logs

**Streamlit Cloud:**
- View logs in the Streamlit Cloud dashboard
- Check "Manage app" → "Logs"

**Local/EC2:**
```bash
# View systemd logs
sudo journalctl -u streamlit-dashboard -f

# Check Streamlit logs
tail -f ~/.streamlit/logs/streamlit.log
```

### Common Issues

#### Issue 1: Connection Timeout

**Symptom:** "Unable to connect to the database"

**Solutions:**
- Verify Redshift cluster is running
- Check security group allows inbound from your IP
- Verify VPC and subnet configuration
- Confirm credentials are correct

#### Issue 2: Module Not Found

**Symptom:** `ModuleNotFoundError: No module named 'X'`

**Solution:**
```bash
pip install -r requirements.txt --upgrade
```

#### Issue 3: Slow Performance

**Symptom:** Dashboard takes too long to load

**Solutions:**
- Increase cache TTL in `@st.cache_data(ttl=600)`
- Optimize SQL queries with indexes
- Use query result pagination
- Upgrade Redshift cluster size

#### Issue 4: Memory Issues

**Symptom:** Dashboard crashes or becomes unresponsive

**Solutions:**
- Add `maxMessageSize` in config.toml
- Limit data fetching with `LIMIT` clauses
- Implement data pagination
- Upgrade server resources

---

## 📊 Performance Optimization

### 1. Query Optimization

```python
# Add indexes on frequently queried columns
CREATE INDEX idx_engagement_date ON fact_media_engagement(engagement_date);
CREATE INDEX idx_media_id ON fact_media_engagement(media_id);
CREATE INDEX idx_visitor_country ON dim_visitor(country);
```

### 2. Caching Strategy

```python
# Cache expensive queries longer
@st.cache_data(ttl=3600)  # 1 hour for static data
def load_filter_options(_conn):
    ...

# Cache dynamic data with shorter TTL
@st.cache_data(ttl=300)  # 5 minutes for metrics
def load_key_metrics(_conn):
    ...
```

### 3. Data Pagination

For large datasets, implement pagination:

```python
# In sql_queries.py
def get_top_videos(conn, limit=10, offset=0):
    query = f"""
    SELECT * FROM ...
    ORDER BY total_plays DESC
    LIMIT {limit} OFFSET {offset}
    """
```

---

## 🌐 Production Checklist

Before going live:

- [ ] Test all dashboard sections with production data
- [ ] Verify Redshift connection with production credentials
- [ ] Configure SSL/TLS for database connection
- [ ] Set up authentication (if required)
- [ ] Add monitoring and alerting
- [ ] Configure HTTPS (use reverse proxy)
- [ ] Test on different browsers and screen sizes
- [ ] Set up automated backups for Redshift
- [ ] Document access procedures for team
- [ ] Configure custom domain (optional)

---

## 🆘 Support

For issues:
1. Check [Streamlit Community Forum](https://discuss.streamlit.io/)
2. Review [AWS Redshift Documentation](https://docs.aws.amazon.com/redshift/)
3. Open an issue on GitHub

---

**Last Updated:** December 2024
**Dashboard Version:** 1.0.0
