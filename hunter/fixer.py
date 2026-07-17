import os
import logging
from typing import Optional, Dict
from github import Issue
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)


class BugFixer:
    def __init__(self, model: str = "gpt-4o"):
        self.llm = ChatOpenAI(model=model, temperature=0.2)
        self.fix_prompt = ChatPromptTemplate.from_messages([
            ("system", "You are an expert software engineer generating bug fixes. "
                       "Given the analysis and source code, produce a git diff patch that fixes the bug. "
                       "Output ONLY valid unified diff format."),
            ("human", "Issue: {issue_title}\n{issue_body}\n\n"
                       "Root Cause Analysis: {analysis}\n\n"
                       "Relevant Source Code:\n{code_snippets}\n\n"
                       "Generate a git diff patch that fixes this bug:")
        ])

    def generate_fix(self, repo_name: str, issue: Issue, analysis: Dict) -> Optional[str]:
        logger.info(f"Generating fix for issue #{issue.number}")
        code_snippets = self._fetch_files_for_fix(repo_name, analysis.get("files_to_fix", []))
        prompt = self.fix_prompt.format_messages(
            issue_title=issue.title,
            issue_body=issue.body or "",
            analysis=analysis.get("analysis", ""),
            code_snippets=code_snippets[:10000]
        )
        try:
            response = self.llm.invoke(prompt)
            patch = response.content
            if self._validate_patch(patch):
                logger.info("Valid patch generated")
                return patch
            logger.warning("Generated patch is invalid")
            return None
        except Exception as e:
            logger.error(f"Fix generation failed: {e}")
            return None

    def _fetch_files_for_fix(self, repo_name: str, files: list) -> str:
        import github
        g = github.Github(os.getenv("GITHUB_TOKEN"))
        repo = g.get_repo(repo_name)
        snippets = []
        for filepath in files[:5]:
            try:
                content = repo.get_contents(filepath).decoded_content.decode("utf-8", errors="replace")
                snippets.append(f"--- {filepath} ---\n{content}")
            except Exception:
                pass
        return "\n\n".join(snippets)

    def _validate_patch(self, patch: str) -> bool:
        if not patch or len(patch) < 10:
            return False
        if "diff --git" not in patch and "---" not in patch:
            return False
        return True
