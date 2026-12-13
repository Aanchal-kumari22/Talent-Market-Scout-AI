# Decision-focused report update

## Update your working Windows project
1. Stop Streamlit with Ctrl+C. Back up your source or commit your current reviewed changes. Do not delete `.env` or `.venv`.
2. Extract the update ZIP. Copy its contents into the actual project folder containing `app.py` and `requirements.txt`. Replace matching files; new files merge into `scout` and `tests`. This patch is for Complete Assessment Edition (13-commit baseline), not older editions. No dependency changes.
3. In VS Code's PowerShell terminal in that folder, run:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m streamlit run app.py
```

4. Start a new research request (old saved results do not get reanalysed). Try `Software Engineer, Bangalore, freshers` and inspect Research Details. For a normal run with 149 unique ads, expect zero parallel batches. A direct analysis is performed for newly collected ads each search attempt; the existing two-retry rule remains. If a direct model response is invalid or incomplete after retries, only missing IDs may be recovered in smaller sequential groups; these are explicitly reported separately, not normal parallel batching. No relevance or skills are fabricated if recovery fails.
5. Run boundary and integration tests: `python -m pytest -v tests/test_analysis_routing.py tests/test_graph.py` using the venv interpreter. The synthetic >200 fixture verifies Send; do not waste API quota just to hit 201.
6. The Market Report tab answers the four hiring questions with recommendations, employer/skill charts, annual pay and one compact confidence table. Job Listings gives evidence; Research Details contains expandable technical logs. One observed salary is labelled as such, not a reliable salary band. Job-title recommendations preserve the requested role. Generic skill labels are filtered; genuine skills are still counted only when grounded in the source.
7. Review and commit your update:

```powershell
git add app.py scout/analysis.py scout/analysis_routing.py scout/graph.py scout/report.py ui/dashboard.py tests/test_analysis.py tests/test_analysis_routing.py tests/test_graph.py README.md IMPLEMENTATION_GUIDE.md WRITEUP.md DEMO_SCRIPT.md REQUIREMENTS_CHECKLIST.md VERIFICATION.md DECISION_UPDATE.md
git diff --cached --stat
git commit -m "feat(agent): use threshold-based analysis and simplify hiring decisions"
```

No `.env` or `.venv` is included. The full ZIP includes the prior Git history plus the update commits. The patch ZIP does not contain `.git`. Live results and runtime checks remain your responsibility. This update does not guarantee more relevant postings, solve all near-duplicate reposts, or extract salaries from free text; API structured salary evidence is still used. Review relevance, salary coverage and results before submitting.
