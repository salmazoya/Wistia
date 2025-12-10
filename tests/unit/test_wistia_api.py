"""
Unit tests for Wistia API Client
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import requests
from requests.exceptions import Timeout, ConnectionError as RequestsConnectionError

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.ingestion.wistia_api import WistiaAPIClient, WistiaEndpoint


@pytest.mark.unit
class TestWistiaAPIClient:
    """Test suite for WistiaAPIClient"""

    def test_initialization(self, mock_api_token):
        """Test client initialization"""
        client = WistiaAPIClient(mock_api_token, max_retries=3, timeout=30)

        assert client.api_token == mock_api_token
        assert client.max_retries == 3
        assert client.timeout == 30
        assert client.session is not None
        assert client.session.headers["Authorization"] == f"Bearer {mock_api_token}"

    def test_session_headers(self, mock_api_token):
        """Test that session headers are correctly set"""
        client = WistiaAPIClient(mock_api_token)

        assert "Authorization" in client.session.headers
        assert "Bearer" in client.session.headers["Authorization"]
        assert "Accept" in client.session.headers
        assert client.session.headers["Accept"] == "application/json"
        assert "User-Agent" in client.session.headers

    @patch('requests.Session.get')
    def test_connection_success(self, mock_get, mock_api_token):
        """Test successful API connection"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        client = WistiaAPIClient(mock_api_token)
        result = client.test_connection()

        assert result is True
        mock_get.assert_called_once()

    @patch('requests.Session.get')
    def test_connection_unauthorized(self, mock_get, mock_api_token):
        """Test unauthorized API connection (401)"""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_get.return_value = mock_response

        client = WistiaAPIClient(mock_api_token)
        result = client.test_connection()

        assert result is False

    @patch('requests.Session.get')
    def test_connection_timeout(self, mock_get, mock_api_token):
        """Test connection timeout"""
        mock_get.side_effect = Timeout()

        client = WistiaAPIClient(mock_api_token)
        result = client.test_connection()

        assert result is False

    def test_exponential_backoff(self, mock_api_token):
        """Test exponential backoff calculation"""
        client = WistiaAPIClient(mock_api_token)

        wait_0 = client._exponential_backoff(0)
        wait_1 = client._exponential_backoff(1)
        wait_2 = client._exponential_backoff(2)

        assert wait_0 == 1.0  # 2^0 + 0.1*0
        assert wait_1 == 2.1  # 2^1 + 0.1*1
        assert wait_2 == 4.2  # 2^2 + 0.1*2

    @patch('requests.Session.get')
    def test_make_request_success(self, mock_get, mock_api_token):
        """Test successful API request"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": "test"}
        mock_get.return_value = mock_response

        client = WistiaAPIClient(mock_api_token)
        data, success = client._make_request("https://api.wistia.com/test")

        assert success is True
        assert data == {"data": "test"}

    @patch('requests.Session.get')
    def test_make_request_rate_limit(self, mock_get, mock_api_token):
        """Test rate limiting (429) with retry"""
        mock_response_429 = Mock()
        mock_response_429.status_code = 429
        mock_response_429.headers = {"Retry-After": "1"}

        mock_response_200 = Mock()
        mock_response_200.status_code = 200
        mock_response_200.json.return_value = {"data": "test"}

        mock_get.side_effect = [mock_response_429, mock_response_200]

        client = WistiaAPIClient(mock_api_token)
        with patch('time.sleep'):  # Skip actual sleep
            data, success = client._make_request("https://api.wistia.com/test")

        assert success is True
        assert data == {"data": "test"}

    @patch('requests.Session.get')
    def test_make_request_not_found(self, mock_get, mock_api_token):
        """Test 404 Not Found response"""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response

        client = WistiaAPIClient(mock_api_token)
        data, success = client._make_request("https://api.wistia.com/test")

        assert success is False
        assert data is None

    @patch('requests.Session.get')
    def test_make_request_server_error_retry(self, mock_get, mock_api_token):
        """Test server error (500) with retry"""
        mock_response_500 = Mock()
        mock_response_500.status_code = 500

        mock_response_200 = Mock()
        mock_response_200.status_code = 200
        mock_response_200.json.return_value = {"data": "test"}

        mock_get.side_effect = [mock_response_500, mock_response_200]

        client = WistiaAPIClient(mock_api_token, max_retries=2)
        with patch('time.sleep'):
            data, success = client._make_request("https://api.wistia.com/test")

        assert success is True

    @patch('requests.Session.get')
    def test_get_media_stats(self, mock_get, mock_api_token, mock_media_id, mock_media_stats_response):
        """Test fetching media stats"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_media_stats_response
        mock_get.return_value = mock_response

        client = WistiaAPIClient(mock_api_token)
        data, success = client.get_media_stats(mock_media_id, page=1, per_page=100)

        assert success is True
        assert "data" in data
        assert len(data["data"]) == 2

    @patch('requests.Session.get')
    def test_get_media_stats_with_since(self, mock_get, mock_api_token, mock_media_id, mock_media_stats_response):
        """Test fetching media stats with since parameter"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_media_stats_response
        mock_get.return_value = mock_response

        client = WistiaAPIClient(mock_api_token)
        since = datetime(2024, 1, 1, 0, 0, 0)
        data, success = client.get_media_stats(mock_media_id, since=since)

        assert success is True
        # Verify since parameter was passed
        call_args = mock_get.call_args
        assert "since" in call_args[1]["params"]

    @patch('requests.Session.get')
    def test_get_all_media_stats_single_page(self, mock_get, mock_api_token, mock_media_id, mock_media_stats_response):
        """Test fetching all media stats (single page)"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_media_stats_response
        mock_get.return_value = mock_response

        client = WistiaAPIClient(mock_api_token)
        records, success = client.get_all_media_stats(mock_media_id)

        assert success is True
        assert len(records) == 2

    @patch('requests.Session.get')
    def test_get_all_media_stats_multiple_pages(self, mock_get, mock_api_token, mock_media_id):
        """Test fetching all media stats with pagination"""
        # First page
        page1_response = {
            "data": [{"id": "1"}, {"id": "2"}],
            "pagination": {"page": 1, "pageCount": 2, "perPage": 2, "total": 4}
        }

        # Second page
        page2_response = {
            "data": [{"id": "3"}, {"id": "4"}],
            "pagination": {"page": 2, "pageCount": 2, "perPage": 2, "total": 4}
        }

        mock_response1 = Mock()
        mock_response1.status_code = 200
        mock_response1.json.return_value = page1_response

        mock_response2 = Mock()
        mock_response2.status_code = 200
        mock_response2.json.return_value = page2_response

        mock_get.side_effect = [mock_response1, mock_response2]

        client = WistiaAPIClient(mock_api_token)
        records, success = client.get_all_media_stats(mock_media_id)

        assert success is True
        assert len(records) == 4

    @patch('requests.Session.get')
    def test_get_visitor_stats(self, mock_get, mock_api_token, mock_media_id, mock_visitor_stats_response):
        """Test fetching visitor stats"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_visitor_stats_response
        mock_get.return_value = mock_response

        client = WistiaAPIClient(mock_api_token)
        data, success = client.get_visitor_stats(mock_media_id)

        assert success is True
        assert "data" in data
        assert len(data["data"]) == 2

    @patch('requests.Session.get')
    def test_get_all_visitor_stats(self, mock_get, mock_api_token, mock_media_id, mock_visitor_stats_response):
        """Test fetching all visitor stats"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_visitor_stats_response
        mock_get.return_value = mock_response

        client = WistiaAPIClient(mock_api_token)
        records, success = client.get_all_visitor_stats(mock_media_id)

        assert success is True
        assert len(records) == 2

    @patch('requests.Session.get')
    def test_get_all_media_stats_empty_response(self, mock_get, mock_api_token, mock_media_id, mock_empty_response):
        """Test fetching media stats with empty response"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_empty_response
        mock_get.return_value = mock_response

        client = WistiaAPIClient(mock_api_token)
        records, success = client.get_all_media_stats(mock_media_id)

        assert success is True
        assert len(records) == 0

    def test_close_session(self, mock_api_token):
        """Test closing the session"""
        client = WistiaAPIClient(mock_api_token)
        client.close()

        # Session should be closed (no exception should be raised)
        assert True
