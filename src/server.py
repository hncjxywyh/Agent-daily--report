"""FastAPI server for Daily Report Agent GUI.

Wraps the existing Engine API as HTTP + WebSocket endpoints.
Started by Electron main process as a subprocess.
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .engine import Engine
from .extractors.git_extractor import GitExtractor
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


@app.get("/api/commits")
async def get_commits(
    repo: str,
    from_date: str = Query(..., alias="from"),
    to_date: str = Query(..., alias="to"),
):
    """Dry-run: extract commits without calling AI.

    Args:
        repo: Path to Git repository
        from_date: Start date (YYYY-MM-DD), query param name is 'from'
        to_date: End date (YYYY-MM-DD), query param name is 'to'
    """
    try:
        from_dt = datetime.strptime(from_date, "%Y-%m-%d")
        to_dt = datetime.strptime(to_date, "%Y-%m-%d")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {e}")

    try:
        manager = ConfigManager(CONFIG_PATH)
        git_config = manager.get_git_config()
        git_extractor = GitExtractor(
            repo,
            max_commits=git_config.get("max_commits", 100),
            include_merge_commits=git_config.get("include_merge_commits", False),
            default_branch=git_config.get("default_branch"),
        )
        commits = git_extractor.extract_commits(
            from_dt, to_dt,
            max_commits=git_config.get("max_commits", 100),
            include_merge_commits=git_config.get("include_merge_commits", False),
        )
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {
        "commits": [
            {
                "time": c.timestamp.strftime("%H:%M"),
                "message": c.message[:200],
                "author": c.author,
            }
            for c in commits
        ]
    }


@app.get("/api/reports")
async def list_reports(dir: str = "./reports"):
    """List historical report files in the specified directory."""
    report_dir = Path(dir)
    if not report_dir.exists():
        return {"reports": []}

    reports = []
    for entry in sorted(report_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True):
        stat = entry.stat()
        reports.append({
            "name": entry.name,
            "path": str(entry),
            "mtime": stat.st_mtime,
            "size": stat.st_size,
        })
    return {"reports": reports}


@app.get("/api/reports/{name}")
async def get_report(name: str, dir: str = "./reports"):
    """Read content of a specific report file.

    Uses os.path.basename to prevent path traversal.
    """
    safe_name = os.path.basename(name)
    report_path = Path(dir) / safe_name
    if not report_path.exists() or not report_path.is_file():
        raise HTTPException(status_code=404, detail=f"Report not found: {safe_name}")

    content = report_path.read_text(encoding="utf-8")
    return {"name": safe_name, "content": content}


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
