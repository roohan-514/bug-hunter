import logging
from typing import Optional
import docker
from docker.errors import DockerException

logger = logging.getLogger(__name__)


class DockerManager:
    def __init__(self):
        try:
            self.client = docker.from_env()
            logger.info("Docker client initialized")
        except DockerException as e:
            logger.warning(f"Docker not available: {e}")
            self.client = None

    def create_sandbox(self, image: str = "python:3.12-slim",
                       command: str = "tail -f /dev/null",
                       volumes: dict = None,
                       working_dir: str = "/workspace") -> Optional[str]:
        if not self.client:
            logger.error("Docker not available")
            return None
        try:
            container = self.client.containers.run(
                image,
                command=command,
                detach=True,
                volumes=volumes or {},
                working_dir=working_dir,
                network_disabled=False,
                mem_limit="2g",
                cpu_quota=50000,
                remove=True,
            )
            logger.info(f"Sandbox container created: {container.id[:12]}")
            return container.id
        except DockerException as e:
            logger.error(f"Failed to create sandbox: {e}")
            return None

    def exec_command(self, container_id: str, command: str) -> tuple:
        try:
            container = self.client.containers.get(container_id)
            exit_code, output = container.exec_run(
                ["bash", "-c", command],
                workdir="/workspace"
            )
            return exit_code, output.decode("utf-8", errors="replace")
        except DockerException as e:
            logger.error(f"Command execution failed: {e}")
            return -1, str(e)

    def stop_sandbox(self, container_id: str):
        try:
            container = self.client.containers.get(container_id)
            container.stop(timeout=10)
            logger.info(f"Sandbox stopped: {container_id[:12]}")
        except DockerException as e:
            logger.warning(f"Failed to stop sandbox: {e}")

    def get_image_for_repo(self, repo_path: str) -> str:
        import os
        if os.path.exists(os.path.join(repo_path, "package.json")):
            return "node:20-slim"
        if os.path.exists(os.path.join(repo_path, "Cargo.toml")):
            return "rust:1.75-slim"
        if os.path.exists(os.path.join(repo_path, "go.mod")):
            return "golang:1.22-alpine"
        if os.path.exists(os.path.join(repo_path, "Gemfile")):
            return "ruby:3.2-slim"
        if os.path.exists(os.path.join(repo_path, "pom.xml")):
            return "maven:3.9-eclipse-temurin-21"
        return "python:3.12-slim"
