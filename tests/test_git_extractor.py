import os
import tempfile
from datetime import datetime, timedelta
import git
import pytest
from src.extractors.git_extractor import GitExtractor, CommitInfo


@pytest.fixture
def temp_repo():
    """Create a temporary Git repository for testing"""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo = git.Repo.init(tmpdir)

        # Create initial commit
        readme_path = os.path.join(tmpdir, "README.md")
        with open(readme_path, 'w') as f:
            f.write("# Test Project")
        repo.index.add(["README.md"])
        repo.index.commit("Initial commit")

        # Create second commit
        main_path = os.path.join(tmpdir, "main.py")
        with open(main_path, 'w') as f:
            f.write("print('Hello, World!')")
        repo.index.add(["main.py"])
        repo.index.commit("Add main.py")

        yield tmpdir, repo


def test_extract_commits_basic(temp_repo):
    """Test basic commit extraction"""
    tmpdir, repo = temp_repo
    extractor = GitExtractor(tmpdir)

    # Get all commits
    from_date = datetime.now() - timedelta(days=1)
    to_date = datetime.now() + timedelta(days=1)

    commits = extractor.extract_commits(from_date, to_date)

    assert len(commits) == 2
    assert all(isinstance(c, CommitInfo) for c in commits)
    # Commits are sorted by timestamp (oldest first)
    messages = [c.message for c in commits]
    assert "Initial commit" in messages
    assert "Add main.py" in messages


def test_extract_commits_with_time_filter(temp_repo):
    """Test commit extraction with time filtering"""
    tmpdir, repo = temp_repo
    extractor = GitExtractor(tmpdir)

    # Get commits from future (should be empty)
    from_date = datetime.now() + timedelta(days=1)
    to_date = datetime.now() + timedelta(days=2)

    commits = extractor.extract_commits(from_date, to_date)
    assert len(commits) == 0


def test_commit_info_structure(temp_repo):
    """Test CommitInfo data structure"""
    tmpdir, repo = temp_repo
    extractor = GitExtractor(tmpdir)

    from_date = datetime.now() - timedelta(days=1)
    to_date = datetime.now() + timedelta(days=1)

    commits = extractor.extract_commits(from_date, to_date)
    commit = commits[0]

    assert hasattr(commit, 'hash')
    assert hasattr(commit, 'author')
    assert hasattr(commit, 'email')
    assert hasattr(commit, 'message')
    assert hasattr(commit, 'timestamp')
    assert hasattr(commit, 'files')
    assert hasattr(commit, 'insertions')
    assert hasattr(commit, 'deletions')

    assert isinstance(commit.hash, str)
    assert isinstance(commit.author, str)
    assert isinstance(commit.message, str)
    assert isinstance(commit.files, list)


def test_extract_commits_sorted_by_time(temp_repo):
    """Test that commits are sorted by time (oldest first)"""
    tmpdir, repo = temp_repo
    extractor = GitExtractor(tmpdir)

    from_date = datetime.now() - timedelta(days=1)
    to_date = datetime.now() + timedelta(days=1)

    commits = extractor.extract_commits(from_date, to_date)

    # Commits should be sorted by timestamp (oldest first)
    for i in range(len(commits) - 1):
        assert commits[i].timestamp <= commits[i+1].timestamp


def test_invalid_repo_path():
    """Test extraction with invalid repository path"""
    with pytest.raises((ValueError, Exception)):
        extractor = GitExtractor("/nonexistent/path")
