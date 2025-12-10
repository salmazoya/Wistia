-- ============================================================
-- Wistia Analytics - Reporting Queries
-- ============================================================
-- A collection of pre-built SQL queries for common analytics use cases
-- ============================================================


-- ============================================================
-- 1. DAILY ENGAGEMENT SUMMARY
-- ============================================================
-- Shows daily engagement metrics across all videos

SELECT 
    f.engagement_date as date,
    d.channel,
    COUNT(DISTINCT f.media_id) as unique_videos,
    COUNT(DISTINCT f.visitor_id) as unique_visitors,
    SUM(f.play_count) as total_plays,
    ROUND(AVG(f.play_rate), 2) as avg_play_rate,
    ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours_watched,
    ROUND(AVG(f.watched_percent), 2) as avg_watched_percent
FROM fact_media_engagement f
JOIN dim_media d ON f.media_id = d.media_id
WHERE f.engagement_date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY f.engagement_date, d.channel
ORDER BY f.engagement_date DESC, d.channel;


-- ============================================================
-- 2. TOP VIDEOS BY ENGAGEMENT
-- ============================================================
-- Ranking videos by number of viewers and total engagement

SELECT 
    d.media_id,
    d.title,
    d.channel,
    COUNT(DISTINCT f.visitor_id) as unique_viewers,
    SUM(f.play_count) as total_plays,
    ROUND(AVG(f.play_rate), 2) as avg_play_rate,
    ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours_watched,
    ROUND(AVG(f.watched_percent), 2) as avg_watched_percent,
    MAX(f.engagement_date) as last_engagement_date
FROM fact_media_engagement f
JOIN dim_media d ON f.media_id = d.media_id
WHERE d.is_active = TRUE
GROUP BY d.media_id, d.title, d.channel
ORDER BY total_plays DESC, total_hours_watched DESC;


-- ============================================================
-- 3. GEOGRAPHIC ENGAGEMENT DISTRIBUTION
-- ============================================================
-- Shows engagement metrics by country and state

SELECT 
    v.country,
    v.state,
    v.city,
    COUNT(DISTINCT v.visitor_id) as visitor_count,
    COUNT(DISTINCT f.media_id) as videos_watched,
    SUM(f.play_count) as total_plays,
    ROUND(AVG(f.watched_percent), 2) as avg_watch_percent,
    COUNT(DISTINCT f.engagement_date) as days_active
FROM fact_media_engagement f
JOIN dim_visitor v ON f.visitor_id = v.visitor_id
WHERE v.country IS NOT NULL
GROUP BY v.country, v.state, v.city
ORDER BY visitor_count DESC;


-- ============================================================
-- 4. TOP COUNTRIES BY ENGAGEMENT
-- ============================================================
-- Quick overview of geographic performance

SELECT 
    v.country,
    COUNT(DISTINCT v.visitor_id) as unique_visitors,
    COUNT(DISTINCT f.media_id) as unique_videos,
    SUM(f.play_count) as total_plays,
    SUM(f.total_watch_time_seconds) as total_seconds_watched,
    ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours_watched
FROM fact_media_engagement f
JOIN dim_visitor v ON f.visitor_id = v.visitor_id
WHERE v.country IS NOT NULL
GROUP BY v.country
HAVING SUM(f.play_count) > 0
ORDER BY total_plays DESC
LIMIT 20;


-- ============================================================
-- 5. ENGAGEMENT TRENDS OVER TIME
-- ============================================================
-- Shows engagement metrics trending over the past 90 days

SELECT 
    f.engagement_date as date,
    COUNT(DISTINCT f.visitor_id) as daily_visitors,
    SUM(f.play_count) as daily_plays,
    ROUND(AVG(f.play_rate), 2) as avg_play_rate,
    ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as daily_hours_watched,
    ROUND(AVG(f.watched_percent), 2) as avg_watch_percent
FROM fact_media_engagement f
WHERE f.engagement_date >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY f.engagement_date
ORDER BY f.engagement_date DESC;


-- ============================================================
-- 6. VIDEO PERFORMANCE COMPARISON
-- ============================================================
-- Compare performance of two specific videos

SELECT 
    d.media_id,
    d.title,
    COUNT(DISTINCT f.visitor_id) as viewers,
    SUM(f.play_count) as plays,
    ROUND(AVG(f.play_rate), 2) as avg_play_rate,
    ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as hours_watched,
    ROUND(AVG(f.watched_percent), 2) as avg_watch_percent
FROM fact_media_engagement f
JOIN dim_media d ON f.media_id = d.media_id
WHERE d.media_id IN ('v08dlrgr7v', 'gskhw4w4lm')
GROUP BY d.media_id, d.title
ORDER BY plays DESC;


-- ============================================================
-- 7. VISITOR ENGAGEMENT SEGMENTATION
-- ============================================================
-- Segment visitors by engagement level

