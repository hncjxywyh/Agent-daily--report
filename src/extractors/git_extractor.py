from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
import git


@dataclass
class CommitInfo:
    """Data class for storing Git commit information"""
    hash: str
    author: str
    email: str
    message: str
    timestamp: datetime
    files: List[str]
    insertions: int
    deletions: int


class GitExtractor:
    """Extracts commit information from Git repositories"""

    def __init__(self, repo_path: str):
        """Initialize GitExtractor with repository path

        Args:
            repo_path: Path to Git repository

        Raises:
            ValueError: If path is not a valid Git repository
        """
        try:
            self.repo = git.Repo(repo_path)
        except (git.InvalidGitRepositoryError, git.exc.NoSuchPathError) as e:
            raise ValueError(f"Not a valid Git repository: {repo_path}") from e

    def extract_commits(self, from_date: datetime, to_date: datetime) -> List[CommitInfo]:
        """Extract commits within specified date range

        Args:
            from_date: Start date for filtering commits
            to_date: End date for filtering commits

        Returns:
            List of CommitInfo objects sorted by timestamp (oldest first)
        """
        commits = []

        # Iterate through all commits in the repository
        for commit in self.repo.iter_commits():
            # Convert commit time to datetime
            commit_date = datetime.fromtimestamp(commit.committed_date)

            # Filter by date range
            if from_date <= commit_date <= to_date:
                commit_info = self._create_commit_info(commit)
                commits.append(commit_info)

        # Sort by timestamp (oldest first)
        commits.sort(key=lambda c: c.timestamp)

        return commits

    def _create_commit_info(self, commit: git.Commit) -> CommitInfo:
        """Create CommitInfo from Git commit object

        Args:
            commit: Git commit object

        Returns:
            CommitInfo object
        """
        # Get list of modified files
        files = []
        if commit.parents:
            # Compare with parent commit
            diffs = commit.parents[0].diff(commit)
            for diff in diffs:
                if diff.a_path:
                    files.append(diff.a_path)
                if diff.b_path and diff.b_path != diff.a_path:
                    files.append(diff.b_path)
        else:
            # Initial commit - all files are new
            files = [item.path for item in commit.tree.traverse()]

        # Calculate insertions and deletions
        insertions = 0
        deletions = 0
        if commit.parents:
            stats = commit.stats
            insertions = stats.total.get('insertions', 0)
            deletions = stats.total.get('deletions', 0)

        return CommitInfo(
            hash=commit.hexsha,
            author=str(commit.author),
            email=str(commit.author.email),
            message=commit.message.strip(),
            timestamp=datetime.fromtimestamp(commit.committed_date),
            files=files,
            insertions=insertions,
            deletions=deletions
        )
