# Electron GUI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an Electron desktop GUI to the existing Daily Report Agent CLI, with a FastAPI backend service, React frontend, and real-time WebSocket progress streaming.

**Architecture:** Electron main process spawns a Python FastAPI subprocess (uvicorn) on a dynamically-assigned local port. React frontend (Vite-built) communicates with FastAPI via REST for CRUD operations and WebSocket for real-time generation progress. Electron IPC handles native file dialogs. Existing `src/` core code (Engine, providers, extractors) remains unchanged.

**Tech Stack:** Electron 31, React 18, Vite 5, Zustand 4, FastAPI, uvicorn, react-markdown, react-datepicker, TypeScript, pytest + httpx, Vitest + React Testing Library

**Spec:** `docs/superpowers/specs/2026-06-21-electron-gui-design.md`

---

## File Structure

### New Python Files
- `src/server.py` — FastAPI app: REST endpoints, WebSocket progress, async task management
- `tests/test_server.py` — REST API endpoint tests
- `tests/test_server_websocket.py` — WebSocket progress streaming tests

### New Frontend Files
- `frontend/package.json` — npm deps for React app
- `frontend/vite.config.ts` — Vite config with Electron-aware base path
- `frontend/index.html` — HTML entry
- `frontend/tsconfig.json` — TypeScript config
- `frontend/src/main.tsx` — React entry point
- `frontend/src/App.tsx` — Root component with layout
- `frontend/src/stores/appStore.ts` — Zustand global state
- `frontend/src/hooks/useApi.ts` — REST API client
- `frontend/src/hooks/useWebSocket.ts` — WebSocket connection manager
- `frontend/src/hooks/useElectron.ts` — Electron IPC bridge
- `frontend/src/components/ConfigPanel.tsx` — Left panel: repo/date/provider form
- `frontend/src/components/RepoSelector.tsx` — Repo path input + browse button
- `frontend/src/components/DateRangePicker.tsx` — Date pickers + quick buttons
- `frontend/src/components/ProviderSelect.tsx` — Provider dropdown
- `frontend/src/components/CommitPreview.tsx` — Dry-run commit list
- `frontend/src/components/ResultPanel.tsx` — Right panel container
- `frontend/src/components/ProgressLog.tsx` — Progress bar + log stream
- `frontend/src/components/ReportPreview.tsx` — Markdown render + actions
- `frontend/src/components/HistoryList.tsx` — Historical reports list
- `frontend/src/components/SettingsModal.tsx` — Settings dialog
- `frontend/src/components/Toast.tsx` — Toast notifications
- `frontend/src/styles/` — CSS module files per component
- `frontend/src/__tests__/ConfigPanel.test.tsx` — Component tests
- `frontend/src/__tests__/ProgressLog.test.tsx` — Component tests
- `frontend/src/__tests__/ReportPreview.test.tsx` — Component tests

### New Electron Files
- `package.json` — Root npm workspace
- `electron/package.json` — Electron deps
- `electron/main.js` — Main process: window + Python subprocess
- `electron/preload.js` — Context bridge for IPC

### Modified Files
- `requirements.txt` — Add fastapi, uvicorn
- `src/utils/config_manager.py` — Add `save_config()` method for writing back yaml

---

## Task 1: Add FastAPI Dependencies and Config Save Method

**Files:**
- Modify: `requirements.txt`
- Modify: `src/utils/config_manager.py:115` (append method)
- Test: `tests/test_config_manager.py` (add test cases)

- [ ] **Step 1: Add FastAPI deps to requirements.txt**

Modify `requirements.txt`, append after `rich>=13.0.0`:

```
# Web server for GUI
fastapi>=0.110.0
uvicorn[standard]>=0.29.0
```

- [ ] **Step 2: Install new dependencies**

Run: `pip install fastapi uvicorn[standard]`
Expected: Successfully installed packages

- [ ] **Step 3: Write failing test for save_config**

Add to `tests/test_config_manager.py`:

```python
def test_save_config_writes_yaml(tmp_path):
    """Test that save_config writes config back to YAML file"""
    config_file = tmp_path / "config.yaml"
    config_file.write_text("ai:\n  default_provider: deepseek\n", encoding="utf-8")

    manager = ConfigManager(str(config_file))
    manager.config["ai"]["default_provider"] = "openai"
    manager.save_config(str(config_file))

    # Reload and verify
    manager2 = ConfigManager(str(config_file))
    assert manager2.get("ai.default_provider") == "openai"


def test_save_config_preserves_structure(tmp_path):
    """Test that save_config preserves nested structure"""
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        "ai:\n  default_provider: deepseek\n  providers:\n    deepseek:\n      model: deepseek-chat\n",
        encoding="utf-8"
    )

    manager = ConfigManager(str(config_file))
    manager.config["ai"]["providers"]["deepseek"]["temperature"] = 0.5
    manager.save_config(str(config_file))

    manager2 = ConfigManager(str(config_file))
    assert manager2.get("ai.providers.deepseek.temperature") == 0.5
    assert manager2.get("ai.providers.deepseek.model") == "deepseek-chat"
```

- [ ] **Step 4: Run tests to verify they fail**

Run: `pytest tests/test_config_manager.py::test_save_config_writes_yaml tests/test_config_manager.py::test_save_config_preserves_structure -v`
Expected: FAIL with "ConfigManager object has no attribute 'save_config'"

- [ ] **Step 5: Implement save_config method**

Add to `src/utils/config_manager.py` at the end of the `ConfigManager` class (after `get_git_config`):

```python
    def save_config(self, config_path: str = None):
        """Save current configuration to YAML file

        Args:
            config_path: Path to save config file. If None, uses the path
                         the config was originally loaded from.

        Raises:
            ValueError: If no config_path provided and no original path exists
        """
        import yaml
        path = config_path
        if path is None:
            raise ValueError("config_path is required to save configuration")

        with open(path, 'w', encoding='utf-8') as f:
            yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `pytest tests/test_config_manager.py -v`
Expected: All tests PASS

- [ ] **Step 7: Run full regression**

Run: `pytest -v`
Expected: All 163 tests PASS (161 original + 2 new)

- [ ] **Step 8: Commit**

```bash
git add requirements.txt src/utils/config_manager.py tests/test_config_manager.py
git commit -m "feat: add fastapi deps and ConfigManager.save_config method"
```

---

## Task 2: FastAPI Server — Health, Config, and Providers Endpoints

**Files:**
- Create: `src/server.py`
- Create: `tests/test_server.py`
- Test: `tests/test_server.py`

- [ ] **Step 1: Write failing tests for basic API endpoints**

Create `tests/test_server.py`:

```python
import pytest
from httpx import AsyncClient, ASGITransport
from src.server import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health_check(client):
    """Test health check endpoint returns ok status"""
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_get_config(client):
    """Test get config returns config sections"""
    response = await client.get("/api/config")
    assert response.status_code == 200
    data = response.json()
    assert "ai" in data
    assert "report" in data
    assert "git" in data


@pytest.mark.asyncio
async def test_get_providers(client):
    """Test get providers returns provider list"""
    response = await client.get("/api/providers")
    assert response.status_code == 200
    data = response.json()
    assert "default" in data
    assert "providers" in data
    assert isinstance(data["providers"], list)


@pytest.mark.asyncio
async def test_update_config(client, tmp_path):
    """Test update config writes back to yaml"""
    response = await client.put("/api/config", json={
        "ai": {"default_provider": "openai"}
    })
    assert response.status_code == 200
    assert response.json()["status"] == "saved"
```

- [ ] **Step 2: Install test deps**

Run: `pip install pytest-asyncio httpx`
Expected: Already installed or successfully installed

- [ ] **Step 3: Run tests to verify they fail**

Run: `pytest tests/test_server.py -v`
Expected: FAIL with "No module named 'src.server'"

- [ ] **Step 4: Implement server.py with basic endpoints**

Create `src/server.py`:

```python
"""FastAPI server for Daily Report Agent GUI.

Wraps the existing Engine API as HTTP + WebSocket endpoints.
Started by Electron main process as a subprocess.
"""

import os
import sys
from typing import Optional, Dict, Any, List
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


class GenerateRequest(BaseModel):
    repo: str
    from_date: str
    to_date: str
    provider: Optional[str] = None
    output: Optional[str] = None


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
    engine = _get_engine()
    ai_config = engine.config.get_ai_config()
    return {
        "default": ai_config.get("default_provider", "openai"),
        "providers": engine.get_available_providers(),
    }


