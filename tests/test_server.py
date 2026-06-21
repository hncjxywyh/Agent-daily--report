"""Tests for FastAPI server endpoints."""

import pytest
from httpx import AsyncClient, ASGITransport
from src.server import app


@pytest.fixture
async def client():
    """Async HTTP client for testing API endpoints."""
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
async def test_update_config(client, tmp_path_factory):
    """Test update config writes back to yaml"""
    import os
    import tempfile
    from src.server import app, CONFIG_PATH
    from src.utils.config_manager import ConfigManager

    # Create temp config file
    tmpdir = tempfile.mkdtemp()
    config_file = os.path.join(tmpdir, "config.yaml")
    with open(config_file, 'w', encoding='utf-8') as f:
        f.write("ai:\n  default_provider: deepseek\n  providers:\n    deepseek:\n      model: deepseek-chat\n")

    # Monkey-patch CONFIG_PATH for this test
    import src.server as server_module
    original_path = server_module.CONFIG_PATH
    server_module.CONFIG_PATH = config_file
    try:
        response = await client.put("/api/config", json={
            "ai": {"default_provider": "openai", "providers": {"openai": {"model": "gpt-4"}}}
        })
        assert response.status_code == 200
        assert response.json()["status"] == "saved"

        # Verify it was written
        manager = ConfigManager(config_file)
        assert manager.get("ai.default_provider") == "openai"
    finally:
        server_module.CONFIG_PATH = original_path


@pytest.fixture
def temp_git_repo():
    """Create a temporary git repo with a commit for testing."""
    import git
    import tempfile
    import shutil
    tmpdir = tempfile.mkdtemp()
    repo = git.Repo.init(tmpdir)
    with repo.config_writer() as cw:
        cw.set_value("user", "name", "Test User")
        cw.set_value("user", "email", "test@test.com")
    import os
    with open(os.path.join(tmpdir, "README.md"), 'w') as f:
        f.write("# Test")
    repo.index.add(["README.md"])
    repo.index.commit("Initial commit")
    yield tmpdir
    repo.close()
    shutil.rmtree(tmpdir, ignore_errors=True)


@pytest.mark.asyncio
async def test_get_commits(client, temp_git_repo):
    """Test dry-run commit extraction endpoint"""
    import tempfile
    import os
    import src.server as server_module

    # Use a temp config without default_branch to avoid branch mismatch
    tmpdir = tempfile.mkdtemp()
    config_file = os.path.join(tmpdir, "config.yaml")
    with open(config_file, 'w', encoding='utf-8') as f:
        f.write("git:\n  max_commits: 100\n  include_merge_commits: false\n")

    original_path = server_module.CONFIG_PATH
    server_module.CONFIG_PATH = config_file
    try:
        response = await client.get(
            "/api/commits",
            params={"repo": temp_git_repo, "from": "2020-01-01", "to": "2030-01-01"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "commits" in data
        assert len(data["commits"]) >= 1
        commit = data["commits"][0]
        assert "time" in commit
        assert "message" in commit
        assert "author" in commit
    finally:
        server_module.CONFIG_PATH = original_path


@pytest.mark.asyncio
async def test_get_commits_invalid_repo(client):
    """Test commits endpoint with invalid repo path"""
    response = await client.get(
        "/api/commits",
        params={"repo": "/nonexistent/path", "from": "2024-01-01", "to": "2024-01-02"}
    )
    assert response.status_code == 400
    assert "detail" in response.json()


@pytest.mark.asyncio
async def test_get_commits_invalid_date(client, temp_git_repo):
    """Test commits endpoint with invalid date format"""
    response = await client.get(
        "/api/commits",
        params={"repo": temp_git_repo, "from": "invalid", "to": "2024-01-02"}
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_get_reports_list(client):
    """Test reports listing endpoint"""
    import tempfile
    import os
    tmpdir = tempfile.mkdtemp()
    report_dir = os.path.join(tmpdir, "reports")
    os.makedirs(report_dir)
    with open(os.path.join(report_dir, "report-2024-01-01.md"), 'w', encoding='utf-8') as f:
        f.write("# Report 1")
    with open(os.path.join(report_dir, "report-2024-01-02.md"), 'w', encoding='utf-8') as f:
        f.write("# Report 2")

    response = await client.get("/api/reports", params={"dir": report_dir})
    assert response.status_code == 200
    data = response.json()
    assert "reports" in data
    assert len(data["reports"]) == 2


@pytest.mark.asyncio
async def test_get_reports_empty_dir(client):
    """Test reports listing with non-existent directory"""
    response = await client.get("/api/reports", params={"dir": "/nonexistent/path"})
    assert response.status_code == 200
    assert response.json() == {"reports": []}


@pytest.mark.asyncio
async def test_get_report_content(client):
    """Test reading a specific report's content"""
    import tempfile
    import os
    tmpdir = tempfile.mkdtemp()
    report_dir = os.path.join(tmpdir, "reports")
    os.makedirs(report_dir)
    with open(os.path.join(report_dir, "test-report.md"), 'w', encoding='utf-8') as f:
        f.write("# Test Report Content")

    response = await client.get("/api/reports/test-report.md", params={"dir": report_dir})
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "test-report.md"
    assert "# Test Report Content" in data["content"]


@pytest.mark.asyncio
async def test_get_report_not_found(client):
    """Test reading a non-existent report"""
    response = await client.get("/api/reports/nonexistent.md", params={"dir": "/tmp"})
    assert response.status_code == 404
