import os
import subprocess
import tempfile
import logging
from typing import Tuple, Optional
from github import Issue
import docker

logger = logging.getLogger(__name__)


class BugReproducer:
    def __init__(self):
        self.docker_client = docker.from_env() if self._docker_available() else None

    def _docker_available(self) -> bool:
        try:
            subprocess.run(["docker", "--version"], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("Docker not available, using local reproduction")
            return False

    def reproduce(self, repo_name: str, issue: Issue) -> Tuple[bool, Optional[str]]:
        logger.info(f"Attempting to reproduce bug from issue #{issue.number}")
        with tempfile.TemporaryDirectory() as tmpdir:
            clone_url = f"https://github.com/{repo_name}.git"
            subprocess.run(["git", "clone", "--depth=1", clone_url, tmpdir], capture_output=True, check=True)
            reproduction_steps = self._extract_reproduction_steps(issue.body or "")
            if not reproduction_steps:
                logger.warning("No reproduction steps found in issue")
                return False, None
            return self._run_reproduction(tmpdir, reproduction_steps)

    def _extract_reproduction_steps(self, body: str) -> list:
        steps = []
        lines = body.split("\n")
        in_steps = False
        for line in lines:
            lower = line.strip().lower()
            if any(p in lower for p in ["steps to reproduce", "to reproduce", "reproduction steps"]):
                in_steps = True
                continue
            if in_steps and line.strip().startswith(("1.", "2.", "3.", "-", "*", "```")):
                clean = line.strip().lstrip("1234567890.-*` \t")
                if clean:
                    steps.append(clean)
            elif in_steps and not line.strip():
                continue
            elif in_steps and steps and not line.strip().startswith(("1.", "2.", "3.", "-", "*")):
                steps.append(line.strip())
        return steps

    def _run_reproduction(self, repo_path: str, steps: list) -> Tuple[bool, Optional[str]]:
        if self.docker_client:
            return self._run_in_docker(repo_path, steps)
        return self._run_locally(repo_path, steps)

    def _run_locally(self, repo_path: str, steps: list) -> Tuple[bool, Optional[str]]:
        trace = []
        for step in steps:
            try:
                if step.startswith(("python", "npm", "node", "pip", "cargo", "go")):
                    result = subprocess.run(
                        step.split(), cwd=repo_path, capture_output=True, text=True, timeout=60
                    )
                    trace.append(f"$ {step}\n{result.stdout}\n{result.stderr}")
                    if result.returncode != 0:
                        return True, "\n".join(trace)
            except subprocess.TimeoutExpired:
                trace.append(f"$ {step}\n[timeout]")
            except Exception as e:
                trace.append(f"$ {step}\n[error: {e}]")
        return False, "\n".join(trace)

    def _run_in_docker(self, repo_path: str, steps: list) -> Tuple[bool, Optional[str]]:
        logger.info("Running reproduction in Docker container")
        try:
            container = self.docker_client.containers.run(
                "python:3.12-slim",
                command="tail -f /dev/null",
                detach=True,
                volumes={repo_path: {"bind": "/repo", "mode": "rw"}},
                working_dir="/repo",
            )
            trace = []
            try:
                for step in steps:
                    exit_code, output = container.exec_run(f'bash -c "{step}"')
                    trace.append(f"$ {step}\n{output.decode()}")
                    if exit_code != 0:
                        return True, "\n".join(trace)
            finally:
                container.remove(force=True)
            return False, "\n".join(trace)
        except Exception as e:
            logger.error(f"Docker reproduction failed: {e}")
            return self._run_locally(repo_path, steps)
