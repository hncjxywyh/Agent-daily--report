import os
import tempfile
from datetime import datetime, timedelta
from unittest.mock import patch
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

        # Close repo to release file locks before temp dir cleanup (Windows fix)
        repo.close()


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


def test_extract_commits_uses_since_until_for_git_filtering(temp_repo):
    """Test that since/until are passed to iter_commits for Git-level date filtering"""
    tmpdir, repo = temp_repo
    extractor = GitExtractor(tmpdir)

    from_date = datetime.now() - timedelta(days=1)
    to_date = datetime.now() + timedelta(days=1)

    with patch.object(extractor.repo, 'iter_commits', return_value=iter([])) as mock_iter:
        extractor.extract_commits(from_date, to_date)

    # Verify since/until were passed to iter_commits
    call_kwargs = mock_iter.call_args[1]
    assert 'since' in call_kwargs
    assert 'until' in call_kwargs


def test_extract_commits_uses_default_branch(temp_repo):
    """Test that default_branch is passed as revision to iter_commits"""
    tmpdir, repo = temp_repo
    extractor = GitExtractor(tmpdir, default_branch='main')

    from_date = datetime.now() - timedelta(days=1)
    to_date = datetime.now() + timedelta(days=1)

    with patch.object(extractor.repo, 'iter_commits', return_value=iter([])) as mock_iter:
        extractor.extract_commits(from_date, to_date)

    # The first positional arg should be the branch name
    call_args = mock_iter.call_args[0]
    assert call_args[0] == 'main'


def test_extract_commits_max_count_passed_to_git(temp_repo):
    """Test that max_count is passed to iter_commits for Git-level limiting"""
    tmpdir, repo = temp_repo
    extractor = GitExtractor(tmpdir, max_commits=50)

    from_date = datetime.now() - timedelta(days=1)
    to_date = datetime.now() + timedelta(days=1)

    with patch.object(extractor.repo, 'iter_commits', return_value=iter([])) as mock_iter:
        extractor.extract_commits(from_date, to_date)

    call_kwargs = mock_iter.call_args[1]
    assert call_kwargs.get('max_count') == 50


def test_extract_commits_no_merges_passed_to_git(temp_repo):
    """Test that no_merges=True is passed when include_merge_commits=False"""
    tmpdir, repo = temp_repo
    extractor = GitExtractor(tmpdir, include_merge_commits=False)

    from_date = datetime.now() - timedelta(days=1)
    to_date = datetime.now() + timedelta(days=1)

    with patch.object(extractor.repo, 'iter_commits', return_value=iter([])) as mock_iter:
        extractor.extract_commits(from_date, to_date)

    call_kwargs = mock_iter.call_args[1]
    assert call_kwargs.get('no_merges') == True


@pytest.fixture
def temp_repo_with_merge():
    """Create a temporary Git repository with a merge commit"""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo = git.Repo.init(tmpdir, initial_branch='main')

        # Initial commit on main
        readme_path = os.path.join(tmpdir, "README.md")
        with open(readme_path, 'w') as f:
            f.write("# Test Project")
        repo.index.add(["README.md"])
        repo.index.commit("Initial commit")

        # Create a feature branch and add a commit
        repo.git.checkout('-b', 'feature')
        feature_path = os.path.join(tmpdir, "feature.py")
        with open(feature_path, 'w') as f:
            f.write("print('feature')")
        repo.index.add(["feature.py"])
        repo.index.commit("Add feature")

        # Switch back to main and add a different commit
        repo.git.checkout('main')
        main_path = os.path.join(tmpdir, "main.py")
        with open(main_path, 'w') as f:
            f.write("print('main')")
        repo.index.add(["main.py"])
        repo.index.commit("Add main.py")

        # Merge feature into main (creates a merge commit)
        repo.git.merge('feature', no_ff=True)

        yield tmpdir, repo

        # Close repo to release file locks before temp dir cleanup (Windows fix)
        repo.close()


def test_extract_commits_excludes_merge_commits_by_default(temp_repo_with_merge):
    """Test that merge commits are excluded by default"""
    tmpdir, repo = temp_repo_with_merge
    extractor = GitExtractor(tmpdir, include_merge_commits=False)

    from_date = datetime.now() - timedelta(days=1)
    to_date = datetime.now() + timedelta(days=1)

    commits = extractor.extract_commits(from_date, to_date)

    # Should have 3 commits (initial, feature, main.py) but NOT the merge commit
    # A merge commit typically has "Merge" in its message
    for commit in commits:
        assert not commit.message.startswith("Merge")


def test_extract_commits_includes_merge_commits_when_enabled(temp_repo_with_merge):
    """Test that merge commits are included when include_merge_commits=True"""
    tmpdir, repo = temp_repo_with_merge
    extractor = GitExtractor(tmpdir, include_merge_commits=True)

    from_date = datetime.now() - timedelta(days=1)
    to_date = datetime.now() + timedelta(days=1)

    commits = extractor.extract_commits(from_date, to_date)

    # Should include the merge commit (4 total: initial, feature, main.py, merge)
    merge_commits = [c for c in commits if c.message.startswith("Merge")]
    assert len(merge_commits) >= 1


def test_extract_commits_respects_max_commits_limit(temp_repo):
    """Test that max_commits limits the number of returned commits"""
    tmpdir, repo = temp_repo
    extractor = GitExtractor(tmpdir, max_commits=1)

    from_date = datetime.now() - timedelta(days=1)
    to_date = datetime.now() + timedelta(days=1)

    commits = extractor.extract_commits(from_date, to_date)

    # Should return at most 1 commit
    assert len(commits) <= 1


def test_extract_commits_since_until_filters_old_commits(temp_repo):
    """Test that since/until Git-level filtering excludes commits outside range"""
    tmpdir, repo = temp_repo
    extractor = GitExtractor(tmpdir)

    # Use future date range - should return no commits
    from_date = datetime.now() + timedelta(days=10)
    to_date = datetime.now() + timedelta(days=20)

    commits = extractor.extract_commits(from_date, to_date)
    assert len(commits) == 0
