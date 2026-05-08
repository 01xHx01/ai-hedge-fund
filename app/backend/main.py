from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import logging
import contextlib
import os

from app.backend.routes import api_router
from app.backend.database.connection import engine
from app.backend.database.models import Base
from app.backend.services.ollama_service import ollama_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def combined_lifespan(app: FastAPI):
    """Combined lifespan: FastAPI startup + MCP session manager per MCORE-02.

    Merged from:
    - Old @app.on_event("startup") for Ollama check
    - MCP session_manager.run() for MCP protocol
    - API keys cache loading per D-04
    """
    async with contextlib.AsyncExitStack() as stack:
        # 1. MCP session manager
        from src.mcp_server.server import mcp
        await stack.enter_async_context(mcp.session_manager.run())

        # 2. Create database tables (idempotent)
        Base.metadata.create_all(bind=engine)

        # 3. Load API keys cache per D-04
        from src.mcp_server.api_keys import load_api_keys_cache
        load_api_keys_cache()

        # 4. Check Ollama availability (original startup logic)
        try:
            logger.info("Checking Ollama availability...")
            status = await ollama_service.check_ollama_status()

            if status["installed"]:
                if status["running"]:
                    logger.info(f"Ollama is installed and running at {status['server_url']}")
                    if status["available_models"]:
                        logger.info(f"Available models: {', '.join(status['available_models'])}")
                    else:
                        logger.info("No models are currently downloaded")
                else:
                    logger.info("Ollama is installed but not running")
                    logger.info("You can start it from the Settings page or manually with 'ollama serve'")
            else:
                logger.info("Ollama is not installed. Install it to use local models.")
                logger.info("Visit https://ollama.com to download and install Ollama")

        except Exception as e:
            logger.warning(f"Could not check Ollama status: {e}")
            logger.info("Ollama integration is available if you install it later")

        yield  # App is running


app = FastAPI(
    title="AI Hedge Fund API",
    description="Backend API for AI Hedge Fund",
    version="0.1.0",
    lifespan=combined_lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routes
app.include_router(api_router)

# Register MCP Streamable HTTP route directly (not mount) per MCORE-01
# streamable_http_app() creates a Starlette app with internal /mcp route.
# Using mount("/mcp", ...) would create /mcp/mcp — instead, extract the route
# and register it directly on FastAPI so the endpoint is at /mcp as expected.
from src.mcp_server.server import mcp_app
for route in mcp_app.routes:
    app.routes.insert(0, route)

# Mount frontend static files (production mode only, per D-03)
# StaticFiles must be mounted AFTER all API routes and MCP mount to avoid intercepting API requests
frontend_dist = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(frontend_dist):
    # Mount static assets (JS, CSS, images)
    assets_dir = os.path.join(frontend_dist, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="static-assets")

    # SPA fallback: serve index.html for all unmatched routes
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = os.path.join(frontend_dist, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(frontend_dist, "index.html"))