def main():
    """Run server with uvicorn. Outputs SERVER_PORT to stdout for Electron."""
    import uvicorn
    # Bind to port 0 to get an automatically assigned free port
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    server = uvicorn.Server(config)

    # We need to get the actual port after binding
    # uvicorn with port=0 will bind to a random port; we access it via server.server
    import asyncio

    async def run():
        await server.serve()

    # Override to capture the port
    original_startup = server.startup

    async def startup_with_port():
        await original_startup()
        sockets = server.server.sockets
        if sockets:
            port = sockets[0].getsockname()[1]
            print(f"SERVER_PORT={port}", flush=True)

    server.startup = startup_with_port
    asyncio.run(run())


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/test_server.py -v`
Expected: All 4 tests PASS

- [ ] **Step 6: Commit**

```bash
git add src/server.py tests/test_server.py
git commit -m "feat: add FastAPI server with health, config, providers endpoints"
```

---

## Task 3: FastAPI Server — Commits and Reports Endpoints

**Files:**
- Modify: `src/server.py` (add endpoints)
- Modify: `tests/test_server.py` (add tests)

- [ ] **Step 1: Write failing tests for commits and reports endpoints**

Add to `tests/test_server.py`:

```python
@pytest.fixture
def temp_git_repo(tmp_path):
    """Create a temporary git repo with a commit for testing."""
    import git
    repo = git.Repo.init(tmp_path)
    # Configure git user
    with repo.config_writer() as cw:
        cw.set_value("user", "name", "Test User")
        cw.set_value("user", "email", "test@test.com")
    # Create a file and commit
    (tmp_path / "README.md").write_text("# Test", encoding="utf-8")
    repo.index.add(["README.md"])
    repo.index.commit("Initial commit")
    yield str(tmp_path)
    repo.close()


@pytest.mark.asyncio
async def test_get_commits(client, temp_git_repo):
    """Test dry-run commit extraction endpoint"""
    from datetime import datetime
    from_str = "2000-01-01"
    to_str = "2100-01-01"
    response = await client.get(
        "/api/commits",
        params={"repo": temp_git_repo, "from": from_str, "to": to_str}
    )
    assert response.status_code == 200
    data = response.json()
    assert "commits" in data
    assert len(data["commits"]) >= 1
    commit = data["commits"][0]
    assert "time" in commit
    assert "message" in commit
    assert "author" in commit


@pytest.mark.asyncio
async def test_get_commits_invalid_repo(client):
    """Test commits endpoint with invalid repo path"""
    response = await client.get(
        "/api/commits",
        params={"repo": "/nonexistent/path", "from": "2024-01-01", "to": "2024-01-02"}
    )
    assert response.status_code == 400
    assert "error" in response.json()


@pytest.mark.asyncio
async def test_get_reports_list(client, tmp_path):
    """Test reports listing endpoint"""
    # Create some test report files
    report_dir = tmp_path / "reports"
    report_dir.mkdir()
    (report_dir / "report-2024-01-01.md").write_text("# Report 1", encoding="utf-8")
    (report_dir / "report-2024-01-02.md").write_text("# Report 2", encoding="utf-8")

    response = await client.get("/api/reports", params={"dir": str(report_dir)})
    assert response.status_code == 200
    data = response.json()
    assert "reports" in data
    assert len(data["reports"]) == 2


@pytest.mark.asyncio
async def test_get_report_content(client, tmp_path):
    """Test reading a specific report's content"""
    import os
    report_dir = tmp_path / "reports"
    report_dir.mkdir()
    (report_dir / "test-report.md").write_text("# Test Report Content", encoding="utf-8")

    response = await client.get("/api/reports/test-report.md", params={"dir": str(report_dir)})
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "test-report.md"
    assert "# Test Report Content" in data["content"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_server.py::test_get_commits_invalid_repo -v`
Expected: FAIL (endpoints not defined yet, 404)

- [ ] **Step 3: Add commits and reports endpoints to server.py**

Add these imports at top of `src/server.py` (after existing imports):

```python
import os
from datetime import datetime
from pathlib import Path
```

Add these endpoints to `src/server.py` (after `get_providers`):

```python
@app.get("/api/commits")
async def get_commits(repo: str, from: str, to: str):
    """Dry-run: extract commits without calling AI.

    Args:
        repo: Path to Git repository
        from: Start date (YYYY-MM-DD)
        to: End date (YYYY-MM-DD)
    """
    try:
        from_date = datetime.strptime(from, "%Y-%m-%d")
        to_date = datetime.strptime(to, "%Y-%m-%d")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {e}")

    try:
        engine = _get_engine()
        commits = engine.extract_commits_only(repo, from_date, to_date)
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_server.py -v`
Expected: All tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/server.py tests/test_server.py
git commit -m "feat: add commits and reports API endpoints"
```

---

## Task 4: FastAPI Server — WebSocket Progress Streaming

**Files:**
- Modify: `src/server.py` (add generate endpoint + WebSocket)
- Create: `tests/test_server_websocket.py`

- [ ] **Step 1: Write failing test for WebSocket progress**

Create `tests/test_server_websocket.py`:

```python
import pytest
from httpx import AsyncClient, ASGITransport
from starlette.testclient import TestClient
from src.server import app


@pytest.fixture
def sync_client():
    """Synchronous test client for WebSocket tests."""
    return TestClient(app)


@pytest.fixture
def temp_git_repo(tmp_path):
    """Create a temporary git repo with a commit."""
    import git
    repo = git.Repo.init(tmp_path)
    with repo.config_writer() as cw:
        cw.set_value("user", "name", "Test User")
        cw.set_value("user", "email", "test@test.com")
    (tmp_path / "README.md").write_text("# Test", encoding="utf-8")
    repo.index.add(["README.md"])
    repo.index.commit("Initial commit")
    yield str(tmp_path)
    repo.close()


def test_websocket_connection(sync_client, temp_git_repo):
    """Test WebSocket connects and receives messages during generation.

    Note: This test triggers generation which will fail on AI call
    (no valid API key), so we expect an error message but verify
    the connection and message structure work.
    """
    with sync_client.websocket_connect("/ws/generate") as websocket:
        # Send generation request via WebSocket
        websocket.send_json({
            "repo": temp_git_repo,
            "from_date": "2000-01-01",
            "to_date": "2100-01-01",
            "provider": "deepseek",
        })

        # Collect messages until we get done or error
        messages = []
        for _ in range(20):
            msg = websocket.receive_json()
            messages.append(msg)
            if msg["type"] in ("done", "error"):
                break

        # Should have received at least a stage message and final status
        assert len(messages) > 0
        assert messages[-1]["type"] in ("done", "error")

        # If error (due to no API key), verify message structure
        if messages[-1]["type"] == "error":
            assert "message" in messages[-1]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_server_websocket.py -v`
Expected: FAIL (WebSocket endpoint not defined)

- [ ] **Step 3: Implement WebSocket generation endpoint**

Add to `src/server.py` imports section:

```python
import asyncio
import uuid
from fastapi import WebSocket, WebSocketDisconnect
import json
```

Add after the `get_report` endpoint:

```python
# --- WebSocket-based generation ---

# Track active WebSocket connections
_active_sockets: dict[str, WebSocket] = {}


@app.websocket("/ws/generate")
async def ws_generate(websocket: WebSocket):
    """WebSocket endpoint for report generation with real-time progress.

    Client sends a JSON message with generation parameters.
    Server streams progress messages back, ending with 'done' or 'error'.
    """
    await websocket.accept()
    task_id = str(uuid.uuid4())
    _active_sockets[task_id] = websocket

    try:
        # Wait for generation request
        request_data = await websocket.receive_json()

        repo = request_data["repo"]
        from_str = request_data["from_date"]
        to_str = request_data["to_date"]
        provider = request_data.get("provider")
        output = request_data.get("output")

        # Parse dates
        from_date = datetime.strptime(from_str, "%Y-%m-%d")
        to_date = datetime.strptime(to_str, "%Y-%m-%d")

        # Stage 1: Extracting
        await websocket.send_json({
            "type": "stage",
            "stage": "extracting",
            "message": "正在提取 Git 提交记录..."
        })

        engine = _get_engine()

        # Run extraction in thread pool (Engine is synchronous)
        def extract():
            return engine.extract_commits_only(repo, from_date, to_date)

        commits = await asyncio.to_thread(extract)
        await websocket.send_json({
            "type": "log",
            "level": "info",
            "message": f"Found {len(commits)} commits"
        })

        if not commits:
            await websocket.send_json({
                "type": "log",
                "level": "warning",
                "message": "No commits found in date range"
            })

        # Stage 2: AI Analysis
        await websocket.send_json({
            "type": "stage",
            "stage": "analyzing",
            "message": f"正在使用 {provider or '默认'} AI 分析提交..."
        })

        # Stage 3: Generating
        await websocket.send_json({
            "type": "stage",
            "stage": "generating",
            "message": "正在生成日报文件..."
        })

        # Run full generation in thread pool
        def generate():
            return engine.generate_report(
                repo_path=repo,
                from_date=from_date,
                to_date=to_date,
                provider=provider,
                output_path=output,
            )

        report_path = await asyncio.to_thread(generate)

        # Read the generated report content
        report_content = ""
        if report_path and os.path.exists(report_path):
            with open(report_path, "r", encoding="utf-8") as f:
                report_content = f.read()

        await websocket.send_json({
            "type": "done",
            "report_path": report_path,
            "content": report_content,
        })

    except WebSocketDisconnect:
        pass
    except Exception as e:
        from .utils.security import sanitize_error_message
        await websocket.send_json({
            "type": "error",
            "message": sanitize_error_message(e),
        })
    finally:
        _active_sockets.pop(task_id, None)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_server_websocket.py -v`
Expected: PASS (error message due to no API key, but connection and message structure work)

- [ ] **Step 5: Commit**

```bash
git add src/server.py tests/test_server_websocket.py
git commit -m "feat: add WebSocket generation endpoint with progress streaming"
```

---

## Task 5: Initialize Frontend Project (Vite + React + TypeScript)

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx` (placeholder)

- [ ] **Step 1: Create frontend package.json**

Create `frontend/package.json`:

```json
{
  "name": "daily-report-frontend",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "test": "vitest"
  },
  "dependencies": {
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "react-markdown": "^9.0.0",
    "remark-gfm": "^4.0.0",
    "react-datepicker": "^7.0.0",
    "zustand": "^4.5.0",
    "axios": "^1.7.0"
  },
  "devDependencies": {
    "@types/react": "^18.3.0",
    "@types/react-dom": "^18.3.0",
    "@vitejs/plugin-react": "^4.3.0",
    "typescript": "^5.5.0",
    "vite": "^5.3.0",
    "vitest": "^2.0.0",
    "@testing-library/react": "^16.0.0",
    "@testing-library/jest-dom": "^6.4.0",
    "jsdom": "^24.0.0"
  }
}
```

- [ ] **Step 2: Create vite.config.ts**

Create `frontend/vite.config.ts`:

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
  },
  build: {
    outDir: 'dist',
    // Use relative paths so Electron can load from file://
    base: './',
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/test-setup.ts'],
  },
})
```

