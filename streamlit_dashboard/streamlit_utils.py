"""
Utility Functions for Wistia Analytics Streamlit Dashboard
Helper functions for formatting, database connections, and error handling
"""

import streamlit as st
import psycopg2
import logging
from typing import Optional, Tuple
import time
from contextlib import contextmanager

logger = logging.getLogger(__name__)


def format_large_numbers(num: float) -> str:
    """
    Format large numbers with K, M, B suffixes

    Args:
        num: Number to format

    Returns:
        Formatted string (e.g., "1.2M", "5.3K")
    """
    if num is None:
        return "0"

    try:
        num = float(num)
        if num >= 1_000_000_000:
            return f"{num/1_000_000_000:.1f}B"
        elif num >= 1_000_000:
            return f"{num/1_000_000:.1f}M"
        elif num >= 1_000:
            return f"{num/1_000:.1f}K"
        else:
            return f"{num:.0f}"
    except (ValueError, TypeError):
        return "0"


def format_duration(seconds: float) -> str:
    """
    Convert seconds to human-readable duration

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted string (e.g., "5h 30m", "45m", "30s")
    """
    if seconds is None or seconds == 0:
        return "0s"

    try:
        seconds = float(seconds)
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            if minutes > 0:
                return f"{hours}h {minutes}m"
            return f"{hours}h"
        elif minutes > 0:
            if secs > 0:
                return f"{minutes}m {secs}s"
            return f"{minutes}m"
        else:
            return f"{secs}s"
    except (ValueError, TypeError):
        return "0s"


def format_percentage(value: float, decimal_places: int = 1) -> str:
    """
    Format decimal as percentage

    Args:
        value: Decimal value (0.75 or 75.0)
        decimal_places: Number of decimal places

    Returns:
        Formatted percentage string (e.g., "75.0%")
    """
    if value is None:
        return "0.0%"

    try:
        value = float(value)
        # If value is already in percentage form (>1), don't multiply
        if value > 1:
            return f"{value:.{decimal_places}f}%"
        else:
            return f"{value * 100:.{decimal_places}f}%"
    except (ValueError, TypeError):
        return "0.0%"


@contextmanager
def handle_redshift_connection(max_retries: int = 3, retry_delay: int = 2):
    """
    Context manager for Redshift connection with retry logic

    Args:
        max_retries: Maximum number of connection attempts
        retry_delay: Delay between retries in seconds

    Yields:
        Database connection object

    Raises:
        Exception: If connection fails after all retries
    """
    conn = None
    attempt = 0

    while attempt < max_retries:
        try:
            attempt += 1
            logger.info(f"Attempting Redshift connection (attempt {attempt}/{max_retries})")

            # Get connection details from Streamlit secrets
            conn = psycopg2.connect(
                host=st.secrets["redshift"]["host"],
                port=st.secrets["redshift"]["port"],
                user=st.secrets["redshift"]["user"],
                password=st.secrets["redshift"]["password"],
                database=st.secrets["redshift"]["database"],
                connect_timeout=10
            )

            logger.info("✅ Successfully connected to Redshift")
            yield conn
            break

        except psycopg2.OperationalError as e:
            logger.error(f"Connection attempt {attempt} failed: {str(e)}")
            if conn:
                conn.close()

            if attempt >= max_retries:
                logger.error("Max retries exceeded")
                raise Exception(f"Failed to connect to Redshift after {max_retries} attempts: {str(e)}")

            logger.info(f"Retrying in {retry_delay} seconds...")
            time.sleep(retry_delay)

        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            if conn:
                conn.close()
            raise

        finally:
            if conn and not conn.closed:
                conn.close()
                logger.info("Database connection closed")


def create_download_csv_button(df, filename: str, button_label: str = "📥 Download CSV"):
    """
    Create a download button for DataFrame as CSV

    Args:
        df: pandas DataFrame
        filename: Name of the downloaded file
        button_label: Label for the download button

    Returns:
        Streamlit download button
    """
    if df is None or df.empty:
        st.warning("No data available to download")
        return None

    csv = df.to_csv(index=False).encode('utf-8')

    return st.download_button(
        label=button_label,
        data=csv,
        file_name=filename,
        mime='text/csv',
        help=f"Download {filename}"
    )


