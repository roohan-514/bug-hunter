import os
import json
import hmac
import hashlib
import logging
from flask import Flask, request, jsonify
from config.settings import Settings

logger = logging.getLogger(__name__)
app = Flask(__name__)
settings = Settings()


@app.route("/webhook", methods=["POST"])
def webhook():
    signature = request.headers.get("X-Hub-Signature-256", "")
    payload = request.get_data()
    if not verify_signature(payload, signature):
        logger.warning("Invalid webhook signature")
        return jsonify({"error": "Invalid signature"}), 401

    event = request.headers.get("X-GitHub-Event", "")
    data = request.json
    if event == "issues" and data.get("action") == "opened":
        issue = data.get("issue", {})
        labels = [l["name"].lower() for l in issue.get("labels", [])]
        if any(bl.lower() in labels for bl in settings.bug_labels):
            logger.info(f"New bug issue #{issue['number']}: {issue['title']}")
            from hunter.watcher import IssueWatcher
            watcher = IssueWatcher()
            watcher._process_issue(data["repository"]["full_name"], issue)

    elif event == "issue_comment" and data.get("action") == "created":
        comment = data.get("comment", {})
        body = comment.get("body", "").lower()
        if "/hunt" in body:
            logger.info("Manual bug hunt triggered via comment")
            issue = data.get("issue", {})
            from hunter.watcher import IssueWatcher
            watcher = IssueWatcher()
            watcher._process_issue(data["repository"]["full_name"], issue)

    return jsonify({"status": "ok"}), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200


def verify_signature(payload: bytes, signature: str) -> bool:
    secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
    if not secret:
        return True
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)


def register_webhook(repo_name: str, webhook_url: str):
    from github import Github
    g = Github(os.getenv("GITHUB_TOKEN"))
    repo = g.get_repo(repo_name)
    config = {
        "url": webhook_url,
        "content_type": "json",
        "secret": os.getenv("GITHUB_WEBHOOK_SECRET", ""),
    }
    try:
        hook = repo.create_hook("web", config, events=["issues", "issue_comment"], active=True)
        logger.info(f"Webhook registered: {hook.id}")
    except Exception as e:
        logger.error(f"Webhook registration failed: {e}")


if __name__ == "__main__":
    import sys
    if "--register" in sys.argv:
        for repo_config in settings.repos:
            register_webhook(repo_config["name"], settings.webhook_url)
    else:
        app.run(host="0.0.0.0", port=8080)
