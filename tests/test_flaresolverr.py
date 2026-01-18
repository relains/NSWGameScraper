"""Test FlareSolverr client."""

import pytest
from unittest.mock import Mock, patch
from app.services.flaresolverr_client import FlareSolverrClient
from app.utils import FlareSolverrException, TimeoutException


@pytest.fixture
def flaresolverr_client():
    """Create FlareSolverr client instance."""
    return FlareSolverrClient("http://localhost:8191")


def test_health_check_success(flaresolverr_client):
    """Test health check when service is available."""
    with patch("requests.get") as mock_get:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response
        
        result = flaresolverr_client.health_check()
        assert result is True


def test_health_check_failure(flaresolverr_client):
    """Test health check when service is unavailable."""
    with patch("requests.get") as mock_get:
        mock_get.side_effect = Exception("Connection failed")
        
        result = flaresolverr_client.health_check()
        assert result is False


def test_create_session_success(flaresolverr_client):
    """Test successful session creation."""
    with patch("requests.post") as mock_post:
        mock_response = Mock()
        mock_response.json.return_value = {"success": True}
        mock_post.return_value = mock_response
        
        session_id = flaresolverr_client.create_session("test_session")
        assert session_id == "test_session"
        assert "test_session" in flaresolverr_client.sessions


def test_create_session_failure(flaresolverr_client):
    """Test failed session creation."""
    with patch("requests.post") as mock_post:
        mock_response = Mock()
        mock_response.json.return_value = {"success": False, "message": "Failed"}
        mock_post.return_value = mock_response
        
        with pytest.raises(FlareSolverrException):
            flaresolverr_client.create_session("test_session")
