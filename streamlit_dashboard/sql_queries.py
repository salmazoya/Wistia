"""
SQL Query Functions for Wistia Analytics Dashboard
Handles all database queries with error handling and logging
"""

import logging
from typing import Dict, Any, Optional
import pandas as pd
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


def get_key_metrics(conn) -> Optional[pd.DataFrame]:
    """
    Get key performance metrics for the dashboard

    Returns:
        DataFrame with columns: total_videos, total_viewers, total_plays,
                                avg_watch_percent, total_hours
    """
    query = """
    SELECT
        COUNT(DISTINCT d.media_id) as total_videos,
        COUNT(DISTINCT f.visitor_id) as total_viewers,
        SUM(f.play_count) as total_plays,
        ROUND(AVG(f.watched_percent) * 100, 2) as avg_watch_percent,
        ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours
    FROM fact_media_engagement f
    LEFT JOIN dim_media d ON f.media_id = d.media_id
    WHERE d.is_active = TRUE;
    """

    try:
        logger.info("Executing get_key_metrics query")
        df = pd.read_sql_query(query, conn)
        logger.info(f"Retrieved key metrics: {len(df)} rows")
        return df
    except Exception as e:
        logger.error(f"Error fetching key metrics: {str(e)}", exc_info=True)
        return None


def get_top_videos(conn, limit: int = 10, date_filter: Optional[tuple] = None) -> Optional[pd.DataFrame]:
    """
    Get top videos by engagement

    Args:
        conn: Database connection
        limit: Number of top videos to return
        date_filter: Optional tuple of (start_date, end_date)

    Returns:
        DataFrame with columns: title, channel, engagement_count, total_plays,
                                avg_watch_percent, unique_viewers
    """
    date_condition = ""
    if date_filter:
        start_date, end_date = date_filter
        date_condition = f"AND f.engagement_date BETWEEN '{start_date}' AND '{end_date}'"

    query = f"""
    SELECT
        d.title,
        d.channel,
        COUNT(*) as engagement_count,
        SUM(f.play_count) as total_plays,
        ROUND(AVG(f.watched_percent) * 100, 2) as avg_watch_percent,
        COUNT(DISTINCT f.visitor_id) as unique_viewers,
        ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours
    FROM fact_media_engagement f
    JOIN dim_media d ON f.media_id = d.media_id
    WHERE d.is_active = TRUE
    {date_condition}
    GROUP BY d.title, d.channel
    ORDER BY total_plays DESC
    LIMIT {limit};
    """

    try:
        logger.info(f"Executing get_top_videos query (limit={limit})")
        df = pd.read_sql_query(query, conn)
        logger.info(f"Retrieved {len(df)} top videos")
        return df
    except Exception as e:
        logger.error(f"Error fetching top videos: {str(e)}", exc_info=True)
        return None


def get_geographic_distribution(conn, date_filter: Optional[tuple] = None,
                                country_filter: Optional[str] = None) -> Optional[pd.DataFrame]:
    """
    Get geographic distribution of viewers

    Args:
        conn: Database connection
        date_filter: Optional tuple of (start_date, end_date)
        country_filter: Optional country name to filter

    Returns:
        DataFrame with columns: country, state, viewers, videos_watched
    """
    conditions = ["v.country IS NOT NULL"]

    if date_filter:
        start_date, end_date = date_filter
        conditions.append(f"f.engagement_date BETWEEN '{start_date}' AND '{end_date}'")

    if country_filter and country_filter != "All":
        conditions.append(f"v.country = '{country_filter}'")

    where_clause = " AND ".join(conditions)

    query = f"""
    SELECT
        v.country,
        COALESCE(v.state, 'Unknown') as state,
        COUNT(DISTINCT v.visitor_id) as viewers,
        COUNT(DISTINCT f.media_id) as videos_watched,
        SUM(f.play_count) as total_plays
    FROM fact_media_engagement f
    JOIN dim_visitor v ON f.visitor_id = v.visitor_id
    WHERE {where_clause}
    GROUP BY v.country, v.state
    ORDER BY viewers DESC;
    """

    try:
        logger.info("Executing get_geographic_distribution query")
        df = pd.read_sql_query(query, conn)
        logger.info(f"Retrieved geographic data for {len(df)} locations")
        return df
    except Exception as e:
        logger.error(f"Error fetching geographic distribution: {str(e)}", exc_info=True)
        return None


