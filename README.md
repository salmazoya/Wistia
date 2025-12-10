# 🎬 Wistia Video Analytics Pipeline

**Production-grade end-to-end data pipeline for Wistia video analytics with automated ingestion, transformation, and interactive dashboard.**

---

## 🚀 Quick Start

```bash
# 1. Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp config/config_secrets_template.env .env
# Edit .env with your credentials

# 2. Ingest data from Wistia API
python -m src.ingestion.ingest_media_stats

# 3. Transform data with PySpark
python -m src.transformation.spark_jobs

# 4. Run dashboard
cd streamlit_dashboard
streamlit run streamlit_app.py
```

**📖 [Complete Setup Guide →](GETTING_STARTED.md)**

---

## 📋 What's Inside

### 1. **Data Ingestion Pipeline**
- Fetch video stats from Wistia API
- Upload raw JSON to S3 with date partitioning
- Automated daily runs via GitHub Actions

### 2. **Data Transformation**
- PySpark jobs transform raw JSON → dimensional model
- AWS Lambda serverless execution
- Creates `dim_media`, `dim_visitor`, `fact_media_engagement`

### 3. **Interactive Dashboard**
- Production Streamlit dashboard with authentication
- Real-time analytics and visualizations
- Docker deployment with HTTPS/SSL
- AWS Redshift data warehouse

---

## 🏗️ Architecture

```
┌─────────────┐
│ Wistia API  │
└──────┬──────┘
       │ Daily
       ▼
┌─────────────────┐     ┌──────────────────┐
│  S3: Raw JSON   │────▶│ Lambda + PySpark │
│ wistia-raw/     │     │  Transformation  │
└─────────────────┘     └────────┬─────────┘
                                 │ Weekly
                                 ▼
┌─────────────────┐     ┌──────────────────┐
│ S3: Parquet     │────▶│ AWS Redshift DW  │
│ wistia-trans... │     │  Star Schema     │
└─────────────────┘     └────────┬─────────┘
                                 │
                                 ▼
                        ┌──────────────────┐
                        │ Streamlit Dash   │
                        │ Docker + HTTPS   │
                        └──────────────────┘
```

---

## 📁 Project Structure

```
Wistia/
├── 📄 GETTING_STARTED.md          ⭐ START HERE - Complete setup guide
├── 📄 requirements.txt             Main dependencies (ingestion + transformation)
├── 📄 .env                         Environment variables (create from template)
│
├── 📂 src/                         Source code
│   ├── ingestion/
│   │   ├── wistia_api.py          Wistia API client
│   │   └── ingest_media_stats.py  Data ingestion script
│   └── transformation/
│       └── spark_jobs.py          PySpark transformations
│
├── 📂 streamlit_dashboard/        ⭐ Streamlit Dashboard
│   ├── 📄 README_DOCKER.md        Quick start for Docker deployment
│   ├── 📄 DOCKER_DEPLOYMENT.md    Complete deployment guide
│   ├── streamlit_app.py           Main dashboard app
│   ├── streamlit_auth.py          Authentication system
│   ├── sql_queries.py             Database queries
│   ├── streamlit_utils.py         Utility functions
│   ├── requirements.txt           Dashboard dependencies
│   ├── Dockerfile                 Dashboard container
│   ├── nginx.Dockerfile           Reverse proxy
│   ├── docker-compose.yml         Multi-service orchestration
│   └── setup_ssl.sh               SSL certificate automation
│
├── 📂 lambda/                     ⭐ AWS Lambda
│   ├── lambda_transformation.py   Lambda handler
│   └── requirements-lambda.txt    Lambda dependencies
│
├── 📂 sql/
│   ├── ddl_schema.sql             Database schema (dim + fact tables)
│   └── queries_reporting.sql     15+ analytics queries
│
├── 📂 scripts/
│   ├── build-lambda-layer.sh      Build Lambda layer
│   ├── deploy-lambda.sh           Deploy Lambda function
│   └── run_tests.sh               Run test suite
│
├── 📂 tests/                      50+ tests
│   ├── unit/                      Unit tests
│   ├── integration/               Integration tests
│   └── fixtures/                  Test data
│
├── 📂 .github/workflows/          CI/CD automation
│   ├── daily_ingest.yml           Daily data ingestion
│   ├── weekly_transform.yml       Weekly transformation
│   └── docker-deploy.yml          Dashboard deployment
│
└── 📂 docs/                       Documentation
    ├── 00_PROJECT_GUIDE.md        Master guide
    ├── ARCHITECTURE.md            Design decisions
    └── lambda/                    Lambda documentation
```

---

## 🎯 Use Cases

| Component | Local Dev | Production |
|-----------|-----------|------------|
| **Ingestion** | `python -m src.ingestion.ingest_media_stats` | GitHub Actions (daily) |
| **Transformation** | `python -m src.transformation.spark_jobs` | AWS Lambda (weekly) |
| **Dashboard** | `streamlit run streamlit_app.py` | Docker + EC2 + HTTPS |

---

## ✨ Features

### Data Pipeline
✅ Incremental data ingestion with checkpoints
✅ S3 data lake with date partitioning
✅ PySpark dimensional modeling (star schema)
✅ Automated testing (50+ tests, 75% coverage)
✅ Error handling and retry logic
✅ CloudWatch monitoring

### Dashboard
✅ **Authentication** - Argon2 password hashing, multi-user support
✅ **HTTPS/SSL** - Let's Encrypt certificates, auto-renewal
✅ **Docker** - Production deployment with nginx reverse proxy
✅ **Interactive** - 6 analytics sections with filters
✅ **Real-time** - 5-minute data caching
✅ **Responsive** - Mobile-friendly design

