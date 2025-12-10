"""
🎬 Wistia Video Analytics Dashboard
Production-grade Streamlit dashboard for video analytics with AWS Redshift
With authentication and secure access control
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import logging
import os

# Import custom modules
import sql_queries
import streamlit_utils as utils
from streamlit_auth import require_authentication, display_user_info

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Wistia Analytics Dashboard",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# AUTHENTICATION - Must be first after page config
# ============================================================================
# Check if authentication is enabled (can be disabled for development)
ENABLE_AUTH = os.getenv('ENABLE_AUTHENTICATION', 'true').lower() == 'true'

if ENABLE_AUTH:
    auth = require_authentication()
    if auth is None:
        # User not authenticated - login page is shown, stop execution
        st.stop()
    logger.info(f"User {auth.get_username()} accessed dashboard")
else:
    logger.warning("Authentication is DISABLED - development mode only!")
    auth = None

# Apply custom CSS
utils.apply_custom_css()


@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_key_metrics(_conn):
    """Load key metrics with caching"""
    return sql_queries.get_key_metrics(_conn)


@st.cache_data(ttl=300)
def load_top_videos(_conn, limit, date_filter):
    """Load top videos with caching"""
    return sql_queries.get_top_videos(_conn, limit, date_filter)


@st.cache_data(ttl=300)
def load_geographic_data(_conn, date_filter, country_filter):
    """Load geographic distribution with caching"""
    return sql_queries.get_geographic_distribution(_conn, date_filter, country_filter)


@st.cache_data(ttl=300)
def load_engagement_trends(_conn, days):
    """Load engagement trends with caching"""
    return sql_queries.get_engagement_trends(_conn, days)


@st.cache_data(ttl=300)
def load_video_performance(_conn, video_filter, date_filter):
    """Load video performance with caching"""
    return sql_queries.get_video_performance(_conn, video_filter, date_filter)


@st.cache_data(ttl=300)
def load_completion_analysis(_conn, date_filter):
    """Load watch completion analysis with caching"""
    return sql_queries.get_watch_completion_analysis(_conn, date_filter)


@st.cache_data(ttl=300)
def load_channel_performance(_conn, date_filter):
    """Load channel performance with caching"""
    return sql_queries.get_channel_performance(_conn, date_filter)


@st.cache_data(ttl=600)  # Cache longer for filter options
def load_filter_options(_conn):
    """Load filter dropdown options"""
    countries = sql_queries.get_available_countries(_conn)
    videos = sql_queries.get_available_videos(_conn)
    return countries, videos


def main():
    """Main dashboard application"""

    # Header
    st.title("🎬 Wistia Video Analytics Dashboard")
    st.markdown("Real-time insights into video performance and audience engagement")

    # Sidebar filters
    with st.sidebar:
        # Display user info and logout button if authenticated
        if ENABLE_AUTH and auth:
            display_user_info(auth)

        st.header("📊 Filters")

        # Refresh button
        if st.button("🔄 Refresh Data", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

        st.divider()

        # Date range filter
        st.subheader("📅 Date Range")
        default_start = datetime.now() - timedelta(days=30)
        default_end = datetime.now()

        start_date = st.date_input(
            "Start Date",
            value=default_start,
            max_value=datetime.now()
        )

        end_date = st.date_input(
            "End Date",
            value=default_end,
            max_value=datetime.now()
        )

        # Validate date range
        is_valid, error_msg = utils.validate_date_range(start_date, end_date)
        if not is_valid:
            st.error(error_msg)
            return

        date_filter = (start_date, end_date)

        st.divider()

        # Connect to database to get filter options
        try:
            with utils.handle_redshift_connection() as conn:
                countries, videos = load_filter_options(conn)

                # Country filter
                st.subheader("🌍 Geography")
                country_filter = st.selectbox(
                    "Select Country",
                    options=countries,
                    index=0
                )

                # Video filter
                st.subheader("🎥 Video")
                video_filter = st.selectbox(
                    "Select Video",
                    options=videos,
                    index=0
                )

                # Days for trend analysis
                st.subheader("📈 Trend Analysis")
                trend_days = st.slider(
                    "Days to analyze",
                    min_value=7,
                    max_value=90,
                    value=30,
                    step=7
                )

                # Data freshness
                st.divider()
                last_update = utils.check_data_freshness(conn)
                if last_update:
                    st.info(f"📊 Data last updated: {last_update}")

        except Exception as e:
            logger.error(f"Error loading filters: {str(e)}", exc_info=True)
            utils.display_error_message("connection")
            return

    # Main dashboard content
    try:
        with utils.handle_redshift_connection() as conn:

            # =================================================================
            # SECTION A: Key Metrics
            # =================================================================
            st.header("📊 Key Performance Indicators")

            with utils.show_loading_spinner("Loading key metrics..."):
                metrics_df = load_key_metrics(conn)

            if metrics_df is not None and not metrics_df.empty:
                row = metrics_df.iloc[0]

                col1, col2, col3, col4, col5 = st.columns(5)

                with col1:
                    st.metric(
                        label="Total Videos",
                        value=utils.format_large_numbers(row['total_videos'])
                    )

                with col2:
                    st.metric(
                        label="Total Viewers",
                        value=utils.format_large_numbers(row['total_viewers'])
                    )

                with col3:
                    st.metric(
                        label="Total Plays",
                        value=utils.format_large_numbers(row['total_plays'])
                    )

                with col4:
                    st.metric(
                        label="Avg Watch %",
                        value=f"{row['avg_watch_percent']:.1f}%"
                    )

                with col5:
                    st.metric(
                        label="Total Watch Time",
                        value=utils.format_duration(row['total_hours'] * 3600)
                    )
            else:
                st.warning("No metrics data available")

            st.divider()

            # =================================================================
            # SECTION B: Top Videos by Engagement
            # =================================================================
            st.header("🏆 Top Videos by Engagement")

            with utils.show_loading_spinner("Loading top videos..."):
                top_videos_df = load_top_videos(conn, limit=10, date_filter=date_filter)

            if top_videos_df is not None and not top_videos_df.empty:
                col1, col2 = st.columns([2, 1])

                with col1:
                    st.subheader("Top 10 Videos")
                    st.dataframe(
                        top_videos_df,
                        use_container_width=True,
                        hide_index=True
                    )
                    utils.create_download_csv_button(
                        top_videos_df,
                        f"top_videos_{datetime.now().strftime('%Y%m%d')}.csv"
                    )

                with col2:
                    st.subheader("Plays by Video")
                    fig = px.bar(
                        top_videos_df.head(10),
                        x='total_plays',
                        y='title',
                        orientation='h',
                        color='avg_watch_percent',
                        color_continuous_scale='Blues',
                        labels={'total_plays': 'Total Plays', 'title': 'Video Title'}
                    )
                    fig.update_layout(height=400, showlegend=False)
                    st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No video data available for the selected period")

            st.divider()

            # =================================================================
            # SECTION C: Geographic Distribution
            # =================================================================
            st.header("🌍 Geographic Distribution")

            with utils.show_loading_spinner("Loading geographic data..."):
                geo_df = load_geographic_data(conn, date_filter, country_filter)

            if geo_df is not None and not geo_df.empty:
                col1, col2 = st.columns(2)

                with col1:
                    st.subheader("Viewers by Location")
                    st.dataframe(
                        geo_df.head(20),
                        use_container_width=True,
                        hide_index=True
                    )
                    utils.create_download_csv_button(
                        geo_df,
                        f"geographic_data_{datetime.now().strftime('%Y%m%d')}.csv"
                    )

                with col2:
                    st.subheader("Top 20 Countries")
                    # Aggregate by country for the chart
                    country_summary = geo_df.groupby('country').agg({
                        'viewers': 'sum',
                        'videos_watched': 'sum'
                    }).reset_index().head(20)

                    fig = px.bar(
                        country_summary,
                        x='viewers',
                        y='country',
                        orientation='h',
                        color='videos_watched',
                        color_continuous_scale='Viridis',
                        labels={'viewers': 'Total Viewers', 'country': 'Country'}
                    )
                    fig.update_layout(height=500)
                    st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No geographic data available")

            st.divider()

            # =================================================================
            # SECTION D: Engagement Trends
            # =================================================================
            st.header("📈 Engagement Trends")

            with utils.show_loading_spinner("Loading engagement trends..."):
                trends_df = load_engagement_trends(conn, days=trend_days)

            if trends_df is not None and not trends_df.empty:
                # Sort by date
                trends_df = trends_df.sort_values('engagement_date')

                # Create dual-axis chart
                fig = go.Figure()

                fig.add_trace(go.Scatter(
                    x=trends_df['engagement_date'],
                    y=trends_df['daily_plays'],
                    name='Daily Plays',
                    mode='lines+markers',
                    line=dict(color='#1f77b4', width=2),
                    yaxis='y'
                ))

                fig.add_trace(go.Scatter(
                    x=trends_df['engagement_date'],
                    y=trends_df['daily_viewers'],
                    name='Daily Viewers',
                    mode='lines+markers',
                    line=dict(color='#ff7f0e', width=2),
                    yaxis='y2'
                ))

                fig.update_layout(
                    title=f"Engagement Trends - Last {trend_days} Days",
                    xaxis=dict(title='Date'),
                    yaxis=dict(title='Daily Plays', side='left'),
                    yaxis2=dict(title='Daily Viewers', overlaying='y', side='right'),
                    hovermode='x unified',
                    height=400
                )

                st.plotly_chart(fig, use_container_width=True)

                # Show data table
                with st.expander("📊 View Trend Data"):
                    st.dataframe(trends_df, use_container_width=True, hide_index=True)
                    utils.create_download_csv_button(
                        trends_df,
                        f"engagement_trends_{datetime.now().strftime('%Y%m%d')}.csv"
                    )
            else:
                st.info("No trend data available")

            st.divider()

            # =================================================================
            # SECTION E: Video Performance Comparison
            # =================================================================
            st.header("🎯 Video Performance Comparison")

            with utils.show_loading_spinner("Loading video performance..."):
                performance_df = load_video_performance(conn, video_filter, date_filter)

            if performance_df is not None and not performance_df.empty:
                st.subheader("Detailed Performance Metrics")

                # Display interactive table
                st.dataframe(
                    performance_df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "created_at": st.column_config.DateColumn("Created", format="YYYY-MM-DD"),
                        "last_engagement": st.column_config.DateColumn("Last View", format="YYYY-MM-DD"),
                        "avg_watch_percent": st.column_config.NumberColumn("Avg Watch %", format="%.1f%%"),
                        "total_hours": st.column_config.NumberColumn("Total Hours", format="%.1fh")
                    }
                )

                utils.create_download_csv_button(
                    performance_df,
                    f"video_performance_{datetime.now().strftime('%Y%m%d')}.csv"
                )

                # Performance scatter plot
                if len(performance_df) > 1:
                    st.subheader("Plays vs Watch Percentage")
                    fig = px.scatter(
                        performance_df,
                        x='total_plays',
                        y='avg_watch_percent',
                        size='unique_viewers',
                        color='channel',
                        hover_data=['title', 'total_hours'],
                        labels={
                            'total_plays': 'Total Plays',
                            'avg_watch_percent': 'Avg Watch %',
                            'unique_viewers': 'Unique Viewers'
                        }
                    )
                    fig.update_layout(height=500)
                    st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No performance data available")

            st.divider()

            # =================================================================
            # SECTION F: Watch Completion Analysis
            # =================================================================
            st.header("⏱️ Watch Completion Analysis")

            with utils.show_loading_spinner("Loading completion analysis..."):
                completion_df = load_completion_analysis(conn, date_filter)

            if completion_df is not None and not completion_df.empty:
                col1, col2 = st.columns(2)

                with col1:
                    st.subheader("Completion Distribution")
                    st.dataframe(
                        completion_df,
                        use_container_width=True,
                        hide_index=True
                    )

                with col2:
                    st.subheader("Viewer Distribution")
                    fig = px.pie(
                        completion_df,
                        values='viewer_count',
                        names='completion_range',
                        color_discrete_sequence=px.colors.sequential.Blues_r
                    )
                    fig.update_layout(height=400)
                    st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No completion data available")

            st.divider()

            # =================================================================
            # BONUS: Channel Performance
            # =================================================================
            st.header("📺 Channel Performance")

            with utils.show_loading_spinner("Loading channel performance..."):
                channel_df = load_channel_performance(conn, date_filter)

            if channel_df is not None and not channel_df.empty:
                col1, col2 = st.columns([1, 1])

                with col1:
                    st.subheader("Performance by Channel")
                    st.dataframe(
                        channel_df,
                        use_container_width=True,
                        hide_index=True
                    )

                with col2:
                    st.subheader("Plays by Channel")
                    fig = px.bar(
                        channel_df,
                        x='channel',
                        y='total_plays',
                        color='avg_watch_percent',
                        color_continuous_scale='Teal',
                        labels={'total_plays': 'Total Plays', 'channel': 'Channel'}
                    )
                    fig.update_layout(height=400)
                    st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No channel data available")

    except Exception as e:
        logger.error(f"Dashboard error: {str(e)}", exc_info=True)
        utils.display_error_message("general", f"An error occurred: {str(e)}")

    # Footer
    st.divider()
    st.markdown(
        """
        <div style='text-align: center; color: #666; padding: 20px;'>
            <p>🎬 Wistia Video Analytics Dashboard | Built with Streamlit & AWS Redshift</p>
            <p><small>Data refreshes every 5 minutes | Last loaded: {}</small></p>
        </div>
        """.format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
