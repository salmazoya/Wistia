-- ============================================================
-- Wistia Video Analytics - Aggregate Stats Schema
-- Updated to work with Wistia's actual API capabilities
-- ============================================================

-- Drop existing tables
DROP TABLE IF EXISTS fact_media_daily_stats CASCADE;
DROP TABLE IF EXISTS dim_media CASCADE;
DROP TABLE IF EXISTS etl_pipeline_log CASCADE;

-- ============================================================
-- 1. DIMENSION: dim_media
-- ============================================================
-- Stores video metadata
CREATE TABLE dim_media (
    media_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(500),
    media_type VARCHAR(50),
    duration_seconds DECIMAL(10, 2),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    status VARCHAR(50),
    thumbnail_url VARCHAR(2000),
    embed_url VARCHAR(2000),
    project_id VARCHAR(50),
    description VARCHAR(5000),
    dw_load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    dw_update_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
DISTSTYLE ALL
SORTKEY(created_at);

-- ============================================================
-- 2. FACT TABLE: fact_media_daily_stats
-- ============================================================
-- Stores daily aggregate statistics per video
CREATE TABLE fact_media_daily_stats (
    stat_id VARCHAR(64) PRIMARY KEY,
    media_id VARCHAR(50) NOT NULL,
    stat_date DATE NOT NULL,

    -- Engagement metrics
    load_count INTEGER DEFAULT 0,
    play_count INTEGER DEFAULT 0,
    hours_watched DECIMAL(12, 4) DEFAULT 0,
    engagement_rate DECIMAL(5, 2),

    -- Calculated metrics
    avg_percent_watched DECIMAL(5, 2),
    unique_viewers INTEGER DEFAULT 0,

    -- Metadata
    data_source VARCHAR(50) DEFAULT 'wistia_api',
    dw_load_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (media_id) REFERENCES dim_media(media_id),
    UNIQUE (media_id, stat_date)
)
DISTSTYLE KEY
DISTKEY(media_id)
SORTKEY(stat_date, media_id);

-- ============================================================
-- 3. SUPPORTING TABLES
-- ============================================================

-- Pipeline execution log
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

-- ============================================================
-- 4. AGGREGATION VIEWS
-- ============================================================

-- Video performance summary
CREATE OR REPLACE VIEW vw_video_performance AS
SELECT
    m.media_id,
    m.name,
    m.duration_seconds,
    m.created_at,
    SUM(f.load_count) as total_loads,
    SUM(f.play_count) as total_plays,
    SUM(f.hours_watched) as total_hours_watched,
    AVG(f.engagement_rate) as avg_engagement_rate,
    MAX(f.stat_date) as last_stat_date,
    COUNT(DISTINCT f.stat_date) as days_tracked
FROM dim_media m
LEFT JOIN fact_media_daily_stats f ON m.media_id = f.media_id
GROUP BY m.media_id, m.name, m.duration_seconds, m.created_at;

-- Daily trends
CREATE OR REPLACE VIEW vw_daily_trends AS
SELECT
    f.stat_date,
    COUNT(DISTINCT f.media_id) as videos_with_activity,
    SUM(f.load_count) as total_loads,
    SUM(f.play_count) as total_plays,
    SUM(f.hours_watched) as total_hours_watched,
    AVG(f.engagement_rate) as avg_engagement_rate
FROM fact_media_daily_stats f
GROUP BY f.stat_date
ORDER BY f.stat_date DESC;

-- Top performing videos (last 30 days)
CREATE OR REPLACE VIEW vw_top_videos_30d AS
SELECT
    m.media_id,
    m.name,
    m.duration_seconds,
    SUM(f.play_count) as plays_30d,
    SUM(f.hours_watched) as hours_watched_30d,
    AVG(f.engagement_rate) as avg_engagement_rate_30d,
    MAX(f.stat_date) as last_activity
FROM dim_media m
JOIN fact_media_daily_stats f ON m.media_id = f.media_id
WHERE f.stat_date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY m.media_id, m.name, m.duration_seconds
ORDER BY plays_30d DESC;

-- ============================================================
-- End of Schema
-- ============================================================
