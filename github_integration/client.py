import os
import logging
from typing import List, Optional
from datetime import datetime, timezone
from github import Github, GithubIntegration, Issue
from github.GithubException import GithubException

logger = logging.getLogger(__name__)


class GitHubClient:
    def __init__(self, token: Optional[str] = None):
        self.token = token or os.getenv("GITHUB_TOKEN")
        if not self.token:
            logger.warning("GITHUB_TOKEN not set, using unauthenticated client (rate limited)")
            self.client = Github()
        else:
            self.client = Github(self.token)

    def get_new_issues(self, repo_name: str, labels: List[str] = None,
                       since: Optional[datetime] = None) -> List[Issue]:
        repo = self.client.get_repo(repo_name)
        issues = repo.get_issues(state="open", since=since or datetime.now(timezone.utc))
        result = []
        for issue in issues:
            if issue.pull_request:
                continue
            if labels:
                issue_labels = [l.name.lower() for l in issue.labels]
                if not any(bl.lower() in issue_labels for bl in labels):
                    continue
            result.append(issue)
        logger.info(f"Found {len(result)} relevant issues in {repo_name}")
        return result

    def get_issue(self, repo_name: str, issue_number: int) -> Optional[Issue]:
        try:
            repo = self.client.get_repo(repo_name)
            return repo.get_issue(issue_number)
        except GithubException as e:
            logger.error(f"Failed to get issue #{issue_number}: {e}")
            return None

    def add_comment(self, repo_name: str, issue_number: int, comment: str):
        repo = self.client.get_repo(repo_name)
        issue = repo.get_issue(issue_number)
        issue.create_comment(comment)
        logger.info(f"Comment added to issue #{issue_number}")
