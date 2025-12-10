# Wistia Analytics Pipeline - Architecture Decision Document

## Overview

This document outlines the technical architecture decisions, design patterns, and tradeoffs made for the Wistia Video Analytics pipeline.

---

## 1. Architecture Overview

### High-Level Design Pattern: ELT (Extract, Load, Transform)

```
Wistia API → Raw Storage (S3) → Transformation (PySpark) → Data Warehouse (PostgreSQL/Redshift)
```

**Why ELT instead of ETL?**
- ✅ **Faster Ingestion**: Load raw data immediately without transformation delays
- ✅ **Data Preservation**: Keep original API responses for audit trails
- ✅ **Flexibility**: Can re-process data with different transformation logic
- ✅ **Scalability**: Leverage cloud storage for fault tolerance
- ❌ **Trade-off**: Requires more storage initially

---

## 2. Technology Stack Decisions

### API Ingestion Layer

**Choice: Python with `requests` library**

Alternatives Considered:
| Technology | Pros | Cons | Decision |
|-----------|------|------|----------|
| Python + requests | Simple, lightweight, synchronous | Sequential processing | ✅ CHOSEN |
| asyncio + aiohttp | Concurrent requests | Higher complexity | Not for this scope |
| Apache Airflow | Full orchestration, monitoring | Operational overhead | Deferred to v2 |
| AWS Lambda | Serverless, pay-per-use | Cold start latency | Deferred to v2 |

**Decision Rationale**:
- Wistia API calls are I/O bound but not high volume for this project
- Simple Python requests library is maintainable and debuggable
- Error handling and retry logic implemented in-code
- GitHub Actions provides sufficient orchestration for current needs

### Data Storage Layer

**Choice: AWS S3 for raw data, PostgreSQL/Redshift for transformed**

Alternatives Considered:
| Storage | Pros | Cons | Decision |
|---------|------|------|----------|
| S3 (Raw) | Durable, scalable, cheap | Need staging area | ✅ CHOSEN (Raw) |
| PostgreSQL | Full ACID, simple setup | Limited scalability | ✅ CHOSEN (Dev) |
| Redshift | SQL, petabyte scale, analytics | Cost, setup complexity | ✅ CHOSEN (Prod) |
| Snowflake | Cloud-native, auto-scaling | Higher cost | Alternative |
| BigQuery | Serverless, fast queries | Google-specific | Alternative |

**Decision Rationale**:
- **S3 for Raw**: Industry standard for data lakes, cost-effective, audit trail preservation
- **PostgreSQL for Dev**: Easy local setup with Docker, no AWS dependency
- **Redshift for Prod**: Native AWS integration, excellent SQL compatibility, proven at scale

### Transformation Engine

**Choice: PySpark for large-scale batch transformation**

Alternatives Considered:
| Technology | Pros | Cons | Decision |
|-----------|------|------|----------|
| PySpark | Distributed, scalable, SQL support | Setup complexity | ✅ CHOSEN |
| Pandas + Python | Simple, fast for small datasets | Not distributed | For single-machine |
| dbt + SQL | Best practices, version control | Constraint: No dbt allowed | NOT CHOSEN |
| Spark SQL | Native SQL, optimized | Requires infrastructure | Alternative |

**Decision Rationale**:
- PySpark enables scaling from development (local[*]) to production (cluster mode)
- Flexible for complex transformations beyond SQL
- Can fall back to Pandas for single-machine processing if needed
- Meets project constraint of using PySpark for transformation

### Orchestration & CI/CD

**Choice: GitHub Actions for scheduling and deployment**

Alternatives Considered:
| Technology | Pros | Cons | Decision |
|-----------|------|------|----------|
| GitHub Actions | Native GitHub, free, simple | Limited features | ✅ CHOSEN |
| Cron + Scripts | Simple, low-overhead | No monitoring | Manual only |
| Jenkins | Full-featured CI/CD | Operational overhead | Enterprise need |
| Apache Airflow | Task scheduling, DAGs | Overkill for current scope | Deferred to v2 |

**Decision Rationale**:
- Project constraint: GitHub for version control and CI/CD
- Sufficient for current scheduling needs (daily, weekly)
- Native GitHub integration simplifies secret management
- Can upgrade to Airflow if requirements increase

---

## 3. Data Model Design

### Dimensional Modeling (Star Schema)

**Chosen Pattern: Fact-Dimension Model**

```
                    dim_media
                        |
                        |
    fact_media_engagement
                        |
                        |
                    dim_visitor
```

**Why Star Schema?**
- ✅ Easy to understand and query
- ✅ Fast query performance with denormalization
- ✅ Supports incremental loads efficiently
- ✅ Industry-standard for analytics

### Grain Definition