def display_error_message(error_type: str = "connection", custom_message: str = None):
    """
    Display user-friendly error messages

    Args:
        error_type: Type of error (connection, query, data, general)
        custom_message: Custom error message to display
    """
    error_messages = {
        "connection": "⚠️ Unable to connect to the database. Please check your connection settings.",
        "query": "⚠️ An error occurred while fetching data. Please try again.",
        "data": "⚠️ No data available for the selected filters.",
        "general": "⚠️ An unexpected error occurred. Please contact support."
    }

    message = custom_message if custom_message else error_messages.get(error_type, error_messages["general"])

    st.error(message)
    logger.error(f"Error displayed to user: {message}")


def apply_custom_css():
    """
    Apply custom CSS styling to the Streamlit app
    """
    st.markdown("""
        <style>
        /* Main container */
        .main {
            padding: 2rem;
        }

        /* Metrics styling */
        [data-testid="stMetricValue"] {
            font-size: 2rem;
            font-weight: 600;
        }

        [data-testid="stMetricLabel"] {
            font-size: 1rem;
            color: #666;
        }

        /* Card-like sections */
        .stMarkdown {
            background-color: #f8f9fa;
            padding: 1rem;
            border-radius: 0.5rem;
            margin-bottom: 1rem;
        }

        /* Headers */
        h1 {
            color: #1f77b4;
            padding-bottom: 1rem;
            border-bottom: 2px solid #1f77b4;
        }

        h2 {
            color: #333;
            margin-top: 2rem;
            margin-bottom: 1rem;
        }

        /* Dataframe styling */
        .dataframe {
            font-size: 0.9rem;
        }

        /* Button styling */
        .stDownloadButton button {
            background-color: #1f77b4;
            color: white;
        }

        .stDownloadButton button:hover {
            background-color: #145a8c;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background-color: #f0f2f6;
        }

        /* Loading spinner */
        .stSpinner > div {
            border-color: #1f77b4 transparent transparent transparent;
        }

        /* Responsive design */
        @media (max-width: 768px) {
            .main {
                padding: 1rem;
            }

            [data-testid="stMetricValue"] {
                font-size: 1.5rem;
            }
        }
        </style>
    """, unsafe_allow_html=True)


def show_loading_spinner(message: str = "Loading data..."):
    """
    Show a loading spinner with custom message

    Args:
        message: Message to display while loading
    """
    return st.spinner(message)


def format_dataframe_for_display(df, numeric_columns: list = None, percentage_columns: list = None):
    """
    Format DataFrame for better display

    Args:
        df: pandas DataFrame
        numeric_columns: List of columns to format as numbers
        percentage_columns: List of columns to format as percentages

    Returns:
        Formatted DataFrame
    """
    if df is None or df.empty:
        return df

    df_display = df.copy()

    # Format numeric columns
    if numeric_columns:
        for col in numeric_columns:
            if col in df_display.columns:
                df_display[col] = df_display[col].apply(lambda x: f"{x:,.0f}" if pd.notna(x) else "0")

    # Format percentage columns
    if percentage_columns:
        for col in percentage_columns:
            if col in df_display.columns:
                df_display[col] = df_display[col].apply(lambda x: f"{x:.1f}%" if pd.notna(x) else "0.0%")

    return df_display


def check_data_freshness(conn, table_name: str = "fact_media_engagement") -> Optional[str]:
    """
    Check when data was last updated

    Args:
        conn: Database connection
        table_name: Name of the table to check

    Returns:
        String with last update time or None
    """
    try:
        import pandas as pd
        query = f"""
        SELECT MAX(engagement_date) as last_update
        FROM {table_name};
        """

        df = pd.read_sql_query(query, conn)
        if not df.empty and df['last_update'].iloc[0]:
            return df['last_update'].iloc[0].strftime("%Y-%m-%d")
        return None
    except Exception as e:
        logger.error(f"Error checking data freshness: {str(e)}")
        return None


def validate_date_range(start_date, end_date) -> Tuple[bool, str]:
    """
    Validate date range inputs

    Args:
        start_date: Start date
        end_date: End date

    Returns:
        Tuple of (is_valid, error_message)
    """
    if start_date > end_date:
        return False, "Start date must be before end date"

    # Check if date range is too large (e.g., > 1 year)
    delta = end_date - start_date
    if delta.days > 365:
        return False, "Date range cannot exceed 365 days"

    return True, ""


# Import pandas for format_dataframe_for_display
import pandas as pd
