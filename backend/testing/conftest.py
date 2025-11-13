"""Pytest configuration and fixtures."""

import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture(autouse=True)
def mock_settings():
    """Mock settings to avoid validation errors during tests."""
    mock_settings = MagicMock()
    mock_settings.gemini_api_key = "test-api-key"
    mock_settings.telegram_client_token = "test-telegram-token"
    mock_settings.telegram_admin_token = "test-admin-token"
    mock_settings.db_url = "test-db-url"
    mock_settings.redis_url = "test-redis-url"
    
    with patch("backend.core.gemini_agent.get_settings", return_value=mock_settings):
        yield mock_settings