WITH visitor_engagement AS (
    SELECT 
        f.visitor_id,
        v.country,
        COUNT(DISTINCT f.media_id) as videos_watched,
        SUM(f.play_count) as total_plays,
        ROUND(AVG(f.watched_percent), 2) as avg_watch_percent,
        DATEDIFF(DAY, MIN(f.engagement_date), MAX(f.engagement_date)) as days_active
    FROM fact_media_engagement f
    JOIN dim_visitor v ON f.visitor_id = v.visitor_id
    GROUP BY f.visitor_id, v.country
)
SELECT 
    CASE 
        WHEN total_plays >= 10 THEN 'High Engagement'
        WHEN total_plays >= 5 THEN 'Medium Engagement'
        ELSE 'Low Engagement'
    END as engagement_level,
    country,
    COUNT(DISTINCT visitor_id) as visitor_count,
    ROUND(AVG(videos_watched), 2) as avg_videos_per_visitor,
    ROUND(AVG(total_plays), 2) as avg_plays_per_visitor,
    ROUND(AVG(avg_watch_percent), 2) as avg_watch_percent,
    ROUND(AVG(days_active), 2) as avg_days_active
FROM visitor_engagement
GROUP BY engagement_level, country
ORDER BY engagement_level, visitor_count DESC;


-- ============================================================
-- 8. WEEKLY ENGAGEMENT SUMMARY
-- ============================================================
-- Aggregate metrics by week for trend analysis

SELECT 
    DATE_TRUNC('week', f.engagement_date) as week_start,
    d.channel,
    COUNT(DISTINCT f.media_id) as unique_videos,
    COUNT(DISTINCT f.visitor_id) as unique_visitors,
    SUM(f.play_count) as total_plays,
    ROUND(AVG(f.play_rate), 2) as avg_play_rate,
    ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours,
    ROUND(AVG(f.watched_percent), 2) as avg_watched_pct
FROM fact_media_engagement f
JOIN dim_media d ON f.media_id = d.media_id
WHERE f.engagement_date >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY DATE_TRUNC('week', f.engagement_date), d.channel
ORDER BY week_start DESC, d.channel;


-- ============================================================
-- 9. MOST ENGAGED VIDEO PER COUNTRY
-- ============================================================
-- Find the top video for each country

WITH ranked_videos AS (
    SELECT 
        v.country,
        d.media_id,
        d.title,
        COUNT(DISTINCT f.visitor_id) as viewers,
        SUM(f.play_count) as plays,
        ROUND(AVG(f.watched_percent), 2) as avg_watch_pct,
        ROW_NUMBER() OVER (PARTITION BY v.country ORDER BY SUM(f.play_count) DESC) as rank
    FROM fact_media_engagement f
    JOIN dim_media d ON f.media_id = d.media_id
    JOIN dim_visitor v ON f.visitor_id = v.visitor_id
    WHERE v.country IS NOT NULL
    GROUP BY v.country, d.media_id, d.title
)
SELECT 
    country,
    media_id,
    title,
    viewers,
    plays,
    avg_watch_pct
FROM ranked_videos
WHERE rank = 1
ORDER BY plays DESC;


-- ============================================================
-- 10. WATCH TIME ANALYSIS
-- ============================================================
-- Analyze watch time patterns (completeness, abandonment, etc.)

SELECT 
    d.media_id,
    d.title,
    COUNT(DISTINCT f.visitor_id) as total_viewers,
    COUNT(DISTINCT CASE WHEN f.watched_percent >= 90 THEN f.visitor_id END) as completed,
    COUNT(DISTINCT CASE WHEN f.watched_percent >= 50 AND f.watched_percent < 90 THEN f.visitor_id END) as half_watched,
    COUNT(DISTINCT CASE WHEN f.watched_percent < 50 THEN f.visitor_id END) as abandoned,
    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN f.watched_percent >= 90 THEN f.visitor_id END) / 
        COUNT(DISTINCT f.visitor_id), 
        2
    ) as completion_rate_pct,
    ROUND(AVG(f.watched_percent), 2) as avg_watched_pct,
    ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours_watched
FROM fact_media_engagement f
JOIN dim_media d ON f.media_id = d.media_id
GROUP BY d.media_id, d.title
ORDER BY completion_rate_pct DESC;


-- ============================================================
-- 11. CHANNEL PERFORMANCE COMPARISON
-- ============================================================
-- Compare metrics across different channels

SELECT 
    d.channel,
    COUNT(DISTINCT d.media_id) as video_count,
    COUNT(DISTINCT f.visitor_id) as unique_visitors,
    SUM(f.play_count) as total_plays,
    ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours,
    ROUND(AVG(f.play_rate), 2) as avg_play_rate,
    ROUND(AVG(f.watched_percent), 2) as avg_watch_percent,
    ROUND(AVG(f.play_count), 2) as avg_plays_per_engagement,
    COUNT(DISTINCT f.engagement_date) as days_active