- [ ] **Step 3: Create tsconfig.json**

Create `frontend/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"]
}
```

- [ ] **Step 4: Create index.html and entry files**

Create `frontend/index.html`:

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Daily Report Agent</title>
</head>
<body>
  <div id="root"></div>
  <script type="module" src="/src/main.tsx"></script>
</body>
</html>
```

Create `frontend/src/main.tsx`:

```typescript
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)
```

Create `frontend/src/App.tsx` (placeholder for now):

```typescript
function App() {
  return (
    <div style={{ padding: '40px', fontFamily: 'sans-serif' }}>
      <h1>Daily Report Agent</h1>
      <p>Frontend initialized successfully.</p>
    </div>
  )
}

export default App
```

Create `frontend/src/test-setup.ts`:

```typescript
import '@testing-library/jest-dom'
```

- [ ] **Step 5: Install frontend dependencies**

Run: `cd frontend && npm install`
Expected: Dependencies installed successfully

- [ ] **Step 6: Verify dev server starts**

Run: `cd frontend && npm run dev`
Expected: Vite dev server running on http://localhost:5173 (then stop with Ctrl+C)

- [ ] **Step 7: Verify build works**

Run: `cd frontend && npm run build`
Expected: Build output in `frontend/dist/`

- [ ] **Step 8: Commit**

```bash
git add frontend/
git commit -m "feat: initialize React + Vite + TypeScript frontend project"
```

---

## Task 6: Frontend State Store and API Hooks

**Files:**
- Create: `frontend/src/stores/appStore.ts`
- Create: `frontend/src/hooks/useApi.ts`
- Create: `frontend/src/hooks/useWebSocket.ts`
- Create: `frontend/src/hooks/useElectron.ts`

- [ ] **Step 1: Create Zustand store**

Create `frontend/src/stores/appStore.ts`:

```typescript
import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface LogEntry {
  level: string
  message: string
  timestamp: number
}

export interface ReportFile {
  name: string
  path: string
  mtime: number
  size: number
}

export interface CommitInfo {
  time: string
  message: string
  author: string
}

export interface AppConfig {
  ai?: Record<string, unknown>
  report?: Record<string, unknown>
  git?: Record<string, unknown>
}

interface AppState {
  // Config form state
  repoPath: string | null
  recentRepos: string[]
  fromDate: string
  toDate: string
  provider: string

  // Generation state
  taskId: string | null
  isGenerating: boolean
  stage: string
  logs: LogEntry[]

  // Result
  reportContent: string
  reportPath: string | null

  // History
  historyReports: ReportFile[]

  // Dry-run preview
  previewCommits: CommitInfo[] | null

  // Settings
  settings: AppConfig | null

  // Toast
  toastMessage: string | null
  toastType: 'success' | 'error' | 'info' | null

  // Actions
  setRepoPath: (path: string | null) => void
  addRecentRepo: (path: string) => void
  setFromDate: (date: string) => void
  setToDate: (date: string) => void
  setProvider: (provider: string) => void
  setGenerating: (generating: boolean) => void
  setStage: (stage: string) => void
  addLog: (level: string, message: string) => void
  clearLogs: () => void
  setReportResult: (content: string, path: string | null) => void
  setHistoryReports: (reports: ReportFile[]) => void
  setPreviewCommits: (commits: CommitInfo[] | null) => void
  setSettings: (config: AppConfig | null) => void
  showToast: (message: string, type: 'success' | 'error' | 'info') => void
  clearToast: () => void
}

function todayStr(): string {
  return new Date().toISOString().split('T')[0]
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      repoPath: null,
      recentRepos: [],
      fromDate: todayStr(),
      toDate: todayStr(),
      provider: '',

      taskId: null,
      isGenerating: false,
      stage: '',
      logs: [],

      reportContent: '',
      reportPath: null,

      historyReports: [],

      previewCommits: null,

      settings: null,

      toastMessage: null,
      toastType: null,

      setRepoPath: (path) => set({ repoPath: path }),
      addRecentRepo: (path) =>
        set((state) => ({
          recentRepos: [
            path,
            ...state.recentRepos.filter((r) => r !== path),
          ].slice(0, 10),
        })),
      setFromDate: (date) => set({ fromDate: date }),
      setToDate: (date) => set({ toDate: date }),
      setProvider: (provider) => set({ provider }),

      setGenerating: (generating) => set({ isGenerating: generating }),
      setStage: (stage) => set({ stage }),
      addLog: (level, message) =>
        set((state) => ({
          logs: [
            ...state.logs,
            { level, message, timestamp: Date.now() },
          ],
        })),
      clearLogs: () => set({ logs: [] }),
      setReportResult: (content, path) =>
        set({ reportContent: content, reportPath: path }),
      setHistoryReports: (reports) => set({ historyReports: reports }),
      setPreviewCommits: (commits) => set({ previewCommits: commits }),
      setSettings: (config) => set({ settings: config }),
      showToast: (message, type) =>
        set({ toastMessage: message, toastType: type }),
      clearToast: () => set({ toastMessage: null, toastType: null }),
    }),
    {
      name: 'dra-app-storage',
      // Only persist recentRepos, fromDate, toDate, provider
      partialize: (state) => ({
        recentRepos: state.recentRepos,
        fromDate: state.fromDate,
        toDate: state.toDate,
        provider: state.provider,
      }),
    }
  )
)
```

- [ ] **Step 2: Create useApi hook**

Create `frontend/src/hooks/useApi.ts`:

```typescript
import axios from 'axios'
import { useAppStore } from '../stores/appStore'

// Get API base URL from query param (set by Electron) or default to dev port
function getApiBaseUrl(): string {
  const params = new URLSearchParams(window.location.search)
  const port = params.get('port') || '8000'
  return `http://127.0.0.1:${port}`
}

const apiClient = axios.create({
  baseURL: getApiBaseUrl(),
  timeout: 30000,
})

export interface CommitInfo {
  time: string
  message: string
  author: string
}

export interface ReportFile {
  name: string
  path: string
  mtime: number
  size: number
}

export interface ProviderInfo {
  default: string
  providers: string[]
}

