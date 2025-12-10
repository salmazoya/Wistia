"""
Wistia API Client Module
Handles authentication, API calls, pagination, and error handling for Wistia Stats API
"""

import requests
import time
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from requests.exceptions import RequestException, Timeout, ConnectionError
from enum import Enum

logger = logging.getLogger(__name__)


class WistiaEndpoint(Enum):
    """Wistia API endpoints"""
    STATS_MEDIA = "https://api.wistia.com/v1/stats/medias/{media_id}.json"
    STATS_VISITOR = "https://api.wistia.com/v1/stats/visitors/{media_id}.json"


class WistiaAPIClient:
    """
    Client for interacting with Wistia Stats API
    
    Features:
    - Bearer token authentication
    - Automatic pagination handling
    - Exponential backoff retry logic
    - Incremental data fetching based on timestamps
    - Comprehensive error handling and logging
    """
    
    def __init__(self, api_token: str, max_retries: int = 3, timeout: int = 30):
        """
        Initialize Wistia API client
        
        Args:
            api_token: Bearer token for authentication
            max_retries: Maximum retry attempts for failed requests
            timeout: Request timeout in seconds
        """
        self.api_token = api_token
        self.max_retries = max_retries
        self.timeout = timeout
        self.session = requests.Session()
        self._setup_session()
        
    def _setup_session(self):
        """Configure requests session with default headers"""
        self.session.headers.update({
            "Authorization": f"Bearer {self.api_token}",
            "Accept": "application/json",
            "User-Agent": "Wistia-Analytics-Pipeline/1.0"
        })
        
    def test_connection(self) -> bool:
        """
        Test API connection and authentication
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Use a known endpoint to test
            response = self.session.get(
                "https://api.wistia.com/v1/account.json",
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                logger.info("✅ Wistia API connection successful")
                return True
            elif response.status_code == 401:
                logger.error("❌ Authentication failed: Invalid API token")
                return False
            else:
                logger.error(f"❌ Unexpected status code: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Connection test failed: {str(e)}")
            return False
    
    def _exponential_backoff(self, attempt: int) -> float:
        """
        Calculate exponential backoff wait time
        
        Args:
            attempt: Current attempt number (0-indexed)
            
        Returns:
            Wait time in seconds
        """
        return (2 ** attempt) + (0.1 * attempt)
    
    def _make_request(self, url: str, params: Dict = None) -> Tuple[Optional[Dict], bool]:
        """
        Make HTTP request with exponential backoff retry logic
        
        Args:
            url: API endpoint URL
            params: Query parameters
            
        Returns:
            Tuple of (response_data, success_flag)
        """
        params = params or {}
        
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
                
                # Handle successful response
                if response.status_code == 200:
                    logger.debug(f"✅ Request successful: {url}")
                    return response.json(), True
                
                # Handle rate limiting (429)
                elif response.status_code == 429:
                    wait_time = int(response.headers.get('Retry-After', 60))
                    logger.warning(f"⏸️ Rate limited. Waiting {wait_time} seconds...")
                    time.sleep(wait_time)
                    continue
                
                # Handle authentication error
                elif response.status_code == 401:
                    logger.error("❌ Authentication failed: Invalid API token")
                    return None, False
                
                # Handle not found
                elif response.status_code == 404:
                    logger.warning(f"⚠️ Resource not found: {url}")
                    return None, False
                
                # Handle server errors (retry)
                elif response.status_code >= 500:
                    logger.warning(f"⚠️ Server error {response.status_code}, retrying...")
                    wait_time = self._exponential_backoff(attempt)
                    time.sleep(wait_time)
                    continue
                
                else:
                    logger.error(f"❌ Unexpected status {response.status_code}: {response.text}")
                    return None, False
                    
            except Timeout:
                logger.warning(f"⏱️ Request timeout (attempt {attempt + 1}/{self.max_retries})")
                if attempt < self.max_retries - 1:
                    wait_time = self._exponential_backoff(attempt)
                    time.sleep(wait_time)
                    continue
                else:
                    logger.error("❌ Max retries exceeded due to timeout")
                    return None, False
                    
            except ConnectionError as e:
                logger.warning(f"🔌 Connection error (attempt {attempt + 1}/{self.max_retries}): {str(e)}")
                if attempt < self.max_retries - 1:
                    wait_time = self._exponential_backoff(attempt)
                    time.sleep(wait_time)
                    continue
                else:
                    logger.error("❌ Max retries exceeded due to connection error")
                    return None, False
                    
            except RequestException as e:
                logger.error(f"❌ Request exception: {str(e)}")
                return None, False
                
        logger.error(f"❌ Failed to get response after {self.max_retries} attempts")
        return None, False
    
    def get_media_stats(self, media_id: str, 
                       page: int = 1, 
                       per_page: int = 100,
                       since: Optional[datetime] = None) -> Tuple[Optional[Dict], bool]:
        """
        Fetch media-level statistics for a specific video
        
        Args:
            media_id: Wistia media ID
            page: Page number for pagination (1-indexed)
            per_page: Records per page
            since: Optional datetime to fetch only recent updates
            
        Returns:
            Tuple of (response_data, success_flag)
        """
        url = WistiaEndpoint.STATS_MEDIA.value.format(media_id=media_id)
        
        params = {
            "page": page,
            "per_page": per_page
        }
        
        if since:
            # Format as ISO 8601 string
            params["since"] = since.isoformat()
        
        logger.info(f"Fetching media stats for {media_id} (page {page})")
        return self._make_request(url, params)
    
    def get_all_media_stats(self, media_id: str, 
                           per_page: int = 100,
                           since: Optional[datetime] = None) -> Tuple[List[Dict], bool]:
        """
        Fetch all media statistics with automatic pagination
        
        Args:
            media_id: Wistia media ID
            per_page: Records per page
            since: Optional datetime to fetch only recent updates
            
        Returns:
            Tuple of (list_of_records, success_flag)
        """
        all_records = []
        page = 1
        
        while True:
            data, success = self.get_media_stats(media_id, page, per_page, since)
            
            if not success or not data:
                logger.error(f"Failed to fetch media stats for {media_id}")
                return all_records, False
            
            # Extract records from response
            records = data.get("data", [])
            if not records:
                logger.info(f"✅ Fetched all media stats for {media_id} ({len(all_records)} total records)")
                return all_records, True
            
            all_records.extend(records)
            logger.info(f"Fetched page {page}: {len(records)} records")
            
            # Check if there are more pages
            pagination = data.get("pagination", {})
            if pagination.get("page", 1) >= pagination.get("pageCount", 1):
                logger.info(f"✅ Reached final page. Total records: {len(all_records)}")
                return all_records, True
            
            page += 1
    
    def get_visitor_stats(self, media_id: str,
                         page: int = 1,
                         per_page: int = 100,
                         since: Optional[datetime] = None) -> Tuple[Optional[Dict], bool]:
        """
        Fetch visitor-level statistics for a specific video
        
        Args:
            media_id: Wistia media ID
            page: Page number for pagination (1-indexed)
            per_page: Records per page
            since: Optional datetime to fetch only recent updates
            
        Returns:
            Tuple of (response_data, success_flag)
        """
        url = WistiaEndpoint.STATS_VISITOR.value.format(media_id=media_id)
        
        params = {
            "page": page,
            "per_page": per_page
        }
        
        if since:
            params["since"] = since.isoformat()
        
        logger.info(f"Fetching visitor stats for {media_id} (page {page})")
        return self._make_request(url, params)
    
    def get_all_visitor_stats(self, media_id: str,
                             per_page: int = 100,
                             since: Optional[datetime] = None) -> Tuple[List[Dict], bool]:
        """
        Fetch all visitor statistics with automatic pagination
        
        Args:
            media_id: Wistia media ID
            per_page: Records per page
            since: Optional datetime to fetch only recent updates
            
        Returns:
            Tuple of (list_of_records, success_flag)
        """
        all_records = []
        page = 1
        
        while True:
            data, success = self.get_visitor_stats(media_id, page, per_page, since)
            
            if not success or not data:
                logger.error(f"Failed to fetch visitor stats for {media_id}")
                return all_records, False
            
            # Extract records from response
            records = data.get("data", [])
            if not records:
                logger.info(f"✅ Fetched all visitor stats for {media_id} ({len(all_records)} total records)")
                return all_records, True
            
            all_records.extend(records)
            logger.info(f"Fetched page {page}: {len(records)} records")
            
            # Check if there are more pages
            pagination = data.get("pagination", {})
            if pagination.get("page", 1) >= pagination.get("pageCount", 1):
                logger.info(f"✅ Reached final page. Total records: {len(all_records)}")
                return all_records, True
            
            page += 1
    
    def close(self):
        """Close the session"""
        self.session.close()
        logger.info("API client session closed")


def main():
    """
    Test the API client
    Run with: python -m src.ingestion.wistia_api
    """
    # This is for testing purposes only
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    api_token = os.getenv("WISTIA_API_TOKEN")
    
    if not api_token:
        print("❌ WISTIA_API_TOKEN environment variable not set")
        return
    
    # Initialize client
    client = WistiaAPIClient(api_token)
    
    # Test connection
    if client.test_connection():
        print("✅ Connection test passed")
    else:
        print("❌ Connection test failed")
        return
    
    # Test media stats fetch
    media_id = "v08dlrgr7v"
    stats, success = client.get_media_stats(media_id)
    if success:
        print(f"\n✅ Media Stats Retrieved:\n{stats}")
    else:
        print(f"❌ Failed to fetch media stats")
    
    client.close()


if __name__ == "__main__":
    # Configure logging for testing
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    main()
