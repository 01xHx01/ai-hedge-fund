# Docker Setup - AI Hedge Fund MCP Server

## Quick Start (Development)

```bash
# Build and start development environment
docker compose -f docker/docker-compose.dev.yml up --build

# Access:
# - FastAPI REST API: http://localhost:8000
# - MCP Streamable HTTP: http://localhost:8000/mcp/
# - Vite Frontend (dev): http://localhost:5173
```

## Development Mode (Dual Hot-Reload)

> **Note:** Development mode uses `docker/Dockerfile.dev` which includes Node.js for Vite hot-reload.
> Production builds use `docker/Dockerfile` which is smaller (no Node.js in runtime).

```bash
# Start with hot-reload for both Python backend and React frontend
docker compose -f docker/docker-compose.dev.yml up

# With Ollama (local LLM support)
docker compose -f docker/docker-compose.dev.yml --profile embedded-ollama up
```

## Sample Agent (Cross-Container MCP Demo)

```bash
# Start MCP server + sample agent
docker compose -f docker/docker-compose.dev.yml --profile demo up

# Watch sample-agent logs to see MCP discovery + tool call
docker compose -f docker/docker-compose.dev.yml --profile demo logs sample-agent
```

## VSCode Remote Container

1. Open project in VSCode
2. Install "Dev Containers" extension
3. Run "Dev Containers: Reopen in Container" command
4. VSCode will use `docker/docker-compose.dev.yml` automatically

## Production Build

```bash
# Build production image
docker build -f docker/Dockerfile -t ai-hedge-fund .

# Run production container
docker run -p 8000:8000 -v $(pwd)/.env:/app/.env ai-hedge-fund
```

## CLI Mode (Legacy)

```bash
# Original CLI mode preserved in docker-compose.yml
docker compose run hedge-fund python src/main.py --ticker AAPL,MSFT,NVDA
```

## Architecture

- **Single container**: MCP server + FastAPI + React frontend
- **Multi-stage build**: Node.js (frontend build) -> Python 3.11 (runtime)
- **Non-root user**: Container runs as `appuser` (UID 10001)
- **Docker network**: `hedge-fund-net` bridge network for cross-container communication