export function useApi() {
  const showToast = useAppStore((s) => s.showToast)
  const setSettings = useAppStore((s) => s.setSettings)
  const setPreviewCommits = useAppStore((s) => s.setPreviewCommits)
  const setHistoryReports = useAppStore((s) => s.setHistoryReports)

  async function loadConfig() {
    try {
      const res = await apiClient.get('/api/config')
      setSettings(res.data)
      return res.data
    } catch (err: any) {
      showToast(`加载配置失败: ${err.message}`, 'error')
      return null
    }
  }

  async function saveConfig(config: Record<string, unknown>) {
    try {
      await apiClient.put('/api/config', config)
      showToast('配置已保存', 'success')
      await loadConfig()
    } catch (err: any) {
      showToast(`保存配置失败: ${err.message}`, 'error')
    }
  }

  async function loadProviders(): Promise<ProviderInfo | null> {
    try {
      const res = await apiClient.get('/api/providers')
      return res.data
    } catch (err: any) {
      showToast(`加载提供商列表失败: ${err.message}`, 'error')
      return null
    }
  }

  async function fetchCommits(repo: string, from: string, to: string) {
    try {
      const res = await apiClient.get('/api/commits', {
        params: { repo, from, to },
      })
      setPreviewCommits(res.data.commits)
      return res.data.commits as CommitInfo[]
    } catch (err: any) {
      const detail = err.response?.data?.detail || err.message
      showToast(`提取提交失败: ${detail}`, 'error')
      return null
    }
  }

  async function loadReports(dir?: string) {
    try {
      const res = await apiClient.get('/api/reports', {
        params: dir ? { dir } : undefined,
      })
      setHistoryReports(res.data.reports)
      return res.data.reports as ReportFile[]
    } catch (err: any) {
      showToast(`加载历史日报失败: ${err.message}`, 'error')
      return []
    }
  }

  async function loadReportContent(name: string, dir?: string) {
    try {
      const res = await apiClient.get(`/api/reports/${name}`, {
        params: dir ? { dir } : undefined,
      })
      return res.data.content as string
    } catch (err: any) {
      showToast(`读取日报失败: ${err.message}`, 'error')
      return null
    }
  }

  return {
    apiClient,
    loadConfig,
    saveConfig,
    loadProviders,
    fetchCommits,
    loadReports,
    loadReportContent,
  }
}
```

- [ ] **Step 3: Create useWebSocket hook**

Create `frontend/src/hooks/useWebSocket.ts`:

```typescript
import { useRef, useCallback } from 'react'
import { useAppStore } from '../stores/appStore'

function getWsBaseUrl(): string {
  const params = new URLSearchParams(window.location.search)
  const port = params.get('port') || '8000'
  return `ws://127.0.0.1:${port}`
}

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null)
  const setGenerating = useAppStore((s) => s.setGenerating)
  const setStage = useAppStore((s) => s.setStage)
  const addLog = useAppStore((s) => s.addLog)
  const setReportResult = useAppStore((s) => s.setReportResult)
  const showToast = useAppStore((s) => s.showToast)

  const generate = useCallback(
    (params: {
      repo: string
      from_date: string
      to_date: string
      provider?: string
      output?: string
    }) => {
      const wsUrl = `${getWsBaseUrl()}/ws/generate`
      const ws = new WebSocket(wsUrl)
      wsRef.current = ws

      setGenerating(true)

      ws.onopen = () => {
        ws.send(JSON.stringify(params))
      }

      ws.onmessage = (event) => {
        const msg = JSON.parse(event.data)
        switch (msg.type) {
          case 'stage':
            setStage(msg.stage)
            break
          case 'log':
            addLog(msg.level, msg.message)
            break
          case 'done':
            setReportResult(msg.content, msg.report_path)
            setGenerating(false)
            setStage('done')
            showToast('日报生成成功!', 'success')
            ws.close()
            break
          case 'error':
            addLog('error', msg.message)
            setGenerating(false)
            setStage('error')
            showToast(`生成失败: ${msg.message}`, 'error')
            ws.close()
            break
        }
      }

      ws.onerror = () => {
        setGenerating(false)
        setStage('error')
        showToast('WebSocket 连接错误', 'error')
      }

      ws.onclose = () => {
        wsRef.current = null
      }
    },
    [setGenerating, setStage, addLog, setReportResult, showToast]
  )

  const cancel = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    setGenerating(false)
  }, [setGenerating])

  return { generate, cancel }
}
```

- [ ] **Step 4: Create useElectron hook**

Create `frontend/src/hooks/useElectron.ts`:

```typescript
// TypeScript declarations for Electron bridge
declare global {
  interface Window {
    electronAPI?: {
      selectDirectory: () => Promise<string | null>
      openInFolder: (path: string) => Promise<void>
      platform: string
    }
  }
}

export function useElectron() {
  const isElectron = typeof window !== 'undefined' && !!window.electronAPI

  async function selectDirectory(): Promise<string | null> {
    if (window.electronAPI) {
      return await window.electronAPI.selectDirectory()
    }
    return null
  }

  async function openInFolder(path: string): Promise<void> {
    if (window.electronAPI) {
      await window.electronAPI.openInFolder(path)
    }
  }

  return { isElectron, selectDirectory, openInFolder }
}
```

- [ ] **Step 5: Verify TypeScript compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 6: Commit**

```bash
git add frontend/src/stores/ frontend/src/hooks/
git commit -m "feat: add Zustand store and API/WebSocket/Electron hooks"
```

---

## Task 7: Frontend Components — ConfigPanel and Sub-components

**Files:**
- Create: `frontend/src/components/ConfigPanel.tsx`
- Create: `frontend/src/components/RepoSelector.tsx`
- Create: `frontend/src/components/DateRangePicker.tsx`
- Create: `frontend/src/components/ProviderSelect.tsx`
- Create: `frontend/src/components/CommitPreview.tsx`
- Create: `frontend/src/components/ConfigPanel.module.css`

- [ ] **Step 1: Create ConfigPanel.module.css**

Create `frontend/src/components/ConfigPanel.module.css`:

```css
.panel {
  width: 360px;
  min-width: 360px;
  background: #f5f5f5;
  padding: 20px;
  overflow-y: auto;
  border-right: 1px solid #e0e0e0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.panelTitle {
  font-size: 16px;
  font-weight: 600;
  margin: 0;
  color: #333;
}

