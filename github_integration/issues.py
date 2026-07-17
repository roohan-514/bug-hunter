import re
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class IssueParser:
    @staticmethod
    def classify(issue_body: str) -> str:
        lower = issue_body.lower()
        if any(kw in lower for kw in ["crash", "panic", "segfault", "exception", "error"]):
            return "crash"
        if any(kw in lower for kw in ["performance", "slow", "memory", "leak"]):
            return "performance"
        if any(kw in lower for kw in ["security", "vulnerability", "injection", "xss"]):
            return "security"
        if any(kw in lower for kw in ["ui", "display", "layout", "css", "visual"]):
            return "ui"
        return "logic"

    @staticmethod
    def extract_stack_trace(body: str) -> Optional[str]:
        trace_pattern = re.compile(
            r'(Traceback \(most recent call last\):.*?'
            r'(?=\n\n|\Z|(?:\w+Error:))',
            re.DOTALL
        )
        match = trace_pattern.search(body)
        if match:
            return match.group(0)
        stack_pattern = re.compile(r'(at\s+\S+\.\w+\(.*?\)\s*\n?){3,}')
        match = stack_pattern.search(body)
        return match.group(0) if match else None

    @staticmethod
    def extract_environment(body: str) -> Dict[str, str]:
        env = {}
        patterns = [
            (r'(?:OS|Operating System)[:\s]+(.+)', "os"),
            (r'(?:Python|Node|Ruby|Go|Rust)\s*(?:version)?[:\s]+([\d.]+)', "language_version"),
            (r'(?:Browser)[:\s]+(.+)', "browser"),
            (r'(?:Branch|Commit)[:\s]+(\S+)', "commit"),
        ]
        for pattern, key in patterns:
            match = re.search(pattern, body, re.IGNORECASE)
            if match:
                env[key] = match.group(1).strip()
        return env

    @staticmethod
    def extract_code_snippets(body: str) -> List[str]:
        snippets = re.findall(r'```(?:\w+)?\n(.*?)```', body, re.DOTALL)
        return [s.strip() for s in snippets]

    @staticmethod
    def extract_labels(body: str) -> List[str]:
        labels = []
        lower = body.lower()
        keyword_map = {
            "bug": "bug",
            "enhancement": "enhancement",
            "feature request": "feature",
            "documentation": "documentation",
            "question": "question",
            "help wanted": "help wanted",
            "good first issue": "good first issue",
        }
        for keyword, label in keyword_map.items():
            if keyword in lower:
                labels.append(label)
        return labels
