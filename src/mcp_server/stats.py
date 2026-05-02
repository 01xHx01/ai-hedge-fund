"""Analyst performance statistics recording service. Per D-02."""
import asyncio
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


async def record_analyst_call(analyst_id: str, signal: str, confidence: float, ticker: str) -> None:
    """Async fire-and-forget: record analyst call stats to SQLite. Per D-02."""
    try:
        await asyncio.to_thread(_record_sync, analyst_id, signal, confidence, ticker)
    except Exception as e:
        logger.warning(f"Failed to record analyst stats: {e}")


def _record_sync(analyst_id: str, signal: str, confidence: float, ticker: str) -> None:
    """Synchronous SQLite upsert. Runs in thread pool via asyncio.to_thread."""
    from app.backend.database.connection import SessionLocal
    from app.backend.database.models import AnalystStats

    with SessionLocal() as db:
        stats = db.query(AnalystStats).filter_by(analyst_id=analyst_id).first()
        if stats is None:
            stats = AnalystStats(
                analyst_id=analyst_id,
                total_calls=0,
                bullish_calls=0,
                bearish_calls=0,
                neutral_calls=0,
                total_confidence=0.0,
            )
            db.add(stats)
        stats.total_calls += 1
        if signal == "bullish":
            stats.bullish_calls += 1
        elif signal == "bearish":
            stats.bearish_calls += 1
        else:
            stats.neutral_calls += 1
        stats.total_confidence += confidence
        stats.last_called_at = datetime.now(timezone.utc)
        db.commit()


def get_analyst_stats(analyst_id: str) -> dict:
    """Get computed stats for an analyst. Returns zeros/None if no data."""
    from app.backend.database.connection import SessionLocal
    from app.backend.database.models import AnalystStats

    try:
        with SessionLocal() as db:
            stats = db.query(AnalystStats).filter_by(analyst_id=analyst_id).first()
            if stats is None:
                return {"total_calls": 0, "bullish_rate": 0.0, "avg_confidence": 0.0, "last_called_at": None}
            bullish_rate = stats.bullish_calls / stats.total_calls if stats.total_calls > 0 else 0.0
            avg_confidence = stats.total_confidence / stats.total_calls if stats.total_calls > 0 else 0.0
            return {
                "total_calls": stats.total_calls,
                "bullish_rate": round(bullish_rate, 4),
                "avg_confidence": round(avg_confidence, 2),
                "last_called_at": stats.last_called_at.isoformat() if stats.last_called_at else None,
            }
    except Exception as e:
        logger.warning(f"Could not read analyst stats: {e}")
        return {"total_calls": 0, "bullish_rate": 0.0, "avg_confidence": 0.0, "last_called_at": None}