def get_engagement_trends(conn, days: int = 30) -> Optional[pd.DataFrame]:
    """
    Get daily engagement trends

    Args:
        conn: Database connection
        days: Number of days to look back

    Returns:
        DataFrame with columns: engagement_date, daily_plays, daily_viewers,
                                daily_avg_watch_percent
    """
    query = f"""
    SELECT
        f.engagement_date,
        SUM(f.play_count) as daily_plays,
        COUNT(DISTINCT f.visitor_id) as daily_viewers,
        ROUND(AVG(f.watched_percent) * 100, 2) as daily_avg_watch_percent,
        COUNT(DISTINCT f.media_id) as videos_watched
    FROM fact_media_engagement f
    WHERE f.engagement_date >= CURRENT_DATE - INTERVAL '{days} days'
    GROUP BY f.engagement_date
    ORDER BY f.engagement_date DESC;
    """

    try:
        logger.info(f"Executing get_engagement_trends query (days={days})")
        df = pd.read_sql_query(query, conn)
        logger.info(f"Retrieved engagement trends for {len(df)} days")
        return df
    except Exception as e:
        logger.error(f"Error fetching engagement trends: {str(e)}", exc_info=True)
        return None


def get_video_performance(conn, video_filter: Optional[str] = None,
                         date_filter: Optional[tuple] = None) -> Optional[pd.DataFrame]:
    """
    Get detailed performance metrics for all videos

    Args:
        conn: Database connection
        video_filter: Optional video title to filter
        date_filter: Optional tuple of (start_date, end_date)

    Returns:
        DataFrame with columns: media_id, title, channel, total_plays,
                                unique_viewers, avg_watch_percent, total_hours
    """
    conditions = ["d.is_active = TRUE"]

    if video_filter and video_filter != "All":
        conditions.append(f"d.title = '{video_filter}'")

    if date_filter:
        start_date, end_date = date_filter
        conditions.append(f"f.engagement_date BETWEEN '{start_date}' AND '{end_date}'")

    where_clause = " AND ".join(conditions)

    query = f"""
    SELECT
        d.media_id,
        d.title,
        d.channel,
        d.created_at,
        SUM(f.play_count) as total_plays,
        COUNT(DISTINCT f.visitor_id) as unique_viewers,
        ROUND(AVG(f.watched_percent) * 100, 2) as avg_watch_percent,
        ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours,
        COUNT(*) as engagement_events,
        MAX(f.engagement_date) as last_engagement
    FROM fact_media_engagement f
    JOIN dim_media d ON f.media_id = d.media_id
    WHERE {where_clause}
    GROUP BY d.media_id, d.title, d.channel, d.created_at
    ORDER BY total_plays DESC;
    """

    try:
        logger.info("Executing get_video_performance query")
        df = pd.read_sql_query(query, conn)
        logger.info(f"Retrieved performance data for {len(df)} videos")
        return df
    except Exception as e:
        logger.error(f"Error fetching video performance: {str(e)}", exc_info=True)
        return None