**Fact Table Grain**: (media_id, visitor_id, engagement_date)
- Captures engagement metrics per visitor-video-day
- Enables trending analysis
- Avoids double-counting

### Surrogate Keys

**visitor_id**: MD5 hash of (IP + media_id)
**engagement_id**: MD5 hash of (media_id + IP hash + timestamp)
**media_id**: Native Wistia identifier

**Why Hashing?**
- ✅ Privacy protection (IP address anonymization)
- ✅ Deterministic key generation
- ✅ Handles schema changes gracefully
- ✅ Enables deduplication

---

## 4. Data Pipeline Design

### Incremental Ingestion Strategy

**Pattern: Checkpoint-based incremental loads**

```
    API Call
       |
       ├─→ Read Last Checkpoint (when did we last ingest?)
       |
       ├─→ Fetch Records Since Checkpoint
       |
       ├─→ Save Raw Data to S3
       |
       └─→ Update Checkpoint
```

**Advantages**:
- ✅ Avoids re-processing all historical data
- ✅ Handles late-arriving data
- ✅ Resilient to failures (can retry from checkpoint)
- ✅ Cost-effective API usage

**Implementation**:
- Checkpoint files stored locally (development) or S3 (production)
- Format: JSON with timestamp and record count
- Automatic cleanup of old raw files (configurable retention)

### Error Handling & Retry Strategy

**Pattern: Exponential Backoff**

```python
wait_time = (2 ** attempt) + random_jitter
# Attempt 0: ~1 second
# Attempt 1: ~3 seconds
# Attempt 2: ~7 seconds
```

**Retry Scenarios**:
- ✅ **429 (Rate Limited)**: Use Retry-After header
- ✅ **5xx (Server Errors)**: Exponential backoff up to 3 attempts
- ✅ **Timeout**: Exponential backoff up to 3 attempts
- ✅ **Connection Error**: Exponential backoff up to 3 attempts
- ❌ **401 (Unauthorized)**: Fail immediately (not retryable)
- ❌ **404 (Not Found)**: Fail immediately (not retryable)

---

## 5. Security Architecture

### Credential Management

**Pattern: Secrets in Environment Variables + GitHub Secrets**

```
GitHub Secrets → GitHub Actions → Environment Variables → Application
```

**Implementation**:
- Never commit `.env` files
- Use GitHub Secrets Manager for CI/CD
- Local development uses `.env` file (not committed)
- Production uses IAM roles (no access keys stored)

### Data Protection

**In Transit**:
- ✅ All API calls use HTTPS
- ✅ S3 bucket configured for encryption at rest
- ✅ Database connections use SSL/TLS

**At Rest**:
- ✅ S3: AES-256 encryption by default
- ✅ RDS/Redshift: Encryption enabled
- ✅ IP addresses hashed in dim_visitor

**Access Control**:
- ✅ S3 bucket: Block all public access
- ✅ Database: IAM authentication + role-based access
- ✅ GitHub: Branch protection rules, code review required

---

## 6. Scalability Decisions

### Partitioning Strategy

**S3 Raw Data**:
```
s3://bucket/raw/media/year=2024/month=12/day=06/media_id/data.json
```

**Benefits**:
- ✅ Enables partition pruning
- ✅ Efficient data discovery
- ✅ Cost optimization (query only needed partitions)
- ✅ Easy lifecycle policies (archive old data)

### Data Volume Estimates

**Current Project**:
- 2 media IDs
- ~1000 visitor records per media per day
- ~100 bytes per record
- **Daily Volume**: ~200 KB
- **Monthly Volume**: ~6 MB
- **Annual Volume**: ~72 MB

**Scaling Assumptions**:
- Can grow to 100 media IDs: ~3.6 GB/year (still PostgreSQL friendly)
- Can grow to 1000 media IDs: ~36 GB/year (Redshift needed)
- Current design supports both scales without changes

### Batch vs. Real-Time

**Chosen: Batch Processing (Daily + Weekly)**

| Approach | Use Case | Decision |
|----------|----------|----------|
| Batch Daily | Historical analysis, trends | ✅ CHOSEN |
| Batch Weekly | Comprehensive reports | ✅ CHOSEN |
| Real-Time | Live dashboards | Future enhancement |

**Rationale**:
- ✅ Wistia data has acceptable latency (hours to days)
- ✅ Batch reduces API costs (fewer calls)
- ✅ Batch simplifies error handling and recovery
- ✅ Batch infrastructure is simpler to maintain

---

## 7. Testing Strategy

### Test Pyramid

```
        🔻
       Acceptance
      E2E (API→DWH)
         /\
        /  \
       /    \
   Integration
   (Storage tests)
       /\
      /  \
     /    \
   Unit
   (Function tests)
```

### Test Coverage