.formGroup {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.label {
  font-size: 13px;
  font-weight: 500;
  color: #555;
}

.input {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
  box-sizing: border-box;
}

.input:focus {
  outline: none;
  border-color: #4a9eff;
  box-shadow: 0 0 0 2px rgba(74, 158, 255, 0.1);
}

.browseBtn {
  padding: 8px 14px;
  background: #fff;
  border: 1px solid #ddd;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  white-space: nowrap;
}

.browseBtn:hover {
  background: #f0f0f0;
}

.repoRow {
  display: flex;
  gap: 8px;
}

.repoRow .input {
  flex: 1;
}

.quickDates {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.quickBtn {
  padding: 4px 10px;
  font-size: 12px;
  background: #fff;
  border: 1px solid #ddd;
  border-radius: 4px;
  cursor: pointer;
}

.quickBtn:hover {
  background: #e8f0fe;
  border-color: #4a9eff;
}

.dateRow {
  display: flex;
  gap: 8px;
  align-items: center;
}

.dateRow .input {
  flex: 1;
}

.dryRunBtn {
  padding: 8px 16px;
  background: #fff;
  border: 1px solid #4a9eff;
  color: #4a9eff;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
}

.dryRunBtn:hover {
  background: #e8f0fe;
}

.dryRunBtn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.generateBtn {
  padding: 12px;
  background: #4a9eff;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 15px;
  font-weight: 600;
  width: 100%;
}

.generateBtn:hover {
  background: #3a8eef;
}

.generateBtn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.commitPreview {
  background: #fff;
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  padding: 12px;
  max-height: 200px;
  overflow-y: auto;
}

.commitItem {
  display: flex;
  gap: 8px;
  padding: 4px 0;
  font-size: 13px;
  border-bottom: 1px solid #f0f0f0;
}

.commitItem:last-child {
  border-bottom: none;
}

.commitTime {
  color: #888;
  font-family: monospace;
  min-width: 50px;
}

.commitMsg {
  flex: 1;
  color: #333;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
```

- [ ] **Step 2: Create RepoSelector component**

Create `frontend/src/components/RepoSelector.tsx`:

```typescript
import { useAppStore } from '../stores/appStore'
import { useElectron } from '../hooks/useElectron'
import styles from './ConfigPanel.module.css'

export function RepoSelector() {
  const repoPath = useAppStore((s) => s.repoPath)
  const setRepoPath = useAppStore((s) => s.setRepoPath)
  const recentRepos = useAppStore((s) => s.recentRepos)
  const addRecentRepo = useAppStore((s) => s.addRecentRepo)
  const { selectDirectory } = useElectron()

  async function handleBrowse() {
    const dir = await selectDirectory()
    if (dir) {
      setRepoPath(dir)
      addRecentRepo(dir)
    }
  }

  function handleInputChange(e: React.ChangeEvent<HTMLInputElement>) {
    setRepoPath(e.target.value || null)
  }

  function handleSelectRecent(e: React.ChangeEvent<HTMLSelectElement>) {
    if (e.target.value) {
      setRepoPath(e.target.value)
    }
  }

  return (
    <div className={styles.formGroup}>
      <label className={styles.label}>Git 仓库路径</label>
      <div className={styles.repoRow}>
        <input
          className={styles.input}
          type="text"
          value={repoPath || ''}
          onChange={handleInputChange}
          placeholder="/path/to/your/repo"
        />
        <button className={styles.browseBtn} onClick={handleBrowse}>
          浏览
        </button>
      </div>
      {recentRepos.length > 0 && (
        <select
          className={styles.input}
          value=""
          onChange={handleSelectRecent}
        >
          <option value="">最近使用...</option>
          {recentRepos.map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
      )}
    </div>
  )
}
```

- [ ] **Step 3: Create DateRangePicker component**

Create `frontend/src/components/DateRangePicker.tsx`:

```typescript
import { useAppStore } from '../stores/appStore'
import styles from './ConfigPanel.module.css'

function todayStr(): string {
  return new Date().toISOString().split('T')[0]
}

function daysAgoStr(n: number): string {
  const d = new Date()
  d.setDate(d.getDate() - n)
  return d.toISOString().split('T')[0]
}

export function DateRangePicker() {
  const fromDate = useAppStore((s) => s.fromDate)
  const toDate = useAppStore((s) => s.toDate)
  const setFromDate = useAppStore((s) => s.setFromDate)
  const setToDate = useAppStore((s) => s.setToDate)

  return (
    <div className={styles.formGroup}>
      <label className={styles.label}>日期范围</label>
      <div className={styles.dateRow}>
        <input
          className={styles.input}
          type="date"
          value={fromDate}
          onChange={(e) => setFromDate(e.target.value)}
        />
        <span>至</span>
        <input
          className={styles.input}
          type="date"
          value={toDate}
          onChange={(e) => setToDate(e.target.value)}
        />
      </div>
      <div className={styles.quickDates}>
        <button
          className={styles.quickBtn}
          onClick={() => { setFromDate(todayStr()); setToDate(todayStr()) }}
        >
          今天
        </button>
        <button
          className={styles.quickBtn}
          onClick={() => { setFromDate(daysAgoStr(1)); setToDate(daysAgoStr(1)) }}
        >
          昨天
        </button>
        <button
          className={styles.quickBtn}
          onClick={() => { setFromDate(daysAgoStr(7)); setToDate(todayStr()) }}
        >
          最近7天
        </button>
      </div>
    </div>
  )
}
```

- [ ] **Step 4: Create ProviderSelect component**

Create `frontend/src/components/ProviderSelect.tsx`:

```typescript
import { useState, useEffect } from 'react'
import { useAppStore } from '../stores/appStore'
import { useApi } from '../hooks/useApi'
import styles from './ConfigPanel.module.css'

export function ProviderSelect() {
  const provider = useAppStore((s) => s.provider)
  const setProvider = useAppStore((s) => s.setProvider)
  const [providers, setProviders] = useState<string[]>([])
  const { loadProviders } = useApi()

  useEffect(() => {
    loadProviders().then((info) => {
      if (info) {
        setProviders(info.providers)
        if (!provider && info.default) {
          setProvider(info.default)
        }
      }
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div className={styles.formGroup}>
      <label className={styles.label}>AI 提供商</label>
      <select
        className={styles.input}
        value={provider}
        onChange={(e) => setProvider(e.target.value)}
      >
        {providers.map((p) => (
          <option key={p} value={p}>{p}</option>
        ))}
      </select>
    </div>
  )
}
```

- [ ] **Step 5: Create CommitPreview component**

Create `frontend/src/components/CommitPreview.tsx`:

```typescript
import { useAppStore } from '../stores/appStore'
import styles from './ConfigPanel.module.css'

export function CommitPreview() {
  const commits = useAppStore((s) => s.previewCommits)

  if (!commits) return null

  return (
    <div className={styles.commitPreview}>
      {commits.length === 0 ? (
        <p style={{ color: '#888', fontSize: '13px' }}>未找到提交记录</p>
      ) : (
        commits.map((c, i) => (
          <div key={i} className={styles.commitItem}>
            <span className={styles.commitTime}>{c.time}</span>
            <span className={styles.commitMsg}>{c.message}</span>
          </div>
        ))
      )}
    </div>
  )
}
```

- [ ] **Step 6: Create ConfigPanel component**

Create `frontend/src/components/ConfigPanel.tsx`:

```typescript
import { useState } from 'react'
import { useAppStore } from '../stores/appStore'
import { useApi } from '../hooks/useApi'
import { useWebSocket } from '../hooks/useWebSocket'
import { RepoSelector } from './RepoSelector'
import { DateRangePicker } from './DateRangePicker'
import { ProviderSelect } from './ProviderSelect'
import { CommitPreview } from './CommitPreview'
import styles from './ConfigPanel.module.css'

export function ConfigPanel() {
  const repoPath = useAppStore((s) => s.repoPath)
  const fromDate = useAppStore((s) => s.fromDate)
  const toDate = useAppStore((s) => s.toDate)
  const provider = useAppStore((s) => s.provider)
  const isGenerating = useAppStore((s) => s.isGenerating)
  const clearLogs = useAppStore((s) => s.clearLogs)
  const { fetchCommits } = useApi()
  const { generate } = useWebSocket()
  const [isDryRunning, setIsDryRunning] = useState(false)

  async function handleDryRun() {
    if (!repoPath) return
    setIsDryRunning(true)
    await fetchCommits(repoPath, fromDate, toDate)
    setIsDryRunning(false)
  }

  function handleGenerate() {
    if (!repoPath) return
    clearLogs()
    generate({
      repo: repoPath,
      from_date: fromDate,
      to_date: toDate,
      provider: provider || undefined,
    })
  }

  return (
    <div className={styles.panel}>
      <h2 className={styles.panelTitle}>日报生成配置</h2>
      <RepoSelector />
      <DateRangePicker />
      <ProviderSelect />
      <button
        className={styles.dryRunBtn}
        onClick={handleDryRun}
        disabled={!repoPath || isDryRunning}
      >
        {isDryRunning ? '提取中...' : '预览提交'}
      </button>
      <CommitPreview />
      <button
        className={styles.generateBtn}
        onClick={handleGenerate}
        disabled={!repoPath || isGenerating}
      >
        {isGenerating ? '生成中...' : '生成日报'}
      </button>
    </div>
  )
}
```

- [ ] **Step 7: Verify TypeScript compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 8: Commit**

```bash
git add frontend/src/components/
git commit -m "feat: add ConfigPanel and form sub-components"
```

---

## Task 8: Frontend Components — ResultPanel, ProgressLog, ReportPreview, HistoryList

**Files:**
- Create: `frontend/src/components/ResultPanel.tsx`
- Create: `frontend/src/components/ProgressLog.tsx`
- Create: `frontend/src/components/ReportPreview.tsx`
- Create: `frontend/src/components/HistoryList.tsx`
- Create: `frontend/src/components/ResultPanel.module.css`

- [ ] **Step 1: Create ResultPanel.module.css**

Create `frontend/src/components/ResultPanel.module.css`:

```css
.panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #fff;
  overflow: hidden;
}

.progressContainer {
  padding: 20px;
  border-bottom: 1px solid #e0e0e0;
}

.stageBar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.stageLabel {
  font-size: 14px;
  font-weight: 500;
  color: #333;
}

.progressBar {
  flex: 1;
  height: 6px;
  background: #e0e0e0;
  border-radius: 3px;
  overflow: hidden;
}

.progressFill {
  height: 100%;
  background: #4a9eff;
  transition: width 0.3s;
}

.logBox {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 12px;
  border-radius: 6px;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 12px;
  max-height: 300px;
  overflow-y: auto;
}

.logLine {
  padding: 2px 0;
}

.logInfo { color: #d4d4d4; }
.logWarning { color: #ffcc02; }
.logError { color: #f44336; }

.reportContainer {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

.actionBar {
  display: flex;
  gap: 8px;
  padding: 12px 24px;
  border-bottom: 1px solid #e0e0e0;
}

.actionBtn {
  padding: 6px 14px;
  background: #fff;
  border: 1px solid #ddd;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
}

.actionBtn:hover {
  background: #f0f0f0;
}

.markdown {
  font-size: 14px;
  line-height: 1.7;
}

.markdown h1 { font-size: 24px; margin: 16px 0 12px; }
.markdown h2 { font-size: 20px; margin: 14px 0 10px; }
.markdown h3 { font-size: 16px; margin: 12px 0 8px; }
.markdown p { margin: 8px 0; }
.markdown ul { margin: 8px 0; padding-left: 24px; }
.markdown code {
  background: #f5f5f5;
  padding: 2px 6px;
  border-radius: 3px;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 13px;
}
.markdown pre {
  background: #f5f5f5;
  padding: 12px;
  border-radius: 6px;
  overflow-x: auto;
}
.markdown table {
  border-collapse: collapse;
  margin: 8px 0;
}
.markdown th, .markdown td {
  border: 1px solid #ddd;
  padding: 8px 12px;
}

.historyContainer {
  border-top: 1px solid #e0e0e0;
  max-height: 200px;
  overflow-y: auto;
}

.historyTitle {
  font-size: 13px;
  font-weight: 600;
  color: #555;
  padding: 10px 24px;
  background: #f9f9f9;
  margin: 0;
  border-bottom: 1px solid #eee;
}

.historyItem {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 24px;
  cursor: pointer;
  border-bottom: 1px solid #f5f5f5;
}

.historyItem:hover {
  background: #f0f7ff;
}

.historyName {
  font-size: 13px;
  color: #333;
}

.historyDate {
  font-size: 12px;
  color: #888;
}

.emptyState {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #aaa;
  font-size: 15px;
}
```

- [ ] **Step 2: Create ProgressLog component**

Create `frontend/src/components/ProgressLog.tsx`:

```typescript
import { useEffect, useRef } from 'react'
import { useAppStore } from '../stores/appStore'
import styles from './ResultPanel.module.css'

const STAGE_LABELS: Record<string, string> = {
  extracting: '提取 Git 提交',
  analyzing: 'AI 分析中',
  generating: '生成日报文件',
  done: '完成',
  error: '错误',
}

const STAGE_ORDER = ['extracting', 'analyzing', 'generating']
const STAGE_PROGRESS: Record<string, number> = {
  extracting: 33,
  analyzing: 66,
  generating: 100,
}

export function ProgressLog() {
  const stage = useAppStore((s) => s.stage)
  const logs = useAppStore((s) => s.logs)
  const logEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  const percent = stage === 'done' ? 100 : (STAGE_PROGRESS[stage] || 0)
  const stageLabel = STAGE_LABELS[stage] || stage

  return (
    <div className={styles.progressContainer}>
      <div className={styles.stageBar}>
        <span className={styles.stageLabel}>{stageLabel}</span>
        <div className={styles.progressBar}>
          <div
            className={styles.progressFill}
            style={{ width: `${percent}%` }}
          />
        </div>
      </div>
      <div className={styles.logBox}>
        {logs.map((log, i) => (
          <div
            key={i}
            className={`${styles.logLine} ${
              log.level === 'error'
                ? styles.logError
                : log.level === 'warning'
                ? styles.logWarning
                : styles.logInfo
            }`}
          >
            [{log.level.toUpperCase()}] {log.message}
          </div>
        ))}
        <div ref={logEndRef} />
      </div>
    </div>
  )
}
```

- [ ] **Step 3: Create ReportPreview component**

Create `frontend/src/components/ReportPreview.tsx`:

```typescript
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useAppStore } from '../stores/appStore'
import { useElectron } from '../hooks/useElectron'
import styles from './ResultPanel.module.css'

export function ReportPreview() {
  const reportContent = useAppStore((s) => s.reportContent)
  const reportPath = useAppStore((s) => s.reportPath)
  const showToast = useAppStore((s) => s.showToast)
  const { openInFolder } = useElectron()

  function handleCopy() {
    navigator.clipboard.writeText(reportContent)
    showToast('已复制到剪贴板', 'success')
  }

  async function handleOpenFolder() {
    if (reportPath) {
      await openInFolder(reportPath)
    }
  }

  function handleSaveAs() {
    const blob = new Blob([reportContent], { type: 'text/markdown' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'daily-report.md'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <>
      <div className={styles.actionBar}>
        <button className={styles.actionBtn} onClick={handleCopy}>
          复制 Markdown
        </button>
        <button className={styles.actionBtn} onClick={handleSaveAs}>
          另存为
        </button>
        {reportPath && (
          <button className={styles.actionBtn} onClick={handleOpenFolder}>
            打开文件位置
          </button>
        )}
      </div>
      <div className={styles.reportContainer}>
        <div className={styles.markdown}>
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {reportContent}
          </ReactMarkdown>
        </div>
      </div>
    </>
  )
}
```

- [ ] **Step 4: Create HistoryList component**

Create `frontend/src/components/HistoryList.tsx`:

```typescript
import { useEffect } from 'react'
import { useAppStore } from '../stores/appStore'
import { useApi } from '../hooks/useApi'
import styles from './ResultPanel.module.css'

export function HistoryList() {
  const historyReports = useAppStore((s) => s.historyReports)
  const setReportResult = useAppStore((s) => s.setReportResult)
  const { loadReports, loadReportContent } = useApi()

  useEffect(() => {
    loadReports()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function handleClick(name: string) {
    const content = await loadReportContent(name)
    if (content !== null) {
      setReportResult(content, null)
    }
  }

  if (historyReports.length === 0) return null

  return (
    <div className={styles.historyContainer}>
      <h3 className={styles.historyTitle}>历史日报</h3>
      {historyReports.map((r) => (
        <div
          key={r.name}
          className={styles.historyItem}
          onClick={() => handleClick(r.name)}
        >
          <span className={styles.historyName}>{r.name}</span>
          <span className={styles.historyDate}>
            {new Date(r.mtime * 1000).toLocaleString()}
          </span>
        </div>
      ))}
    </div>
  )
}
```

- [ ] **Step 5: Create ResultPanel component**

Create `frontend/src/components/ResultPanel.tsx`:

```typescript
import { useAppStore } from '../stores/appStore'
import { ProgressLog } from './ProgressLog'
import { ReportPreview } from './ReportPreview'
import { HistoryList } from './HistoryList'
import styles from './ResultPanel.module.css'

export function ResultPanel() {
  const isGenerating = useAppStore((s) => s.isGenerating)
  const stage = useAppStore((s) => s.stage)
  const reportContent = useAppStore((s) => s.reportContent)

  return (
    <div className={styles.panel}>
      {isGenerating && <ProgressLog />}
      {!isGenerating && reportContent && <ReportPreview />}
      {!isGenerating && !reportContent && stage !== 'error' && (
        <div className={styles.emptyState}>
          填写左侧配置并点击"生成日报"
        </div>
      )}
      <HistoryList />
    </div>
  )
}
```

- [ ] **Step 6: Verify TypeScript compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 7: Commit**

```bash
git add frontend/src/components/
git commit -m "feat: add ResultPanel, ProgressLog, ReportPreview, HistoryList"
```

---

## Task 9: Frontend Components — SettingsModal and Toast

**Files:**
- Create: `frontend/src/components/SettingsModal.tsx`
- Create: `frontend/src/components/Toast.tsx`
- Create: `frontend/src/components/SettingsModal.module.css`
- Create: `frontend/src/components/Toast.module.css`

- [ ] **Step 1: Create Toast.module.css**

Create `frontend/src/components/Toast.module.css`:

```css
.toast {
  position: fixed;
  top: 20px;
  right: 20px;
  padding: 12px 20px;
  border-radius: 6px;
  color: white;
  font-size: 14px;
  z-index: 1000;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  animation: slideIn 0.3s ease;
}

@keyframes slideIn {
  from { transform: translateX(100%); opacity: 0; }
  to { transform: translateX(0); opacity: 1; }
}

.success { background: #4caf50; }
.error { background: #f44336; }
.info { background: #2196f3; }
```

- [ ] **Step 2: Create Toast component**

Create `frontend/src/components/Toast.tsx`:

```typescript
import { useEffect } from 'react'
import { useAppStore } from '../stores/appStore'
import styles from './Toast.module.css'

export function Toast() {
  const toastMessage = useAppStore((s) => s.toastMessage)
  const toastType = useAppStore((s) => s.toastType)
  const clearToast = useAppStore((s) => s.clearToast)

  useEffect(() => {
    if (toastMessage) {
      const timer = setTimeout(clearToast, 3000)
      return () => clearTimeout(timer)
    }
  }, [toastMessage, clearToast])

  if (!toastMessage) return null

  return (
    <div className={`${styles.toast} ${styles[toastType || 'info']}`}>
      {toastMessage}
    </div>
  )
}
```

- [ ] **Step 3: Create SettingsModal.module.css**

Create `frontend/src/components/SettingsModal.module.css`:

```css
.overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 999;
}

.modal {
  background: white;
  border-radius: 8px;
  width: 600px;
  max-height: 80vh;
  overflow-y: auto;
  padding: 24px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
}

.title {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 20px 0;
}

.section {
  margin-bottom: 20px;
}

.sectionTitle {
  font-size: 14px;
  font-weight: 600;
  color: #555;
  margin-bottom: 10px;
  padding-bottom: 6px;
  border-bottom: 1px solid #eee;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 10px;
}

.fieldLabel {
  font-size: 13px;
  color: #666;
}

.fieldInput {
  padding: 6px 10px;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 14px;
}

.actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  margin-top: 20px;
}

.btn {
  padding: 8px 20px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  border: none;
}

.btnSave {
  background: #4a9eff;
  color: white;
}

.btnSave:hover {
  background: #3a8eef;
}

.btnCancel {
  background: #e0e0e0;
  color: #333;
}

.btnCancel:hover {
  background: #d0d0d0;
}
```

- [ ] **Step 4: Create SettingsModal component**

Create `frontend/src/components/SettingsModal.tsx`:

```typescript
import { useState, useEffect } from 'react'
import { useAppStore } from '../stores/appStore'
import { useApi } from '../hooks/useApi'
import styles from './SettingsModal.module.css'

interface SettingsModalProps {
  onClose: () => void
}

export function SettingsModal({ onClose }: SettingsModalProps) {
  const settings = useAppStore((s) => s.settings)
  const { loadConfig, saveConfig } = useApi()
  const [localConfig, setLocalConfig] = useState<Record<string, unknown>>({})

  useEffect(() => {
    loadConfig().then((config) => {
      if (config) setLocalConfig(config)
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function handleSave() {
    saveConfig(localConfig)
    onClose()
  }

  function updateProvider(providerName: string, field: string, value: string) {
    const ai = (localConfig.ai || {}) as Record<string, unknown>
    const providers = (ai.providers || {}) as Record<string, Record<string, string>>
    providers[providerName] = { ...providers[providerName], [field]: value }
    setLocalConfig({
      ...localConfig,
      ai: { ...ai, providers },
    })
  }

  function updateReport(field: string, value: string) {
    const report = (localConfig.report || {}) as Record<string, string>
    setLocalConfig({
      ...localConfig,
      report: { ...report, [field]: value },
    })
  }

  const aiConfig = (localConfig.ai || {}) as Record<string, unknown>
  const providers = (aiConfig.providers || {}) as Record<string, Record<string, string>>
  const reportConfig = (localConfig.report || {}) as Record<string, string>

  return (
    <div className={styles.overlay} onClick={onClose}>
      <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
        <h2 className={styles.title}>设置</h2>

        <div className={styles.section}>
          <h3 className={styles.sectionTitle}>AI 提供商配置</h3>
          <div className={styles.field}>
            <label className={styles.fieldLabel}>默认提供商</label>
            <select
              className={styles.fieldInput}
              value={(aiConfig.default_provider as string) || 'deepseek'}
              onChange={(e) =>
                setLocalConfig({
                  ...localConfig,
                  ai: { ...aiConfig, default_provider: e.target.value },
                })
              }
            >
              {Object.keys(providers).map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          </div>

          {Object.entries(providers).map(([name, config]) => (
            <div key={name} style={{ marginTop: '16px' }}>
              <h4 style={{ fontSize: '13px', color: '#666', marginBottom: '8px' }}>
                {name}
              </h4>
              <div className={styles.field}>
                <label className={styles.fieldLabel}>API Key</label>
                <input
                  className={styles.fieldInput}
                  type="password"
                  value={config.api_key || ''}
                  onChange={(e) => updateProvider(name, 'api_key', e.target.value)}
                  placeholder="Enter API key"
                />
              </div>
              <div className={styles.field}>
                <label className={styles.fieldLabel}>Model</label>
                <input
                  className={styles.fieldInput}
                  type="text"
                  value={config.model || ''}
                  onChange={(e) => updateProvider(name, 'model', e.target.value)}
                />
              </div>
            </div>
          ))}
        </div>

        <div className={styles.section}>
          <h3 className={styles.sectionTitle}>报告输出配置</h3>
          <div className={styles.field}>
            <label className={styles.fieldLabel}>输出目录</label>
            <input
              className={styles.fieldInput}
              type="text"
              value={reportConfig.output_dir || './reports'}
              onChange={(e) => updateReport('output_dir', e.target.value)}
            />
          </div>
          <div className={styles.field}>
            <label className={styles.fieldLabel}>文件名模式</label>
            <input
              className={styles.fieldInput}
              type="text"
              value={reportConfig.filename_pattern || 'daily-report-{date}.md'}
              onChange={(e) => updateReport('filename_pattern', e.target.value)}
            />
          </div>
        </div>

        <div className={styles.actions}>
          <button className={`${styles.btn} ${styles.btnCancel}`} onClick={onClose}>
            取消
          </button>
          <button className={`${styles.btn} ${styles.btnSave}`} onClick={handleSave}>
            保存
          </button>
        </div>
      </div>
    </div>
  )
}
```

- [ ] **Step 5: Verify TypeScript compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/
git commit -m "feat: add SettingsModal and Toast components"
```

---

## Task 10: Frontend — Assemble App Layout

**Files:**
- Modify: `frontend/src/App.tsx`
- Create: `frontend/src/App.module.css`

- [ ] **Step 1: Create App.module.css**

Create `frontend/src/App.module.css`:

```css
.app {
  height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC',
    'Microsoft YaHei', sans-serif;
}

.header {
  height: 48px;
  background: #2c2c2c;
  color: white;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  flex-shrink: 0;
}

.title {
  font-size: 15px;
  font-weight: 600;
}

.settingsBtn {
  background: transparent;
  border: none;
  color: white;
  cursor: pointer;
  font-size: 14px;
  padding: 6px 12px;
  border-radius: 4px;
}

.settingsBtn:hover {
  background: rgba(255, 255, 255, 0.1);
}

.main {
  flex: 1;
  display: flex;
  overflow: hidden;
}
```

- [ ] **Step 2: Rewrite App.tsx with full layout**

Replace `frontend/src/App.tsx`:

```typescript
import { useState } from 'react'
import { ConfigPanel } from './components/ConfigPanel'
import { ResultPanel } from './components/ResultPanel'
import { SettingsModal } from './components/SettingsModal'
import { Toast } from './components/Toast'
import styles from './App.module.css'

function App() {
  const [showSettings, setShowSettings] = useState(false)

  return (
    <div className={styles.app}>
      <header className={styles.header}>
        <span className={styles.title}>Daily Report Agent</span>
        <button
          className={styles.settingsBtn}
          onClick={() => setShowSettings(true)}
        >
          设置
        </button>
      </header>
      <main className={styles.main}>
        <ConfigPanel />
        <ResultPanel />
      </main>
      {showSettings && <SettingsModal onClose={() => setShowSettings(false)} />}
      <Toast />
    </div>
  )
}

export default App
```

- [ ] **Step 3: Verify TypeScript compiles**

Run: `cd frontend && npx tsc --noEmit`
Expected: No errors

- [ ] **Step 4: Verify build succeeds**

Run: `cd frontend && npm run build`
Expected: Build succeeds, output in `dist/`

- [ ] **Step 5: Commit**

```bash
git add frontend/src/App.tsx frontend/src/App.module.css
git commit -m "feat: assemble App layout with header, ConfigPanel, ResultPanel"
```

---

## Task 11: Electron Main Process and Preload Script

**Files:**
- Create: `package.json` (root workspace)
- Create: `electron/package.json`
- Create: `electron/main.js`
- Create: `electron/preload.js`

- [ ] **Step 1: Create root package.json**

Create `package.json` at project root:

```json
{
  "name": "daily-report-agent-desktop",
  "private": true,
  "version": "1.0.0",
  "workspaces": ["electron", "frontend"],
  "scripts": {
    "dev": "concurrently -k \"npm:dev:frontend\" \"npm:dev:backend\" \"npm:dev:electron\"",
    "dev:frontend": "cd frontend && npm run dev",
    "dev:backend": "python -m src.server",
    "dev:electron": "wait-on http://localhost:5173 && cross-env ELECTRON_IS_DEV=1 electron electron/main.js",
    "build": "cd frontend && npm run build",
    "start": "electron electron/main.js"
  },
  "devDependencies": {
    "concurrently": "^8.2.0",
    "cross-env": "^7.0.3",
    "wait-on": "^7.2.0"
  }
}
```

- [ ] **Step 2: Create electron/package.json**

Create `electron/package.json`:

```json
{
  "name": "daily-report-electron",
  "private": true,
  "version": "1.0.0",
  "main": "main.js",
  "dependencies": {
    "electron": "^31.0.0"
  }
}
```

- [ ] **Step 3: Create preload.js**

Create `electron/preload.js`:

```javascript
const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('electronAPI', {
  selectDirectory: () => ipcRenderer.invoke('dialog:selectDirectory'),
  openInFolder: (path) => ipcRenderer.invoke('shell:openInFolder', path),
  platform: process.platform
})
```

- [ ] **Step 4: Create main.js**

Create `electron/main.js`:

```javascript
const { app, BrowserWindow, dialog, shell, ipcMain } = require('electron')
const { spawn } = require('child_process')
const path = require('path')

const isDev = process.env.ELECTRON_IS_DEV === '1'

let mainWindow = null
let pythonProcess = null
let serverPort = null

function startPythonServer() {
  return new Promise((resolve, reject) => {
    const pythonCommand = process.env.PYTHON_CMD || 'python'
    pythonProcess = spawn(pythonCommand, ['-m', 'src.server'], {
      cwd: process.cwd(),
      env: { ...process.env },
    })

    let resolved = false

    pythonProcess.stdout.on('data', (data) => {
      const text = data.toString()
      console.log('[python]', text.trim())
      const match = text.match(/SERVER_PORT=(\d+)/)
      if (match && !resolved) {
        resolved = true
        serverPort = match[1]
        resolve(serverPort)
      }
    })

    pythonProcess.stderr.on('data', (data) => {
      console.error('[python-err]', data.toString().trim())
    })

    pythonProcess.on('error', (err) => {
      if (!resolved) {
        resolved = true
        reject(new Error(`Failed to start Python: ${err.message}`))
      }
    })

    pythonProcess.on('exit', (code) => {
      console.log(`Python process exited with code ${code}`)
      if (!resolved) {
        resolved = true
        reject(new Error(`Python exited early with code ${code}`))
      }
    })

    // Timeout: if no port in 10 seconds, fail
    setTimeout(() => {
      if (!resolved) {
        resolved = true
        reject(new Error('Timeout: Python server did not start within 10s'))
      }
    }, 10000)
  })
}

function createWindow(port) {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    minWidth: 900,
    minHeight: 600,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  })

  if (isDev) {
    mainWindow.loadURL(`http://localhost:5173?port=${port}`)
    mainWindow.webContents.openDevTools()
  } else {
    const distPath = path.join(__dirname, '..', 'frontend', 'dist', 'index.html')
    mainWindow.loadFile(distPath, { query: { port } })
  }

  mainWindow.on('closed', () => {
    mainWindow = null
  })
}

// IPC handlers
ipcMain.handle('dialog:selectDirectory', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    properties: ['openDirectory'],
  })
  if (result.canceled || result.filePaths.length === 0) {
    return null
  }
  return result.filePaths[0]
})

ipcMain.handle('shell:openInFolder', async (event, filePath) => {
  shell.showItemInFolder(filePath)
})

app.whenReady().then(async () => {
  try {
    const port = await startPythonServer()
    console.log(`Python server started on port ${port}`)
    createWindow(port)
  } catch (err) {
    const { dialog } = require('electron')
    dialog.showErrorBox(
      'Backend Error',
      `Failed to start Python backend:\n${err.message}\n\nPlease ensure Python is installed and dependencies are installed (pip install -r requirements.txt)`
    )
    app.quit()
  }
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})

app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0 && serverPort) {
    createWindow(serverPort)
  }
})

app.on('before-quit', () => {
  if (pythonProcess) {
    try {
      pythonProcess.kill()
    } catch (e) {
      console.error('Failed to kill Python process:', e)
    }
  }
})
```

- [ ] **Step 5: Install root deps**

Run: `cd "d:\workSpaceForCC\Agent-daily- report" && npm install`
Expected: Dependencies installed, workspaces linked

- [ ] **Step 6: Verify Electron starts (dev mode)**

First start FastAPI manually in one terminal:
Run: `python -m src.server`
Expected: Console prints `SERVER_PORT=<port>`

Then in another terminal:
Run: `cd "d:\workSpaceForCC\Agent-daily- report" && set ELECTRON_IS_DEV=1 && npx electron electron/main.js`
Expected: Electron window opens, loads frontend from Vite dev server, displays the app UI

(Stop both processes after verifying)

- [ ] **Step 7: Commit**

```bash
git add package.json electron/
git commit -m "feat: add Electron main process, preload, and npm workspace"
```

---

## Task 12: Frontend Component Tests

**Files:**
- Create: `frontend/src/__tests__/ConfigPanel.test.tsx`
- Create: `frontend/src/__tests__/ProgressLog.test.tsx`
- Create: `frontend/src/__tests__/ReportPreview.test.tsx`

- [ ] **Step 1: Create ConfigPanel test**

Create `frontend/src/__tests__/ConfigPanel.test.tsx`:

```typescript
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ConfigPanel } from '../components/ConfigPanel'

// Mock the hooks
vi.mock('../hooks/useApi', () => ({
  useApi: () => ({
    fetchCommits: vi.fn().mockResolvedValue([]),
    loadProviders: vi.fn().mockResolvedValue({ default: 'deepseek', providers: ['deepseek', 'openai'] }),
    loadConfig: vi.fn(),
    saveConfig: vi.fn(),
    loadReports: vi.fn(),
    loadReportContent: vi.fn(),
  }),
}))

vi.mock('../hooks/useWebSocket', () => ({
  useWebSocket: () => ({
    generate: vi.fn(),
    cancel: vi.fn(),
  }),
}))

vi.mock('../hooks/useElectron', () => ({
  useElectron: () => ({
    isElectron: false,
    selectDirectory: vi.fn(),
    openInFolder: vi.fn(),
  }),
}))

describe('ConfigPanel', () => {
  it('renders panel title', () => {
    render(<ConfigPanel />)
    expect(screen.getByText('日报生成配置')).toBeInTheDocument()
  })

  it('disables generate button when no repo path', () => {
    render(<ConfigPanel />)
    const generateBtn = screen.getByText('生成日报')
    expect(generateBtn).toBeDisabled()
  })

  it('disables dry-run button when no repo path', () => {
    render(<ConfigPanel />)
    const dryRunBtn = screen.getByText('预览提交')
    expect(dryRunBtn).toBeDisabled()
  })

  it('renders date range inputs', () => {
    render(<ConfigPanel />)
    expect(screen.getByText('日期范围')).toBeInTheDocument()
  })
})
```

- [ ] **Step 2: Create ProgressLog test**

Create `frontend/src/__tests__/ProgressLog.test.tsx`:

```typescript
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ProgressLog } from '../components/ProgressLog'
import { useAppStore } from '../stores/appStore'

describe('ProgressLog', () => {
  it('renders stage label', () => {
    useAppStore.setState({ stage: 'extracting', logs: [] })
    render(<ProgressLog />)
    expect(screen.getByText('提取 Git 提交')).toBeInTheDocument()
  })

  it('renders log messages', () => {
    useAppStore.setState({
      stage: 'analyzing',
      logs: [
        { level: 'info', message: 'Found 15 commits', timestamp: Date.now() },
        { level: 'warning', message: 'No API key set', timestamp: Date.now() },
      ],
    })
    render(<ProgressLog />)
    expect(screen.getByText('[INFO] Found 15 commits')).toBeInTheDocument()
    expect(screen.getByText('[WARNING] No API key set')).toBeInTheDocument()
  })

  it('shows 100% progress when done', () => {
    useAppStore.setState({ stage: 'done', logs: [] })
    const { container } = render(<ProgressLog />)
    const fill = container.querySelector('[class*="progressFill"]')
    expect(fill).toHaveStyle('width: 100%')
  })
})
```

- [ ] **Step 3: Create ReportPreview test**

Create `frontend/src/__tests__/ReportPreview.test.tsx`:

```typescript
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ReportPreview } from '../components/ReportPreview'
import { useAppStore } from '../stores/appStore'

vi.mock('../hooks/useElectron', () => ({
  useElectron: () => ({
    isElectron: false,
    selectDirectory: vi.fn(),
    openInFolder: vi.fn(),
  }),
}))

describe('ReportPreview', () => {
  it('renders markdown content', () => {
    useAppStore.setState({
      reportContent: '# Test Report\n\nThis is a test.',
      reportPath: null,
    })
    render(<ReportPreview />)
    expect(screen.getByText('Test Report')).toBeInTheDocument()
    expect(screen.getByText('This is a test.')).toBeInTheDocument()
  })

  it('renders action buttons', () => {
    useAppStore.setState({
      reportContent: '# Report',
      reportPath: null,
    })
    render(<ReportPreview />)
    expect(screen.getByText('复制 Markdown')).toBeInTheDocument()
    expect(screen.getByText('另存为')).toBeInTheDocument()
  })

  it('shows open folder button when reportPath exists', () => {
    useAppStore.setState({
      reportContent: '# Report',
      reportPath: '/tmp/report.md',
    })
    render(<ReportPreview />)
    expect(screen.getByText('打开文件位置')).toBeInTheDocument()
  })

  it('does not show open folder button when no reportPath', () => {
    useAppStore.setState({
      reportContent: '# Report',
      reportPath: null,
    })
    render(<ReportPreview />)
    expect(screen.queryByText('打开文件位置')).not.toBeInTheDocument()
  })
})
```

- [ ] **Step 4: Run frontend tests**

Run: `cd frontend && npx vitest run`
Expected: All tests pass

- [ ] **Step 5: Commit**

```bash
git add frontend/src/__tests__/
git commit -m "test: add frontend component tests for ConfigPanel, ProgressLog, ReportPreview"
```

---

## Final Verification

- [ ] **Step 1: Run all Python tests**

Run: `pytest -v`
Expected: All tests pass (163+ original + new server tests)

- [ ] **Step 2: Run all frontend tests**

Run: `cd frontend && npx vitest run`
Expected: All frontend tests pass

- [ ] **Step 3: Build frontend**

Run: `cd frontend && npm run build`
Expected: Build succeeds

- [ ] **Step 4: Verify Electron app starts in dev mode**

Run: `npm run dev`
Expected: Vite + FastAPI + Electron all start, app window displays UI

- [ ] **Step 5: Verify Electron app starts in production mode**

Run: `npm start`
Expected: Electron window opens, loads from `frontend/dist/`, Python server starts

- [ ] **Step 6: Final commit**

```bash
git add -A
git commit -m "feat: complete Electron GUI for Daily Report Agent"
```