def get_watch_completion_analysis(conn, date_filter: Optional[tuple] = None) -> Optional[pd.DataFrame]:
    """
    Get watch completion distribution by percentage buckets

    Args:
        conn: Database connection
        date_filter: Optional tuple of (start_date, end_date)

    Returns:
        DataFrame with columns: completion_range, viewer_count, percentage_of_total
    """
    date_condition = ""
    if date_filter:
        start_date, end_date = date_filter
        date_condition = f"WHERE engagement_date BETWEEN '{start_date}' AND '{end_date}'"

    query = f"""
    WITH completion_buckets AS (
        SELECT
            CASE
                WHEN watched_percent < 0.25 THEN '0-25%'
                WHEN watched_percent < 0.50 THEN '25-50%'
                WHEN watched_percent < 0.75 THEN '50-75%'
                ELSE '75-100%'
            END as completion_range,
            COUNT(*) as viewer_count
        FROM fact_media_engagement
        {date_condition}
        GROUP BY 1
    )
    SELECT
        completion_range,
        viewer_count,
        ROUND(100.0 * viewer_count / SUM(viewer_count) OVER (), 2) as percentage_of_total
    FROM completion_buckets
    ORDER BY
        CASE completion_range
            WHEN '0-25%' THEN 1
            WHEN '25-50%' THEN 2
            WHEN '50-75%' THEN 3
            WHEN '75-100%' THEN 4
        END;
    """

    try:
        logger.info("Executing get_watch_completion_analysis query")
        df = pd.read_sql_query(query, conn)
        logger.info(f"Retrieved completion analysis with {len(df)} buckets")
        return df
    except Exception as e:
        logger.error(f"Error fetching watch completion analysis: {str(e)}", exc_info=True)
        return None


def get_available_countries(conn) -> list:
    """
    Get list of unique countries for filter dropdown

    Returns:
        List of country names
    """
    query = """
    SELECT DISTINCT country
    FROM dim_visitor
    WHERE country IS NOT NULL
    ORDER BY country;
    """

    try:
        df = pd.read_sql_query(query, conn)
        countries = ['All'] + df['country'].tolist()
        logger.info(f"Retrieved {len(countries)-1} countries")
        return countries
    except Exception as e:
        logger.error(f"Error fetching countries: {str(e)}", exc_info=True)
        return ['All']


def get_available_videos(conn) -> list:
    """
    Get list of video titles for filter dropdown

    Returns:
        List of video titles
    """
    query = """
    SELECT DISTINCT title
    FROM dim_media
    WHERE is_active = TRUE
    ORDER BY title;
    """

    try:
        df = pd.read_sql_query(query, conn)
        videos = ['All'] + df['title'].tolist()
        logger.info(f"Retrieved {len(videos)-1} videos")
        return videos
    except Exception as e:
        logger.error(f"Error fetching videos: {str(e)}", exc_info=True)
        return ['All']


def get_channel_performance(conn, date_filter: Optional[tuple] = None) -> Optional[pd.DataFrame]:
    """
    Get performance metrics by channel

    Args:
        conn: Database connection
        date_filter: Optional tuple of (start_date, end_date)

    Returns:
        DataFrame with channel performance metrics
    """
    date_condition = ""
    if date_filter:
        start_date, end_date = date_filter
        date_condition = f"AND f.engagement_date BETWEEN '{start_date}' AND '{end_date}'"

    query = f"""
    SELECT
        d.channel,
        COUNT(DISTINCT d.media_id) as videos,
        SUM(f.play_count) as total_plays,
        COUNT(DISTINCT f.visitor_id) as unique_viewers,
        ROUND(AVG(f.watched_percent) * 100, 2) as avg_watch_percent,
        ROUND(SUM(f.total_watch_time_seconds) / 3600.0, 2) as total_hours
    FROM fact_media_engagement f
    JOIN dim_media d ON f.media_id = d.media_id
    WHERE d.is_active = TRUE
    {date_condition}
    GROUP BY d.channel
    ORDER BY total_plays DESC;
    """

    try:
        logger.info("Executing get_channel_performance query")
        df = pd.read_sql_query(query, conn)
        logger.info(f"Retrieved performance data for {len(df)} channels")
        return df
    except Exception as e:
        logger.error(f"Error fetching channel performance: {str(e)}", exc_info=True)
        return None
