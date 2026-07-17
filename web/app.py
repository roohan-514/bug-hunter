import streamlit as st
from github import Github
from config.settings import Settings
import os

st.set_page_config(page_title="Bug Hunter Dashboard", layout="wide")
st.title("Bug Hunter Dashboard")

settings = Settings()
g = Github(os.getenv("GITHUB_TOKEN"))

tab1, tab2, tab3 = st.tabs(["Monitored Repos", "Recent Issues", "Activity Log"])

with tab1:
    st.header("Monitored Repositories")
    for repo_config in settings.repos:
        try:
            repo = g.get_repo(repo_config["name"])
            with st.container():
                col1, col2, col3 = st.columns([3, 1, 1])
                col1.markdown(f"**{repo.full_name}**")
                col2.metric("Stars", repo.stargazers_count)
                col3.metric("Open Issues", repo.open_issues_count)
                st.caption(f"Bug labels: {', '.join(repo_config.get('bug_labels', []))}")
                st.divider()
        except Exception as e:
            st.error(f"Could not load {repo_config['name']}: {e}")

with tab2:
    st.header("Recent Bug Issues")
    for repo_config in settings.repos:
        try:
            repo = g.get_repo(repo_config["name"])
            issues = repo.get_issues(state="open", labels=repo_config.get("bug_labels", []))
            for issue in list(issues)[:10]:
                with st.expander(f"#{issue.number} {issue.title}"):
                    st.write(issue.body[:500] if issue.body else "No description")
                    st.caption(f"Created: {issue.created_at}")
                    if st.button(f"Hunt this bug", key=f"hunt_{issue.id}"):
                        st.info(f"Bug hunt triggered for #{issue.number}")
        except Exception as e:
            st.error(f"Error: {e}")

with tab3:
    st.header("Activity Log")
    st.info("Log viewing coming soon. Check the /var/log/bug-hunter directory on the server.")

st.sidebar.header("Controls")
if st.sidebar.button("Scan All Repos"):
    st.sidebar.success("Scan initiated!")
st.sidebar.header("Stats")
total_issues = 0
for rc in settings.repos:
    try:
        repo = g.get_repo(rc["name"])
        total_issues += repo.open_issues_count
    except:
        pass
st.sidebar.metric("Total Open Issues", total_issues)
st.sidebar.metric("Monitored Repos", len(settings.repos))
