"""API key resolution with layered loading strategy.

Per D-03: Priority: caller params > SQLite DB cache > env vars (.env)
Per D-04: MCP startup loads from SQLite api_keys table to memory cache
Per D-05: Tool params support optional api_keys dict override
Per D-06: When no key found from any source, returns None; tool layer returns structured error
"""
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Memory cache per D-04
_api_keys_cache: dict[str, str] = {}


def load_api_keys_cache() -> None:
    """Load API keys from SQLite api_keys table into memory cache.

    Called during MCP server startup (in lifespan).
    If SQLite is unavailable (e.g., standalone stdio mode), silently skip.
    """
    global _api_keys_cache
    try:
        from app.backend.database.connection import engine
        from app.backend.services.api_key_service import ApiKeyService
        from sqlalchemy.orm import Session

        with Session(engine) as db:
            service = ApiKeyService(db)
            _api_keys_cache = service.get_api_keys_dict()
        logger.info(f"Loaded {len(_api_keys_cache)} API keys from database")
    except Exception as e:
        logger.warning(f"Could not load API keys from database: {e}")
        # In stdio mode, database may not be available; use environment variables
        _api_keys_cache = {}


def resolve_api_key(
    provider: str,
    caller_api_keys: dict[str, str] | None = None,
    env_var_name: str = "FINANCIAL_DATASETS_API_KEY",
) -> str | None:
    """Layered API key resolution per D-03.

    Priority: caller_api_keys > _api_keys_cache > os.environ

    Args:
        provider: API provider name (maps to SQLite api_keys table provider field)
        caller_api_keys: Optional api_keys dict from call parameters per D-05
        env_var_name: Environment variable name

    Returns:
        API key string or None (caller should return structured error per D-06)
    """
    # 1. Call parameters per D-05
    if caller_api_keys:
        key = caller_api_keys.get(provider) or caller_api_keys.get(env_var_name)
        if key:
            return key

    # 2. SQLite cache per D-04
    if provider in _api_keys_cache:
        return _api_keys_cache[provider]

    # 3. Environment variable
    return os.environ.get(env_var_name)
