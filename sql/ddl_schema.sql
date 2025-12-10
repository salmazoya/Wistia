-- ============================================================
-- Wistia Video Analytics Data Warehouse
-- Dimensional Model (Star Schema)
-- ============================================================

-- Drop existing tables if they exist (use with caution in production)
-- DROP TABLE IF EXISTS fact_media_engagement CASCADE;
-- DROP TABLE IF EXISTS dim_visitor CASCADE;
-- DROP TABLE IF EXISTS dim_media CASCADE;

-- ============================================================
-- 1. DIMENSION: dim_media
-- ============================================================
-- Stores media metadata
-- PK: media_id
-- Grain: One row per unique video

CREATE TABLE dim_media (
    media_id VARCHAR(50) PRIMARY KEY,
    title VARCHAR(500),
    url VARCHAR(2000),
    channel VARCHAR(100),  -- e.g., 'Facebook', 'YouTube', 'Website'
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    dw_load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes
    INDEX idx_channel (channel),
    INDEX idx_created_at (created_at),
    INDEX idx_is_active (is_active)
);

COMMENT ON TABLE dim_media IS 'Media dimension - contains video metadata';
COMMENT ON COLUMN dim_media.media_id IS 'Unique Wistia media identifier';
COMMENT ON COLUMN dim_media.channel IS 'Distribution channel (Facebook, YouTube, etc)';
COMMENT ON COLUMN dim_media.is_active IS 'Active/archived flag for slowly changing dimensions';


-- ============================================================
-- 2. DIMENSION: dim_visitor
-- ============================================================
-- Stores visitor metadata
-- PK: visitor_id
-- Grain: One row per unique visitor
-- Privacy Note: IP addresses are hashed

CREATE TABLE dim_visitor (
    visitor_id VARCHAR(64) PRIMARY KEY,  -- MD5 hash of IP + media_id
    ip_address_hashed VARCHAR(64),       -- MD5 hash of original IP
    country VARCHAR(100),
    state VARCHAR(100),
    city VARCHAR(100),
    first_seen TIMESTAMP,
    last_seen TIMESTAMP,
    dw_load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes
    INDEX idx_country (country),
    INDEX idx_last_seen (last_seen),
    INDEX idx_ip_hash (ip_address_hashed)
);

COMMENT ON TABLE dim_visitor IS 'Visitor dimension - contains geography and anonymized IP data';
COMMENT ON COLUMN dim_visitor.visitor_id IS 'Hashed visitor identifier (MD5 of IP + media_id)';
COMMENT ON COLUMN dim_visitor.ip_address_hashed IS 'Hashed original IP address for privacy';
COMMENT ON COLUMN dim_visitor.first_seen IS 'First time this visitor engaged with content';


-- ============================================================
-- 3. FACT TABLE: fact_media_engagement
-- ============================================================
-- Stores engagement events/metrics
-- PK: engagement_id
-- FKs: media_id (dim_media), visitor_id (dim_visitor)
-- Grain: One row per visitor-media-date combination

CREATE TABLE fact_media_engagement (
    engagement_id VARCHAR(64) PRIMARY KEY,  -- Composite key hash
    media_id VARCHAR(50) NOT NULL,
    visitor_id VARCHAR(64) NOT NULL,
    engagement_date DATE NOT NULL,
    play_count INTEGER DEFAULT 0,
    play_rate DECIMAL(5, 2),               -- Percentage 0-100
    total_watch_time_seconds INTEGER DEFAULT 0,
    watched_percent DECIMAL(5, 2),         -- Percentage 0-100
    dw_load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign Keys
    CONSTRAINT fk_media FOREIGN KEY (media_id) 
        REFERENCES dim_media(media_id) ON DELETE CASCADE,
    CONSTRAINT fk_visitor FOREIGN KEY (visitor_id) 
        REFERENCES dim_visitor(visitor_id) ON DELETE CASCADE,
    
    -- Indexes
    INDEX idx_media_id (media_id),
    INDEX idx_visitor_id (visitor_id),
    INDEX idx_engagement_date (engagement_date),
    INDEX idx_media_date (media_id, engagement_date),
    INDEX idx_visitor_date (visitor_id, engagement_date),
    UNIQUE KEY unique_engagement (media_id, visitor_id, engagement_date)
);

COMMENT ON TABLE fact_media_engagement IS 'Fact table for video engagement metrics';
COMMENT ON COLUMN fact_media_engagement.engagement_id IS 'Unique engagement record identifier';
COMMENT ON COLUMN fact_media_engagement.play_count IS 'Number of times video was played by visitor';
COMMENT ON COLUMN fact_media_engagement.play_rate IS 'Percentage of visitors who played this video';
COMMENT ON COLUMN fact_media_engagement.total_watch_time_seconds IS 'Total seconds watched by visitor';
COMMENT ON COLUMN fact_media_engagement.watched_percent IS 'Percentage of video content watched';


-- ============================================================
-- 4. SUPPORTING TABLES
-- ============================================================

