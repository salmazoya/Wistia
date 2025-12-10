# Wistia Analytics Pipeline - Project Structure

## 📁 Directory Organization

```
Wistia/
├── .github/
│   └── workflows/
│       ├── daily_ingest.yml              # Daily API ingestion workflow
│       ├── weekly_transform.yml          # Weekly transformation workflow
│       ├── run-tests.yml                 # Automated testing
│       └── deploy-lambda.yml             # Lambda deployment automation
│
├── config/
│   └── config_secrets_template.env       # Environment variables template
│
├── docs/
│   ├── 00_PROJECT_GUIDE.md              # Master project guide
│   ├── ARCHITECTURE.md                   # Architecture decisions
│   ├── DELIVERABLES_SUMMARY.md          # Project deliverables
│   ├── README.md                         # Project overview
│   ├── README_FIRST.txt                  # Quick start guide
│   ├── SETUP_INSTRUCTIONS.md            # Setup instructions
│   ├── TESTING.md                        # Testing guide
│   └── lambda/
│       ├── AWS_LAMBDA_SETUP.md          # Lambda setup guide
│       ├── LAMBDA_REFACTOR_SUMMARY.md   # Lambda refactoring summary
│       └── QUICK_START_LAMBDA.md        # Lambda quick start
│
├── lambda/
│   ├── lambda_transformation.py          # Lambda handler function
│   └── requirements-lambda.txt           # Lambda dependencies
│
├── scripts/
│   ├── build-lambda-layer.sh            # Build Lambda layer
│   ├── deploy-lambda.sh                 # Deploy Lambda function
│   └── run_tests.sh                     # Run test suite
│
├── sql/
│   ├── ddl_schema.sql                   # Database schema (dim + fact tables)
│   └── queries_reporting.sql            # 15+ pre-built reporting queries
│
├── src/
│   ├── ingestion/
│   │   ├── wistia_api.py                # Wistia API client
│   │   └── ingest_media_stats.py       # Media ingestion logic
│   └── transformation/
│       └── spark_jobs.py                # PySpark transformations (S3-enabled)
│
├── tests/
│   ├── conftest.py                      # Pytest fixtures
│   ├── unit/
│   │   ├── test_wistia_api.py          # API client tests
│   │   ├── test_ingestion.py           # Ingestion tests
│   │   └── test_transformations.py     # PySpark tests
│   ├── integration/
│   │   └── test_pipeline.py            # End-to-end tests
│   └── fixtures/
│       ├── sample_media_data.json       # Test media data
│       └── sample_visitor_data.json     # Test visitor data
│
├── docker-compose.yml                    # Local dev environment (PostgreSQL, pgAdmin)
├── pytest.ini                           # Pytest configuration
├── requirements.txt                     # Python dependencies
├── .gitignore                          # Git ignore rules
└── PROJECT_STRUCTURE.md                # This file
```

---

## 📂 Directory Purposes

### `.github/workflows/`
**Purpose:** CI/CD automation with GitHub Actions

- **daily_ingest.yml**: Runs daily at 2 AM UTC to fetch data from Wistia API
- **weekly_transform.yml**: Runs weekly (Monday 6 AM UTC) to transform data
- **run-tests.yml**: Runs tests on every push and PR
- **deploy-lambda.yml**: Deploys Lambda function when transformation code changes

### `config/`
**Purpose:** Configuration templates and environment variables

- **config_secrets_template.env**: Template for `.env` file with all required variables
  - Copy to `.env` and fill in your actual values
  - Never commit `.env` to Git!

### `docs/`
**Purpose:** All project documentation

#### Main Documentation
- **00_PROJECT_GUIDE.md**: Start here! Complete project overview
- **README.md**: Architecture diagram and quick start
- **SETUP_INSTRUCTIONS.md**: Step-by-step setup guide
- **ARCHITECTURE.md**: Design decisions and rationale
- **TESTING.md**: Testing guide and best practices

#### Lambda Documentation (`docs/lambda/`)
- **QUICK_START_LAMBDA.md**: 5-minute Lambda deployment guide
- **AWS_LAMBDA_SETUP.md**: Comprehensive Lambda setup instructions
- **LAMBDA_REFACTOR_SUMMARY.md**: Lambda refactoring overview

### `lambda/`
**Purpose:** AWS Lambda transformation function

- **lambda_transformation.py**: Lambda handler that runs PySpark transformations
  - Reads from: `s3://wistia-raw/`
  - Writes to: `s3://wistia-transformed/`
  - Triggered weekly by EventBridge

- **requirements-lambda.txt**: Minimal dependencies for Lambda layer
  - PySpark 3.3.2
  - boto3, pandas, numpy
  - Optimized to stay under 250 MB limit

### `scripts/`
**Purpose:** Executable scripts for deployment and testing

- **build-lambda-layer.sh**: Builds Lambda layer with PySpark
  - Uses Docker for Linux compatibility
  - Downloads Hadoop AWS JARs for S3 support
  - Creates `pyspark-layer.zip`

- **deploy-lambda.sh**: Deploys or updates Lambda function
  - Packages code + attaches layer
  - Configures environment variables
  - Optional testing