### DevOps
✅ GitHub Actions CI/CD
✅ Automated deployments
✅ Health checks and monitoring
✅ Slack/email notifications
✅ Rollback capability

---

## 📊 Dashboard Sections

1. **Key Performance Indicators** - Videos, viewers, plays, watch time
2. **Top Videos by Engagement** - Rankings with interactive charts
3. **Geographic Distribution** - Viewers by country/state
4. **Engagement Trends** - Daily plays and viewer trends
5. **Video Performance Comparison** - Scatter plots and metrics
6. **Watch Completion Analysis** - Retention distribution
7. **Channel Performance** - Aggregate channel metrics

---

## 🔧 Technologies

- **Languages**: Python 3.9+
- **Data Processing**: PySpark, Pandas, NumPy
- **Storage**: AWS S3, Redshift
- **Compute**: AWS Lambda, EC2
- **Visualization**: Streamlit, Plotly
- **Infrastructure**: Docker, Docker Compose, Nginx
- **CI/CD**: GitHub Actions
- **Testing**: Pytest, Moto
- **Security**: Streamlit Authenticator, Let's Encrypt

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| **[GETTING_STARTED.md](GETTING_STARTED.md)** | ⭐ Complete setup guide - READ FIRST |
| [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) | Detailed folder organization |
| [streamlit_dashboard/README_DOCKER.md](streamlit_dashboard/README_DOCKER.md) | Docker quick start |
| [streamlit_dashboard/DOCKER_DEPLOYMENT.md](streamlit_dashboard/DOCKER_DEPLOYMENT.md) | Full deployment guide |
| [docs/lambda/QUICK_START_LAMBDA.md](docs/lambda/QUICK_START_LAMBDA.md) | Lambda deployment |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Architecture decisions |
| [docs/TESTING.md](docs/TESTING.md) | Testing guide |

---

## 🚦 Getting Started (TL;DR)

### Prerequisites
- Python 3.9+
- Docker Desktop
- AWS Account (S3, Redshift, Lambda)
- Wistia API token

### 3-Step Setup

```bash
# 1. Install dependencies
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Configure credentials
cp config/config_secrets_template.env .env
nano .env  # Add your API keys and credentials

# 3. Run the pipeline
python -m src.ingestion.ingest_media_stats      # Fetch data
python -m src.transformation.spark_jobs         # Transform data
cd streamlit_dashboard && streamlit run streamlit_app.py  # View dashboard
```

**📖 [Full Instructions →](GETTING_STARTED.md)**

---

## 🐳 Docker Deployment

```bash
cd streamlit_dashboard

# Quick local test
docker-compose up -d
# Access: https://localhost

# Production deployment
SSL_DOMAIN=analytics.your-domain.com \
SSL_EMAIL=admin@your-domain.com \
./setup_ssl.sh

docker-compose up -d
# Access: https://analytics.your-domain.com
```

**📖 [Docker Guide →](streamlit_dashboard/README_DOCKER.md)**

---

## 🧪 Running Tests

```bash
# All tests
./scripts/run_tests.sh

# Unit tests only
pytest tests/unit/ -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

---

## 📈 Data Model

### Star Schema

**Dimensions:**
- `dim_media` - Video metadata (title, channel, created_at)
- `dim_visitor` - Visitor geography (country, state)

**Facts:**
- `fact_media_engagement` - Engagement metrics (plays, watch_percent, watch_time)

**Query Examples:** See [sql/queries_reporting.sql](sql/queries_reporting.sql)

---

## 🔐 Security Features

- ✅ Argon2 password hashing (strongest algorithm)
- ✅ Session-based authentication with encrypted cookies
- ✅ HTTPS/TLS 1.2+ with Let's Encrypt certificates
- ✅ Security headers (HSTS, X-Frame-Options, CSP)
- ✅ Environment variable secrets (never in code)
- ✅ Redshift VPC security groups
- ✅ IAM role-based AWS access

---

## 📞 Support

- **Setup Issues**: See [GETTING_STARTED.md](GETTING_STARTED.md) troubleshooting section
- **Dashboard Deployment**: See [streamlit_dashboard/DOCKER_DEPLOYMENT.md](streamlit_dashboard/DOCKER_DEPLOYMENT.md)
- **Lambda Issues**: See [docs/lambda/AWS_LAMBDA_SETUP.md](docs/lambda/AWS_LAMBDA_SETUP.md)
- **General Questions**: Check [docs/00_PROJECT_GUIDE.md](docs/00_PROJECT_GUIDE.md)

---

## 📝 License

This project is for educational and demonstration purposes.

---

## 🙏 Acknowledgments

Built with:
- [Streamlit](https://streamlit.io/) - Dashboard framework
- [PySpark](https://spark.apache.org/) - Data processing
- [AWS](https://aws.amazon.com/) - Cloud infrastructure
- [Docker](https://www.docker.com/) - Containerization
- [Let's Encrypt](https://letsencrypt.org/) - Free SSL certificates

---

**Ready to get started? → [GETTING_STARTED.md](GETTING_STARTED.md)**

**Questions? Check the [docs/](docs/) folder for detailed guides.**

---

**Project Status**: ✅ Production Ready
**Version**: 1.0.0
**Last Updated**: December 2024
**Total Files**: 50+ organized files
**Lines of Code**: ~8,000 lines
**Test Coverage**: 75%+