-- Pipeline Metadata Table
CREATE TABLE IF NOT EXISTS etl_pipeline_log (
    pipeline_run_id VARCHAR(64) PRIMARY KEY,
    pipeline_name VARCHAR(255),
    run_date TIMESTAMP,
    status VARCHAR(50),  -- 'success', 'failed', 'partial'
    records_processed INTEGER,
    records_loaded INTEGER,
    error_message TEXT,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_run_date (run_date),
    INDEX idx_status (status),
    INDEX idx_pipeline_name (pipeline_name)
);

COMMENT ON TABLE etl_pipeline_log IS 'Tracks ETL pipeline execution history';


-- Data Quality Metrics Table
CREATE TABLE IF NOT EXISTS data_quality_metrics (
    metric_id VARCHAR(64) PRIMARY KEY,
    check_name VARCHAR(255),
    table_name VARCHAR(100),
    check_date DATE,
    metric_value DECIMAL(10, 2),
    metric_type VARCHAR(50),  -- 'null_count', 'duplicate_count', 'row_count'
    threshold_value DECIMAL(10, 2),
    passed BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_table_name (table_name),
    INDEX idx_check_date (check_date),
    INDEX idx_passed (passed)
);

COMMENT ON TABLE data_quality_metrics IS 'Tracks data quality metrics over time';


-- ============================================================
-- 5. MATERIALIZED VIEWS & REPORTING TABLES
-- ============================================================

-- Daily Engagement Summary
CREATE TABLE IF NOT EXISTS vw_daily_engagement_summary AS
SELECT 
    f.engagement_date,
    d.channel,
    COUNT(DISTINCT f.media_id) as unique_videos,
    COUNT(DISTINCT f.visitor_id) as unique_visitors,
    SUM(f.play_count) as total_plays,
    AVG(f.play_rate) as avg_play_rate,
    SUM(f.total_watch_time_seconds) / 3600.0 as total_hours_watched,
    AVG(f.watched_percent) as avg_watched_percent
FROM fact_media_engagement f
JOIN dim_media d ON f.media_id = d.media_id
GROUP BY f.engagement_date, d.channel;

COMMENT ON TABLE vw_daily_engagement_summary IS 'Daily aggregated engagement metrics by channel';


-- Top Videos by Engagement
CREATE TABLE IF NOT EXISTS vw_top_videos_by_engagement AS
SELECT 
    d.media_id,
    d.title,
    d.channel,
    COUNT(DISTINCT f.visitor_id) as unique_viewers,
    SUM(f.play_count) as total_plays,
    AVG(f.play_rate) as avg_play_rate,
    SUM(f.total_watch_time_seconds) / 3600.0 as total_hours_watched,
    MAX(f.engagement_date) as last_engagement_date
FROM fact_media_engagement f
JOIN dim_media d ON f.media_id = d.media_id
GROUP BY d.media_id, d.title, d.channel
ORDER BY total_plays DESC, total_hours_watched DESC;

COMMENT ON TABLE vw_top_videos_by_engagement IS 'Top performing videos by engagement metrics';


-- Geographic Engagement Distribution
CREATE TABLE IF NOT EXISTS vw_geographic_engagement AS
SELECT 
    v.country,
    v.state,
    v.city,
    COUNT(DISTINCT v.visitor_id) as visitor_count,
    COUNT(DISTINCT f.media_id) as videos_watched,
    SUM(f.play_count) as total_plays,
    AVG(f.watched_percent) as avg_watch_percent
FROM fact_media_engagement f
JOIN dim_visitor v ON f.visitor_id = v.visitor_id
GROUP BY v.country, v.state, v.city;

COMMENT ON TABLE vw_geographic_engagement IS 'Engagement metrics by geographic location';


-- ============================================================
-- 6. GRANTS AND PERMISSIONS (PostgreSQL example)
-- ============================================================
-- Uncomment and modify for production PostgreSQL:

-- CREATE ROLE analyst_role;
-- GRANT CONNECT ON DATABASE wistia_analytics TO analyst_role;
-- GRANT USAGE ON SCHEMA public TO analyst_role;
-- GRANT SELECT ON ALL TABLES IN SCHEMA public TO analyst_role;
-- ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO analyst_role;

-- CREATE ROLE etl_role;
-- GRANT CONNECT ON DATABASE wistia_analytics TO etl_role;
-- GRANT USAGE ON SCHEMA public TO etl_role;
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO etl_role;
-- ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO etl_role;


-- ============================================================
-- 7. SAMPLE QUERIES FOR VALIDATION
-- ============================================================

-- Check data quality
-- SELECT COUNT(*) as total_records, COUNT(DISTINCT media_id) as unique_media
-- FROM fact_media_engagement;

-- Verify referential integrity
-- SELECT COUNT(*) as orphaned_records FROM fact_media_engagement
-- WHERE media_id NOT IN (SELECT media_id FROM dim_media)
-- OR visitor_id NOT IN (SELECT visitor_id FROM dim_visitor);

-- Daily engagement trend
-- SELECT engagement_date, COUNT(DISTINCT visitor_id) as daily_visitors,
--        SUM(play_count) as daily_plays
-- FROM fact_media_engagement
-- GROUP BY engagement_date
-- ORDER BY engagement_date DESC;

-- ============================================================
-- End of DDL Script
-- ============================================================
