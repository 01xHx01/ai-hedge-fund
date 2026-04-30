"""Shared test fixtures for MCP server tests."""
import os

import pytest
from unittest.mock import patch
from mcp.server.fastmcp import FastMCP


@pytest.fixture
def mock_api_key():
    """Provide a mock API key for testing."""
    return "test-financial-api-key-12345"


@pytest.fixture
def mock_env_api_key(mock_api_key):
    """Set FINANCIAL_DATASETS_API_KEY in environment."""
    with patch.dict(os.environ, {"FINANCIAL_DATASETS_API_KEY": mock_api_key}):
        yield mock_api_key


@pytest.fixture
def mcp_instance():
    """Create a fresh FastMCP instance for testing."""
    return FastMCP("Test Server", stateless_http=True, json_response=True)


@pytest.fixture
def mock_agent_state():
    """Create a minimal AgentState for testing."""
    return {
        "messages": [],
        "data": {
            "tickers": ["AAPL"],
            "portfolio": {"cash": 100000.0, "positions": {}},
            "start_date": "2024-01-01",
            "end_date": "2024-03-01",
            "analyst_signals": {},
        },
        "metadata": {
            "show_reasoning": False,
            "model_name": "gpt-4.1",
            "model_provider": "OpenAI",
        },
    }
