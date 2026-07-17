import time
import logging
from typing import List
from datetime import datetime, timedelta
from github_integration.client import GitHubClient
from config.settings import Settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IssueWatcher:
    def __init__(self):
        self.settings = Settings()
        self.client = GitHubClient()

    def watch(self, daemon: bool = False):
        if daemon:
            logger.info("Starting bug hunter in daemon mode")
            while True:
                self.check_all_repos()
                time.sleep(self.settings.poll_interval_seconds)
        else:
            self.check_all_repos()

    def check_all_repos(self):
        for repo_config in self.settings.repos:
            repo_name = repo_config["name"]
            labels = repo_config.get("bug_labels", ["bug"])
            since = datetime.now() - timedelta(hours=repo_config.get("lookback_hours", 24))
            issues = self.client.get_new_issues(repo_name, labels=labels, since=since)
            for issue in issues:
                logger.info(f"Found bug issue #{issue.number}: {issue.title}")
                self._process_issue(repo_name, issue)

    def _process_issue(self, repo_name: str, issue):
        from hunter.reproducer import BugReproducer
        reproducer = BugReproducer()
        success, trace = reproducer.reproduce(repo_name, issue)
        if success:
            logger.info(f"Bug reproduced for issue #{issue.number}")
            from hunter.analyzer import BugAnalyzer
            analyzer = BugAnalyzer()
            analysis = analyzer.analyze(repo_name, issue, trace)
            from hunter.fixer import BugFixer
            fixer = BugFixer()
            patch = fixer.generate_fix(repo_name, issue, analysis)
            from hunter.tester import BugTester
            tester = BugTester()
            if patch and tester.run_tests(repo_name, patch):
                from hunter.pr_creator import PRCreator
                pr_creator = PRCreator()
                pr_creator.create_pr(repo_name, issue, patch)
        else:
            logger.warning(f"Could not reproduce bug for issue #{issue.number}")


if __name__ == "__main__":
    import sys
    daemon = "--daemon" in sys.argv
    watcher = IssueWatcher()
    watcher.watch(daemon=daemon)
