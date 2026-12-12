# Upgrade your existing project — Simple Recruiter Edition

Use the small update ZIP if you already have a working installation. It contains replacement source files, one new presentation helper, and a new test. It does not include credentials, your virtual environment or Git metadata. Back up any local edits before replacing files.

1. Stop the running Streamlit server with Ctrl+C in the VS Code terminal.
2. Extract the update ZIP to a temporary folder. Copy its contents into the inner TalentMarketScoutAI folder that contains app.py, requirements.txt, .env and .venv. Merge folders and replace matching files. Do not delete your other files.
3. In the project terminal run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

No new dependencies or credentials are needed. Existing installed packages should be retained. Start a new run because in-memory reports are not persisted after a restart.

4. Enter Data Analyst, Bangalore. For a direct run, leave Optional search settings unchanged. To demonstrate search-plan approval, enable it there before starting. For the mandatory ambiguous example, use Engineer, Texas and answer the clarification questions.
5. Inspect Overview, Skills & companies, Salary, Jobs found, and Advanced details. Save both output formats and verify actual source links and limitations. The update does not guarantee larger samples or fix an unverified API issue; inspect the API search log if few jobs appear.
6. Commit only after reviewing and testing the changes:

```powershell
git add app.py ui/dashboard.py ui/theme.py scout/graph.py scout/report.py scout/presentation.py tests/test_simple_view.py SIMPLE_UPDATE.md
git diff --cached --stat
git commit -m "feat(ui): simplify recruiter dashboard and market insights"
```

The full replacement ZIP retains the earlier Git history and contains commits for this update. If using the full ZIP instead, extract separately and follow README; do not overwrite your existing .env or copy a virtual environment to a different location.

Verification in the build environment: Python syntax checks and eight offline analysis/presentation tests passed. Live Streamlit, full graph integration and real API execution require local testing; this environment lacks Streamlit and LangGraph. The skill prompt has been refined, but actual extraction quality must be checked on live results.
