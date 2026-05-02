"""Shared fixtures for MCP transport integration tests."""
import os
import pytest
from unittest.mock import patch


@pytest.fixture
def mock_env_api_key():
    """Provide mock API key for integration tests."""
    with patch.dict(os.environ, {"FINANCIAL_DATASETS_API_KEY": "test-key-for-integration"}):
        yield "test-key-for-integration"