- **Unit Tests**: 80%+ coverage on core logic
- **Integration Tests**: API→S3, S3→DWH flows
- **E2E Tests**: Full pipeline in staging environment
- **Data Quality**: Row counts, null checks, referential integrity

### Testing Implementation

```bash
# Unit tests
pytest tests/unit/ -v --cov=src

# Integration tests (requires Docker database)
docker-compose up -d
pytest tests/integration/ -v

# E2E tests (requires AWS/live database)
pytest tests/e2e/ -v --fixtures=live
```

---

## 8. Monitoring & Observability

### Logging Strategy

**Structured Logging**: JSON format for easy parsing

```json
{
  "timestamp": "2024-12-06T10:30:45Z",
  "level": "INFO",
  "logger": "src.ingestion.wistia_api",
  "message": "API request successful",
  "media_id": "v08dlrgr7v",
  "records": 150,
  "duration_ms": 1234
}
```

### Monitoring Points

1. **API Ingestion**:
   - Request success/failure rate
   - API response times
   - Rate limit hit frequency

2. **Data Quality**:
   - Null value counts
   - Duplicate records
   - Schema validation failures

3. **Pipeline Health**:
   - Pipeline runtime
   - Record counts ingested/loaded
   - Checkpoint validity

### Alerting

**Slack Notifications** for:
- ❌ Pipeline failures
- ⚠️ Data quality issues
- ✅ Successful completions (optional)

---

## 9. Disaster Recovery & Backup

### RTO/RPO Targets

- **RTO** (Recovery Time Objective): 4 hours
- **RPO** (Recovery Point Objective): 24 hours

### Backup Strategy

**Raw Data (S3)**:
- ✅ Versioning enabled
- ✅ Cross-region replication (production)
- ✅ Lifecycle policies (archive after 1 year)

**Transformed Data (Database)**:
- ✅ Automated daily snapshots
- ✅ Point-in-time recovery enabled
- ✅ Replication to standby (Redshift only)

**Recovery Procedures**:
1. **S3 Recovery**: Use S3 versioning to restore previous version
2. **Database Recovery**: Restore from snapshot
3. **Pipeline Recovery**: Re-run failed steps using checkpoints

---

## 10. Cost Optimization

### Cost Breakdown (Monthly Estimate)

| Component | Usage | Cost |
|-----------|-------|------|
| Wistia API | Free (included) | $0 |
| S3 Storage | 500 MB stored | $0.01 |
| S3 Requests | 100K requests | $0.40 |
| GitHub Actions | 60,000 minutes free | $0 |
| PostgreSQL RDS | db.t3.micro | $9.50 |
| Data Transfer | 50 GB out | $5.00 |
| **Total** | | **~$15/month** |

### Cost Optimization Strategies

- ✅ Use S3 Intelligent-Tiering for older data
- ✅ S3 Lifecycle policies to archive historical data
- ✅ PostgreSQL for dev, Redshift reserved instances for prod
- ✅ GitHub Actions free tier (2000 min/month included)
- ✅ Data transfer optimization (keep in AWS region)

---

## 11. Future Enhancements

### Phase 2: Advanced Analytics
- Real-time dashboards with Redshift/QuickSight
- Predictive analytics for engagement
- Anomaly detection

### Phase 3: Operational Excellence
- Migrate to Apache Airflow for orchestration
- Data catalog with Glue/Hive Metastore
- Advanced monitoring with DataDog/New Relic

### Phase 4: Monetization
- Customer-facing analytics portal
- Automated alert system
- API for external consumers

---

## 12. Decision Log

| Decision | Date | Rationale | Status |
|----------|------|-----------|--------|
| Use ELT pattern | 2024-12-01 | Preserve raw data, faster ingest | ✅ APPROVED |
| Python + requests | 2024-12-01 | Simple, maintainable | ✅ APPROVED |
| PySpark for transform | 2024-12-01 | Project requirement, scalable | ✅ APPROVED |
| PostgreSQL + Redshift | 2024-12-01 | Dev simplicity, prod scalability | ✅ APPROVED |
| GitHub Actions | 2024-12-01 | Project requirement, free | ✅ APPROVED |
| Star schema design | 2024-12-02 | Analytics standard, easy to query | ✅ APPROVED |
| Checkpoint-based incremental | 2024-12-02 | Cost-efficient, fault-tolerant | ✅ APPROVED |

---

## Conclusion

This architecture provides a solid foundation that:
- ✅ Meets all project requirements
- ✅ Scales from development to production
- ✅ Emphasizes data quality and observability
- ✅ Balances simplicity with best practices
- ✅ Remains cost-effective for current and projected volumes

---

**Document Version**: 1.0  
**Last Updated**: December 2024  
**Author**: Data Engineering Team
