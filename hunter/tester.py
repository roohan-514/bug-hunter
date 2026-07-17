import os
import subprocess
import tempfile
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class BugTester:
    def __init__(self):
        self.test_timeout = 120

    def run_tests(self, repo_name: str, patch: str) -> bool:
        logger.info(f"Running tests for patch on {repo_name}")
        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                repo_url = f"https://github.com/{repo_name}.git"
                subprocess.run(["git", "clone", "--depth=1", repo_url, tmpdir],
                               capture_output=True, check=True, timeout=60)

                patch_path = os.path.join(tmpdir, "fix.patch")
                with open(patch_path, "w") as f:
                    f.write(patch)

                result = subprocess.run(
                    ["git", "apply", "fix.patch"],
                    cwd=tmpdir, capture_output=True, text=True, timeout=30
                )
                if result.returncode != 0:
                    logger.warning(f"Patch application failed: {result.stderr}")
                    return False

                return self._run_project_tests(tmpdir)
            except subprocess.TimeoutExpired:
                logger.warning("Test timeout")
                return False
            except Exception as e:
                logger.error(f"Test execution failed: {e}")
                return False

    def _run_project_tests(self, repo_path: str) -> bool:
        test_commands = self._detect_test_commands(repo_path)
        for cmd in test_commands:
            try:
                logger.info(f"Running test command: {' '.join(cmd)}")
                result = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True,
                                        timeout=self.test_timeout)
                if result.returncode != 0:
                    logger.warning(f"Tests failed: {result.stdout[-500:]}")
                    return False
                logger.info("Tests passed")
                return True
            except subprocess.TimeoutExpired:
                logger.warning(f"Command timed out: {' '.join(cmd)}")
            except Exception as e:
                logger.warning(f"Command failed: {e}")
        logger.warning("No tests found or all commands failed")
        return False

    def _detect_test_commands(self, repo_path: str) -> list:
        commands = []
        if os.path.exists(os.path.join(repo_path, "package.json")):
            commands.append(["npm", "test"])
            commands.append(["npx", "jest"])
        if os.path.exists(os.path.join(repo_path, "Cargo.toml")):
            commands.append(["cargo", "test"])
        if os.path.exists(os.path.join(repo_path, "go.mod")):
            commands.append(["go", "test", "./..."])
        if os.path.exists(os.path.join(repo_path, "pytest.ini")) or \
           os.path.exists(os.path.join(repo_path, "setup.py")):
            commands.append(["python", "-m", "pytest"])
            commands.append(["python", "-m", "unittest"])
        if os.path.exists(os.path.join(repo_path, "Makefile")):
            commands.append(["make", "test"])
        if os.path.exists(os.path.join(repo_path, "Gemfile")):
            commands.append(["bundle", "exec", "rspec"])
        return commands
