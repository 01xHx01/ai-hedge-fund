"""Health check routes. Per D-09: REST endpoint for ops/container probes."""
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import asyncio
import json

router = APIRouter()


@router.get("/")
async def root():
    return {"message": "Welcome to AI Hedge Fund API"}


@router.get("/ping")
async def ping():
    async def event_generator():
        for i in range(5):
            # Create a JSON object for each ping
            data = {"ping": f"ping {i+1}/5", "timestamp": i + 1}

            # Format as SSE
            yield f"data: {json.dumps(data)}\n\n"

            # Wait 1 second
            await asyncio.sleep(1)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/health")
async def health_endpoint():
    """Health check endpoint. Per D-08/D-09: mid-depth check."""
    from src.mcp_server.health import check_health
    status = await check_health()
    return {
        "status": status.status,
        "checks": {
            "mcp_session": status.mcp_session,
            "api_keys_configured": status.api_keys_configured,
            "sqlite_reachable": status.sqlite_reachable,
        },
        "details": status.details,
    }
