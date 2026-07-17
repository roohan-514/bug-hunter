# Coding Bug Hunter

An autonomous AI agent that watches your repositories, reproduces bugs, searches for fixes, tests patches, and opens pull requests — all without human intervention.

## Features

- **Repo Monitoring** - Watches GitHub/GitLab repos for new issues and bug reports
- **Bug Reproduction** - Automatically reproduces bugs in isolated Docker environments
- **Root Cause Analysis** - Analyzes codebase to identify the source of bugs
- **Fix Generation** - Uses LLMs to generate candidate fixes
- **Automated Testing** - Runs existing test suites to validate patches
- **PR Creation** - Opens well-documented pull requests with fix descriptions
- **Triage Dashboard** - Web UI to review and approve pending fixes

## Architecture

```
bug-hunter/
├── hunter/              # Core agent logic
│   ├── watcher.py       # Monitors repos for new issues
│   ├── reproducer.py    # Reproduces bugs in containers
│   ├── analyzer.py      # Root cause analysis
│   ├── fixer.py         # Generates fix candidates
│   ├── tester.py        # Runs tests to validate fixes
│   └── pr_creator.py    # Opens PRs with fixes
├── github_integration/  # GitHub API helpers
│   ├── client.py        # Octokit wrapper
│   ├── webhooks.py      # Webhook handler (Flask)
│   └── issues.py        # Issue parsing & classification
├── sandbox/             # Isolated execution environments
│   ├── docker_manager.py    # Docker container lifecycle
│   └── templates/           # Dockerfile templates
├── config/              # Configuration
│   ├── settings.py
│   └── repos.yaml       # Repositories to watch
├── web/                 # Dashboard
│   └── app.py           # Flask/Streamlit dashboard
├── tests/
├── requirements.txt
└── Dockerfile
```

## Quick Start

```bash
git clone https://github.com/roohan-514/bug-hunter.git
cd bug-hunter
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Configure
cp config/repos.yaml.example config/repos.yaml
# Add your repos

# Set up webhooks (one-time)
python github_integration/webhooks.py --register

# Run the hunter
python hunter/watcher.py --daemon

# Or start the dashboard
python web/app.py
```

## Tech Stack

- **LangChain/LangGraph** - Agent orchestration
- **Docker SDK** - Isolated bug reproduction
- **GitHub API (PyGithub)** - PRs and issue management
- **OpenAI/Anthropic** - Code analysis & fix generation
- **Flask** - Webhook server
- **Streamlit** - Dashboard

## License

MIT
