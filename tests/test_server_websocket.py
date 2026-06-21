"""Tests for WebSocket generation endpoint."""

import pytest
from starlette.testclient import TestClient
from src.server import app


@pytest.fixture
def sync_client():
    """Synchronous test client for WebSocket tests."""
    return TestClient(app)


@pytest.fixture
def temp_git_repo():
    """Create a temporary git repo with a commit."""
    import git
    import tempfile
    import os
    import shutil
    tmpdir = tempfile.mkdtemp()
    repo = git.Repo.init(tmpdir)
    with repo.config_writer() as cw:
        cw.set_value("user", "name", "Test User")
        cw.set_value("user", "email", "test@test.com")
    with open(os.path.join(tmpdir, "README.md"), 'w') as f:
        f.write("# Test")
    repo.index.add(["README.md"])
    repo.index.commit("Initial commit")
    yield tmpdir
    repo.close()
    shutil.rmtree(tmpdir, ignore_errors=True)


@pytest.fixture
def temp_config(temp_git_repo):
    """Create a temp config without default_branch and with dummy API key."""
    import tempfile
    import os
    import src.server as server_module

    tmpdir = tempfile.mkdtemp()
    config_file = os.path.join(tmpdir, "config.yaml")
    with open(config_file, 'w', encoding='utf-8') as f:
        f.write(
            "ai:\n"
            "  default_provider: deepseek\n"
            "  providers:\n"
            "    deepseek:\n"
            "      api_key: dummy-key\n"
            "      model: deepseek-chat\n"
            "git:\n"
            "  max_commits: 100\n"
            "  include_merge_commits: false\n"
            "report:\n"
            "  output_dir: " + tmpdir + "/reports\n"
            "  filename_pattern: \"daily-report-{date}.md\"\n"
            "  date_format: \"%Y-%m-%d\"\n"
        )

    original_path = server_module.CONFIG_PATH
    server_module.CONFIG_PATH = config_file
    yield config_file
    server_module.CONFIG_PATH = original_path


def test_websocket_connection(sync_client, temp_git_repo, temp_config):
    """Test WebSocket connects and receives messages during generation.

    Note: This test triggers generation which will fail on AI call
    (no valid API key), so we expect an error message but verify
    the connection and message structure work.
    """
    with sync_client.websocket_connect("/ws/generate") as websocket:
        websocket.send_json({
            "repo": temp_git_repo,
            "from_date": "2020-01-01",
            "to_date": "2030-01-01",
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


def test_websocket_stage_messages(sync_client, temp_git_repo, temp_config):
    """Test that WebSocket sends stage messages during generation."""
    with sync_client.websocket_connect("/ws/generate") as websocket:
        websocket.send_json({
            "repo": temp_git_repo,
            "from_date": "2020-01-01",
            "to_date": "2030-01-01",
            "provider": "deepseek",
        })

        messages = []
        for _ in range(20):
            msg = websocket.receive_json()
            messages.append(msg)
            if msg["type"] in ("done", "error"):
                break

        # Should receive at least the extracting stage
        stage_msgs = [m for m in messages if m["type"] == "stage"]
        assert len(stage_msgs) > 0
        assert stage_msgs[0]["stage"] == "extracting"


def test_websocket_log_messages(sync_client, temp_git_repo, temp_config):
    """Test that WebSocket sends log messages with commit count."""
    with sync_client.websocket_connect("/ws/generate") as websocket:
        websocket.send_json({
            "repo": temp_git_repo,
            "from_date": "2020-01-01",
            "to_date": "2030-01-01",
            "provider": "deepseek",
        })

        messages = []
        for _ in range(20):
            msg = websocket.receive_json()
            messages.append(msg)
            if msg["type"] in ("done", "error"):
                break

        # Should receive a log message about found commits
        log_msgs = [m for m in messages if m["type"] == "log"]
        assert len(log_msgs) > 0
        assert any("commit" in m["message"].lower() for m in log_msgs)
