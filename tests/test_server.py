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