- **run_tests.sh**: Runs test suite with various options
  - Unit tests, integration tests, coverage reports

### `sql/`
**Purpose:** Database schemas and reporting queries

- **ddl_schema.sql**: Data warehouse schema
  - `dim_media`: Video metadata dimension
  - `dim_visitor`: Visitor geography dimension
  - `fact_media_engagement`: Engagement metrics fact table

- **queries_reporting.sql**: 15+ pre-built analytics queries
  - Daily engagement summary
  - Top videos by engagement
  - Geographic distribution
  - And more...

### `src/`
**Purpose:** Python source code

#### `src/ingestion/`
API data ingestion scripts

- **wistia_api.py**: Wistia API client
  - Bearer token authentication
  - Automatic pagination
  - Rate limiting & retry logic
  - Error handling

- **ingest_media_stats.py**: Media stats ingestion
  - Incremental fetching (checkpoints)
  - S3 upload with date partitioning
  - Deduplication

#### `src/transformation/`
Data transformation with PySpark

- **spark_jobs.py**: PySpark transformations
  - **S3-enabled**: Reads/writes via `s3a://`
  - Creates dimensional tables
  - Data quality validation
  - Works locally or in Lambda

### `tests/`
**Purpose:** Test suite (50+ tests)

- **conftest.py**: Shared pytest fixtures
- **unit/**: Unit tests (isolated components)
- **integration/**: Integration tests (component interactions)
- **fixtures/**: Sample test data

---

## 🚀 Quick Reference

### Local Development
```bash
# Setup
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp config/config_secrets_template.env .env
# Edit .env with your credentials

# Start local database
docker-compose up -d

# Run ingestion
python -m src.ingestion.ingest_media_stats

# Run tests
./scripts/run_tests.sh
```

### Lambda Deployment
```bash
# Build layer
./scripts/build-lambda-layer.sh

# Deploy function
./scripts/deploy-lambda.sh create

# Or use GitHub Actions (push to main branch)
git push origin main
```

### Testing
```bash
# All tests
./scripts/run_tests.sh

# Unit tests only
./scripts/run_tests.sh unit

# With coverage
./scripts/run_tests.sh coverage
```

---

## 📊 Data Flow

### Ingestion (Daily)
```
Wistia API → Python Script → s3://wistia-raw/raw/
                                └── media/year=YYYY/month=MM/day=DD/*.json
                                └── visitor/year=YYYY/month=MM/day=DD/*.json
```

### Transformation (Weekly - Lambda)
```
s3://wistia-raw/ → Lambda + PySpark → s3://wistia-transformed/
                                        └── transformed/
                                            ├── dim_media/*.parquet
                                            ├── dim_visitor/*.parquet
                                            └── fact_media_engagement/*.parquet
```

---

## 🔧 Configuration Files

| File | Purpose |
|------|---------|
| `.env` | Local environment variables (not in Git) |
| `config/config_secrets_template.env` | Template for `.env` |
| `docker-compose.yml` | Local dev stack (PostgreSQL, pgAdmin) |
| `pytest.ini` | Pytest configuration |
| `requirements.txt` | Main Python dependencies |
| `lambda/requirements-lambda.txt` | Lambda-specific dependencies |

---

## 📝 Important Files to Review

### First Time Setup
1. [docs/README_FIRST.txt](docs/README_FIRST.txt) - 5-minute overview
2. [docs/00_PROJECT_GUIDE.md](docs/00_PROJECT_GUIDE.md) - Master guide
3. [docs/SETUP_INSTRUCTIONS.md](docs/SETUP_INSTRUCTIONS.md) - Setup steps

### Lambda Deployment
1. [docs/lambda/QUICK_START_LAMBDA.md](docs/lambda/QUICK_START_LAMBDA.md) - Quick start
2. [docs/lambda/AWS_LAMBDA_SETUP.md](docs/lambda/AWS_LAMBDA_SETUP.md) - Full guide

### Testing
1. [docs/TESTING.md](docs/TESTING.md) - Testing guide
2. [tests/README.md](tests/README.md) - Test suite documentation

---

## 🎯 Key Features

✅ **Organized Structure**: Clear separation of concerns
✅ **Comprehensive Docs**: 10+ markdown files covering everything
✅ **Automated Testing**: 50+ tests with CI/CD
✅ **Lambda Support**: Serverless transformation with PySpark
✅ **Local Development**: Docker Compose for PostgreSQL
✅ **Production Ready**: Error handling, logging, monitoring

---

## 📚 Next Steps

1. **Local Setup**: Follow [docs/SETUP_INSTRUCTIONS.md](docs/SETUP_INSTRUCTIONS.md)
2. **Lambda Deploy**: Follow [docs/lambda/QUICK_START_LAMBDA.md](docs/lambda/QUICK_START_LAMBDA.md)
3. **Run Tests**: `./scripts/run_tests.sh`
4. **Customize**: Modify transformations in `src/transformation/spark_jobs.py`

---

**Last Updated**: December 2024
**Total Files**: 40+ files organized across 10 directories
**Lines of Code**: ~6,000 lines (Python + SQL + YAML + Shell)
**Test Coverage**: 75%+ target
