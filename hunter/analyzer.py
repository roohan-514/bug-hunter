import os
import logging
from typing import Dict, Optional
from github import Issue
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)


class BugAnalyzer:
    def __init__(self, model: str = "gpt-4o"):
        self.llm = ChatOpenAI(model=model, temperature=0.1)
        self.analysis_prompt = ChatPromptTemplate.from_messages([
            ("system", "You are an expert software engineer analyzing a bug. "
                       "Given the issue description, error trace, and relevant source code, "
                       "identify the root cause and suggest files/lines to modify."),
            ("human", "Issue: {issue_title}\n{issue_body}\n\n"
                       "Error Trace:\n{trace}\n\n"
                       "Relevant Code:\n{code_snippets}\n\n"
                       "Root cause analysis (be specific about file paths and line numbers):")
        ])

    def analyze(self, repo_name: str, issue: Issue, trace: Optional[str]) -> Dict:
        code_snippets = self._fetch_relevant_code(repo_name, issue)
        prompt = self.analysis_prompt.format_messages(
            issue_title=issue.title,
            issue_body=issue.body or "",
            trace=trace or "No trace available",
            code_snippets=code_snippets[:8000]
        )
        try:
            response = self.llm.invoke(prompt)
            analysis = response.content
            return {
                "analysis": analysis,
                "files_to_fix": self._extract_files(analysis),
                "confidence": self._estimate_confidence(analysis),
            }
        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            return {"analysis": "Analysis failed", "files_to_fix": [], "confidence": 0.0}

    def _fetch_relevant_code(self, repo_name: str, issue: Issue) -> str:
        import github
        g = github.Github(os.getenv("GITHUB_TOKEN"))
        repo = g.get_repo(repo_name)
        snippets = []
        keywords = self._extract_keywords(issue)
        try:
            for kw in keywords[:5]:
                results = repo.search_code(kw)
                for r in results[:3]:
                    try:
                        content = r.decoded_content.decode("utf-8", errors="replace")[:2000]
                        snippets.append(f"--- {r.path} ---\n{content}")
                    except Exception:
                        pass
        except Exception as e:
            logger.debug(f"Code search failed: {e}")
        return "\n\n".join(snippets[:5])

    def _extract_keywords(self, issue: Issue) -> list:
        words = issue.title.lower().split() + (issue.body or "").lower().split()
        return list(set(w.strip(".,!?()[]") for w in words if len(w) > 3))[:20]

    def _extract_files(self, analysis: str) -> list:
        import re
        files = re.findall(r'[\w/]+\.\w+', analysis)
        return list(set(f for f in files if not f.startswith(("http", "www"))))

    def _estimate_confidence(self, analysis: str) -> float:
        high_signals = ["root cause", "definitely", "the bug is", "caused by", "line"]
        low_signals = ["might", "could", "possibly", "unclear", "not sure"]
        score = 0.5
        for s in high_signals:
            if s in analysis.lower():
                score += 0.1
        for s in low_signals:
            if s in analysis.lower():
                score -= 0.1
        return min(max(score, 0.0), 1.0)
