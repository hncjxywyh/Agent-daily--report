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

    def __init__(self, repo_path: str, max_commits: int = 100,
                 include_merge_commits: bool = False, default_branch: str = None):
        """Initialize GitExtractor with repository path

        Args:
            repo_path: Path to Git repository
            max_commits: Maximum number of commits to extract (default: 100)
            include_merge_commits: Whether to include merge commits (default: False)
            default_branch: Default branch name (e.g., 'main'). If None, uses current branch.

        Raises:
            ValueError: If path is not a valid Git repository
        """
        try:
            self.repo = git.Repo(repo_path)
        except (git.InvalidGitRepositoryError, git.exc.NoSuchPathError) as e:
            raise ValueError(f"Not a valid Git repository: {repo_path}") from e

        self.max_commits = max_commits
        self.include_merge_commits = include_merge_commits
        self.default_branch = default_branch

    def extract_commits(self, from_date: datetime, to_date: datetime,
                        max_commits: int = None,
                        include_merge_commits: bool = None) -> List[CommitInfo]:
        """Extract commits within specified date range

        Uses Git-level filtering (since/until/no_merges/max_count) for performance,
        with an additional Python-level date filter for precision.

        Args:
            from_date: Start date for filtering commits
            to_date: End date for filtering commits
            max_commits: Override max commits (default: uses instance setting)
            include_merge_commits: Override merge commit setting (default: uses instance setting)

        Returns:
            List of CommitInfo objects sorted by timestamp (oldest first)
        """
        # Use parameter overrides or fall back to instance settings
        effective_max = max_commits if max_commits is not None else self.max_commits
        effective_include_merges = (include_merge_commits
                                    if include_merge_commits is not None
                                    else self.include_merge_commits)

        commits = []

        # Build kwargs for iter_commits to enable Git-level filtering.
        # Passing since/until lets Git skip commits outside the date range
        # at the database level, avoiding full-history traversal on large repos.
        iter_kwargs = {}
        if not effective_include_merges:
            iter_kwargs['no_merges'] = True
        if effective_max:
            iter_kwargs['max_count'] = effective_max

        # Git's --since/--until accept date strings; use ISO format for clarity.
        # Git filters on commit date; we keep a Python-level filter for exact precision.
        iter_kwargs['since'] = from_date.strftime('%Y-%m-%d %H:%M:%S')
        iter_kwargs['until'] = to_date.strftime('%Y-%m-%d %H:%M:%S')

        # Use default_branch as the revision if specified, otherwise iter_commits
        # defaults to the current HEAD
        revision = self.default_branch if self.default_branch else None

        # Iterate through commits with Git-level filtering
        if revision:
            commit_iter = self.repo.iter_commits(revision, **iter_kwargs)
        else:
            commit_iter = self.repo.iter_commits(**iter_kwargs)

        for commit in commit_iter:
            # Convert commit time to datetime
            commit_date = datetime.fromtimestamp(commit.committed_date)

            # Filter by date range (additional Python-level filter for precision,
            # since Git's --since/--until may have timezone/rounding differences)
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
