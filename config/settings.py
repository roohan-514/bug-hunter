import os
import yaml
from typing import Dict, List, Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    github_token: str = os.getenv("GITHUB_TOKEN", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    repos_file: str = "config/repos.yaml"
    poll_interval_seconds: int = 300
    bug_labels: List[str] = ["bug", "bug-hunt"]
    webhook_url: str = os.getenv("WEBHOOK_URL", "http://localhost:8080/webhook")
    log_level: str = "INFO"

    @property
    def repos(self) -> List[Dict]:
        if not os.path.exists(self.repos_file):
            return []
        with open(self.repos_file, "r") as f:
            data = yaml.safe_load(f)
        return data.get("repositories", [])

    class Config:
        env_file = ".env"
        extra = "ignore"
