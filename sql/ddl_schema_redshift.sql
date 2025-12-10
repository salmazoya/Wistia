-- ============================================================
-- Wistia Video Analytics Data Warehouse
-- Dimensional Model (Star Schema) - REDSHIFT VERSION
-- ============================================================

-- Drop existing tables if they exist
DROP TABLE IF EXISTS fact_media_engagement CASCADE;
DROP TABLE IF EXISTS dim_visitor CASCADE;
DROP TABLE IF EXISTS dim_media CASCADE;
DROP TABLE IF EXISTS etl_pipeline_log CASCADE;
DROP TABLE IF EXISTS data_quality_metrics CASCADE;

-- ============================================================
-- 1. DIMENSION: dim_media
-- ============================================================
CREATE TABLE dim_media (
    media_id VARCHAR(50) PRIMARY KEY,
    title VARCHAR(500),
    url VARCHAR(2000),
    channel VARCHAR(100),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    dw_load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
DISTSTYLE KEY
DISTKEY(media_id)
SORTKEY(created_at);

-- ============================================================
-- 2. DIMENSION: dim_visitor
-- ============================================================
CREATE TABLE dim_visitor (
    visitor_id VARCHAR(64) PRIMARY KEY,
    ip_address_hashed VARCHAR(64),
    country VARCHAR(100),
    state VARCHAR(100),
    city VARCHAR(100),
    first_seen TIMESTAMP,
    last_seen TIMESTAMP,
    dw_load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
DISTSTYLE KEY
DISTKEY(visitor_id)
SORTKEY(last_seen);

-- ============================================================
-- 3. FACT TABLE: fact_media_engagement
-- ============================================================
CREATE TABLE fact_media_engagement (
    engagement_id VARCHAR(64) PRIMARY KEY,
    media_id VARCHAR(50) NOT NULL,
    visitor_id VARCHAR(64) NOT NULL,
    engagement_date DATE NOT NULL,
    play_count INTEGER DEFAULT 0,
    play_rate DECIMAL(5, 2),
    total_watch_time_seconds INTEGER DEFAULT 0,
    watched_percent DECIMAL(5, 2),
    dw_load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (media_id) REFERENCES dim_media(media_id),
    FOREIGN KEY (visitor_id) REFERENCES dim_visitor(visitor_id),
    UNIQUE (media_id, visitor_id, engagement_date)
)
DISTSTYLE KEY
DISTKEY(media_id)
SORTKEY(engagement_date, media_id);

-- ============================================================
-- 4. SUPPORTING TABLES
-- ============================================================

CREATE TABLE etl_pipeline_log (
    pipeline_run_id VARCHAR(64) PRIMARY KEY,
    pipeline_name VARCHAR(255),
    run_date TIMESTAMP,
    status VARCHAR(50),
    records_processed INTEGER,
    records_loaded INTEGER,
    error_message VARCHAR(MAX),
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
DISTSTYLE ALL
SORTKEY(run_date);

CREATE TABLE data_quality_metrics (
    metric_id VARCHAR(64) PRIMARY KEY,
    check_name VARCHAR(255),
    table_name VARCHAR(100),
    check_date DATE,
    metric_value DECIMAL(10, 2),
    metric_type VARCHAR(50),
    threshold_value DECIMAL(10, 2),
    passed BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
DISTSTYLE ALL
SORTKEY(check_date, table_name);

-- ============================================================
-- End of DDL Script
-- ============================================================
