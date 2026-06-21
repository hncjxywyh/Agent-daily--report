"""FastAPI server for Daily Report Agent GUI.

Wraps the existing Engine API as HTTP + WebSocket endpoints.
Started by Electron main process as a subprocess.
"""

import os
import sys
from typing import Optional, Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .engine import Engine
from .utils.config_manager import ConfigManager

app = FastAPI(title="Daily Report Agent API", version="1.0.0")

# CORS for development (Vite dev server on different port)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Default config path - can be overridden via env
CONFIG_PATH = os.environ.get("DRA_CONFIG_PATH", "./config/config.yaml")


def _get_engine() -> Engine:
    """Create Engine instance with current config."""
    return Engine(CONFIG_PATH)


class ConfigUpdate(BaseModel):
    ai: Optional[Dict[str, Any]] = None
    report: Optional[Dict[str, Any]] = None
    git: Optional[Dict[str, Any]] = None


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/api/config")
async def get_config():
    """Get current configuration."""
    manager = ConfigManager(CONFIG_PATH)
    return {
        "ai": manager.get_ai_config(),
        "report": manager.get_report_config(),
        "git": manager.get_git_config(),
    }


@app.put("/api/config")
async def update_config(update: ConfigUpdate):
    """Update configuration and write back to yaml."""
    manager = ConfigManager(CONFIG_PATH)
    if update.ai is not None:
        manager.config["ai"] = update.ai
    if update.report is not None:
        manager.config["report"] = update.report
    if update.git is not None:
        manager.config["git"] = update.git
    manager.save_config(CONFIG_PATH)
    return {"status": "saved"}


@app.get("/api/providers")
async def get_providers():
    """List available AI providers."""
    manager = ConfigManager(CONFIG_PATH)
    ai_config = manager.get_ai_config()
    return {
        "default": ai_config.get("default_provider", "openai"),
        "providers": list(ai_config.get("providers", {}).keys()),
    }


def main():
    """Run server with uvicorn. Outputs SERVER_PORT to stdout for Electron."""
    import uvicorn
    import asyncio

    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    server = uvicorn.Server(config)

    original_startup = server.startup

    async def startup_with_port():
        await original_startup()
        sockets = server.server.sockets
        if sockets:
            port = sockets[0].getsockname()[1]
            print(f"SERVER_PORT={port}", flush=True)

    server.startup = startup_with_port
    asyncio.run(server.serve())


if __name__ == "__main__":
    main()