FROM fact_media_engagement f
JOIN dim_media d ON f.media_id = d.media_id
GROUP BY d.channel
ORDER BY total_plays DESC;


-- ============================================================
-- 12. REPEAT VISITOR ANALYSIS
-- ============================================================
-- Identify and analyze repeat viewers

WITH visitor_video_count AS (
    SELECT 
        f.visitor_id,
        v.country,
        COUNT(DISTINCT f.media_id) as videos_watched,
        COUNT(DISTINCT f.engagement_date) as engagement_days,
        SUM(f.play_count) as total_plays,
        MIN(f.engagement_date) as first_engagement,
        MAX(f.engagement_date) as last_engagement
    FROM fact_media_engagement f
    JOIN dim_visitor v ON f.visitor_id = v.visitor_id
    GROUP BY f.visitor_id, v.country
)
SELECT 
    videos_watched,
    country,
    COUNT(visitor_id) as visitor_count,
    ROUND(AVG(total_plays), 2) as avg_plays_per_visitor,
    ROUND(AVG(engagement_days), 2) as avg_engagement_days
FROM visitor_video_count
GROUP BY videos_watched, country
ORDER BY videos_watched DESC, visitor_count DESC;


-- ============================================================
-- 13. DATA QUALITY REPORT
-- ============================================================
-- Check for data completeness and quality issues

SELECT 
    'dim_media' as table_name,
    COUNT(*) as total_records,
    COUNT(CASE WHEN media_id IS NULL THEN 1 END) as null_media_id,
    COUNT(CASE WHEN title IS NULL THEN 1 END) as null_title,
    COUNT(CASE WHEN is_active = TRUE THEN 1 END) as active_records,
    MAX(dw_load_timestamp) as last_loaded
FROM dim_media

UNION ALL

SELECT 
    'dim_visitor' as table_name,
    COUNT(*) as total_records,
    COUNT(CASE WHEN visitor_id IS NULL THEN 1 END) as null_visitor_id,
    COUNT(CASE WHEN country IS NULL THEN 1 END) as null_country,
    COUNT(CASE WHEN country IS NOT NULL THEN 1 END) as with_location,
    MAX(dw_load_timestamp) as last_loaded
FROM dim_visitor

UNION ALL

SELECT 
    'fact_media_engagement' as table_name,
    COUNT(*) as total_records,
    COUNT(CASE WHEN media_id IS NULL THEN 1 END) as null_media_id,
    COUNT(CASE WHEN visitor_id IS NULL THEN 1 END) as null_visitor_id,
    COUNT(DISTINCT engagement_date) as date_range,
    MAX(dw_load_timestamp) as last_loaded
FROM fact_media_engagement;


-- ============================================================
-- 14. ENGAGEMENT METRICS BY MEDIA ID (CUSTOM)
-- ============================================================
-- Template: Replace media_id value with desired video

SELECT 
    d.media_id,
    d.title,
    d.channel,
    d.created_at,
    COUNT(DISTINCT f.visitor_id) as unique_viewers,
    SUM(f.play_count) as total_plays,
    ROUND(AVG(f.play_rate), 2) as avg_play_rate,
    ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours_watched,
    ROUND(AVG(f.watched_percent), 2) as avg_watched_percent,
    MIN(f.engagement_date) as first_engagement,
    MAX(f.engagement_date) as last_engagement,
    DATEDIFF(DAY, MIN(f.engagement_date), MAX(f.engagement_date)) as days_with_engagement
FROM fact_media_engagement f
JOIN dim_media d ON f.media_id = d.media_id
WHERE d.media_id = 'v08dlrgr7v'  -- Replace with desired media_id
GROUP BY d.media_id, d.title, d.channel, d.created_at;


-- ============================================================
-- 15. COHORT ANALYSIS
-- ============================================================
-- Track visitor cohorts by first engagement date

WITH visitor_cohorts AS (
    SELECT 
        f.visitor_id,
        DATE_TRUNC('month', MIN(f.engagement_date)) as cohort_month,
        DATE_TRUNC('month', f.engagement_date) as engagement_month,
        EXTRACT(MONTH FROM f.engagement_date - MIN(f.engagement_date) OVER (PARTITION BY f.visitor_id)) as months_since_first
    FROM fact_media_engagement f
    GROUP BY f.visitor_id, f.engagement_date
)
SELECT 
    cohort_month,
    months_since_first,
    COUNT(DISTINCT visitor_id) as returning_visitors
FROM visitor_cohorts
GROUP BY cohort_month, months_since_first
ORDER BY cohort_month, months_since_first;


-- ============================================================
-- End of Reporting Queries
-- ============================================================
-- These queries provide a foundation for analytics
-- Modify and extend based on specific business needs
-- ============================================================
