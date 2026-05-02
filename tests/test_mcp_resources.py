"""Tests for MCP Resources and analyst stats.

Covers:
  - RSRC-01: analyst://{analyst_id} resource returns analyst profile with stats
  - RSRC-02: analysts://list resource returns all 19 analysts with full details
  - D-02: Performance stats recording and retrieval via SQLite
"""
import sys
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock, PropertyMock

import pytest
from mcp.server.fastmcp import FastMCP


# Stub out heavy dependencies to prevent numpy/pandas import crashes.
# Must be created before any test imports trigger the chain.
_src_tools_api_mock = MagicMock()

_AGENT_MOCKS = {}
for _mod_name in [
    "src.agents.aswath_damodaran",
    "src.agents.ben_graham",
    "src.agents.bill_ackman",
    "src.agents.cathie_wood",
    "src.agents.charlie_munger",
    "src.agents.michael_burry",
    "src.agents.mohnish_pabrai",
    "src.agents.nassim_taleb",
    "src.agents.peter_lynch",
    "src.agents.phil_fisher",
    "src.agents.rakesh_jhunjhunwala",
    "src.agents.stanley_druckenmiller",
    "src.agents.warren_buffett",
    "src.agents.technicals",
    "src.agents.fundamentals",
    "src.agents.valuation",
    "src.agents.sentiment",
    "src.agents.news_sentiment",
    "src.agents.growth_agent",
    "src.agents.portfolio_manager",
]:
    _AGENT_MOCKS[_mod_name] = MagicMock()


@pytest.fixture(autouse=True)
def _mock_heavy_deps():
    """Auto-mock heavy dependencies to prevent numpy/pandas import crashes."""
    mocks = {
        "src.tools.api": _src_tools_api_mock,
        "src.agents.risk_manager": MagicMock(),
        "src.utils.progress": MagicMock(),
        "src.utils.display": MagicMock(),
        "src.utils.visualize": MagicMock(),
        "src.cli.input": MagicMock(),
        "src.main": MagicMock(),
    }
    mocks.update(_AGENT_MOCKS)
    with patch.dict(sys.modules, mocks):
        yield


# --- Task 1: AnalystStats ORM + stats recording service tests ---


class TestAnalystStats:
    """Tests for AnalystStats ORM model and stats recording service (D-02)."""

    def test_analyst_stats_model_has_correct_columns(self):
        """AnalystStats model has correct columns: analyst_id PK, total_calls,
        bullish_calls, bearish_calls, neutral_calls, total_confidence, last_called_at."""
        from app.backend.database.models import AnalystStats

        # Check table name
        assert AnalystStats.__tablename__ == "analyst_stats"

        # Check columns exist on the model
        cols = {c.name: c for c in AnalystStats.__table__.columns}
        assert "analyst_id" in cols
        assert "total_calls" in cols
        assert "bullish_calls" in cols
        assert "bearish_calls" in cols
        assert "neutral_calls" in cols
        assert "total_confidence" in cols
        assert "last_called_at" in cols

        # Check primary key
        assert cols["analyst_id"].primary_key is True

    def test_record_analyst_call_creates_new_analyst(self):
        """record_analyst_call() creates a new row for a new analyst (upsert)."""
        from src.mcp_server.stats import _record_sync

        mock_session = MagicMock()
        mock_session.__enter__ = MagicMock(return_value=mock_session)
        mock_session.__exit__ = MagicMock(return_value=False)
        mock_query = MagicMock()
        mock_session.query.return_value = mock_query
        mock_query.filter_by.return_value.first.return_value = None

        with patch("app.backend.database.connection.SessionLocal", return_value=mock_session):
            _record_sync("warren_buffett", "bullish", 85.0, "AAPL")

        # Should have added a new stats object
        mock_session.add.assert_called_once()
        added_obj = mock_session.add.call_args[0][0]
        assert added_obj.analyst_id == "warren_buffett"
        mock_session.commit.assert_called_once()

    def test_record_analyst_call_increments_existing_analyst(self):
        """record_analyst_call() increments counters for an existing analyst."""
        from src.mcp_server.stats import _record_sync

        # Create a mock existing stats object
        mock_stats = MagicMock()
        mock_stats.total_calls = 5
        mock_stats.bullish_calls = 3
        mock_stats.bearish_calls = 1
        mock_stats.neutral_calls = 1
        mock_stats.total_confidence = 350.0

        mock_session = MagicMock()
        mock_session.__enter__ = MagicMock(return_value=mock_session)
        mock_session.__exit__ = MagicMock(return_value=False)
        mock_query = MagicMock()
        mock_session.query.return_value = mock_query
        mock_query.filter_by.return_value.first.return_value = mock_stats

        with patch("app.backend.database.connection.SessionLocal", return_value=mock_session):
            _record_sync("warren_buffett", "bullish", 75.0, "AAPL")

        # Should NOT have added a new object
        mock_session.add.assert_not_called()
        # Counters should be incremented
        assert mock_stats.total_calls == 6
        assert mock_stats.bullish_calls == 4
        assert mock_stats.total_confidence == 425.0
        mock_session.commit.assert_called_once()

    def test_record_analyst_call_fire_and_forget(self):
        """record_analyst_call() is fire-and-forget - does not raise exceptions."""
        from src.mcp_server.stats import record_analyst_call
        import asyncio

        # Make the underlying sync function raise an exception
        with patch("src.mcp_server.stats._record_sync", side_effect=Exception("DB down")):
            # Should not raise
            result = asyncio.get_event_loop().run_until_complete(
                record_analyst_call("warren_buffett", "bullish", 85.0, "AAPL")
            )
            # Fire-and-forget returns None
            assert result is None

    def test_get_analyst_stats_returns_computed_dict(self):
        """get_analyst_stats() returns dict with total_calls, bullish_rate,
        avg_confidence, last_called_at computed from DB row."""
        from src.mcp_server.stats import get_analyst_stats

        now = datetime(2026, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
        mock_stats = MagicMock()
        mock_stats.total_calls = 10
        mock_stats.bullish_calls = 7
        mock_stats.bearish_calls = 2
        mock_stats.neutral_calls = 1
        mock_stats.total_confidence = 750.0
        mock_stats.last_called_at = now

        mock_session = MagicMock()
        mock_session.__enter__ = MagicMock(return_value=mock_session)
        mock_session.__exit__ = MagicMock(return_value=False)
        mock_query = MagicMock()
        mock_session.query.return_value = mock_query
        mock_query.filter_by.return_value.first.return_value = mock_stats

        with patch("app.backend.database.connection.SessionLocal", return_value=mock_session):
            result = get_analyst_stats("warren_buffett")

        assert result["total_calls"] == 10
        assert result["bullish_rate"] == 0.7  # 7/10
        assert result["avg_confidence"] == 75.0  # 750/10
        assert result["last_called_at"] == now.isoformat()

    def test_get_analyst_stats_returns_zeros_for_no_data(self):
        """get_analyst_stats() returns zeros/None for analyst with no stats."""
        from src.mcp_server.stats import get_analyst_stats

        mock_session = MagicMock()
        mock_session.__enter__ = MagicMock(return_value=mock_session)
        mock_session.__exit__ = MagicMock(return_value=False)
        mock_query = MagicMock()
        mock_session.query.return_value = mock_query
        mock_query.filter_by.return_value.first.return_value = None

        with patch("app.backend.database.connection.SessionLocal", return_value=mock_session):
            result = get_analyst_stats("unknown_analyst")

        assert result["total_calls"] == 0
        assert result["bullish_rate"] == 0.0
        assert result["avg_confidence"] == 0.0
        assert result["last_called_at"] is None
