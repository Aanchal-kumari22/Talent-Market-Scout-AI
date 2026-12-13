# Windows VS Code implementation and submission guide

## 1. Replace the old version safely

Stop Streamlit using Ctrl+C. Extract the Complete Assessment Edition ZIP into a **new folder**, e.g. `C:\Users\Aanchal\Downloads\TalentScoutFinal`. Keep the older running project as backup. In VS Code, File → Open Folder → select the extracted **inner** `TalentMarketScoutAI` directory that contains `app.py`. The ZIP includes hidden `.git` history; keep it. Do not copy a virtual environment between folders. Copy your old `.env` privately if you prefer, or create a new one. You do not need to share keys with anyone.

## 2. Set up Python

You already have Python 3.13.9 and the `py` launcher was unavailable. Use the commands below, one at a time, in PowerShell. Verify the current directory contains `app.py` first.

```powershell
Get-Location
Get-ChildItem
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

In VS Code press Ctrl+Shift+P → Python: Select Interpreter → choose `.venv (3.13.9)` at `\.venv\Scripts\python.exe`. Activation is optional; all commands explicitly invoke the virtual environment. If Python 3.13 installation fails for a specific wheel, keep the error, try an up-to-date pip and compatible Python 3.12/3.11 environment if necessary. Do not delete the older working project.

## 3. Environment variables

If you did not copy your existing `.env`, run `Copy-Item .env.example .env`. Open `.env` and replace blanks with real values:

```dotenv
GROQ_API_KEY=your_key
ADZUNA_APP_ID=your_id
ADZUNA_APP_KEY=your_key
GROQ_MODEL=openai/gpt-oss-20b
TARGET_POSTINGS=20
GROQ_FALLBACK_MODEL=
ENABLE_LOCAL_MEMORY=true
SCOUT_ACCESS_CODE=
```

The fallback model is optional. Use a valid model from your Groq account, with tool calling and structured output. A fallback is not a guarantee against shared account quotas. Keep `.env` out of Git. Do not share it in screenshots.

## 4. Check Adzuna and run tests

```powershell
.\.venv\Scripts\python.exe -c "from scout.jobs import search_jobs; r=search_jobs.invoke(dict(title='Data Analyst',location='Bangalore',country='in',days=30,page=1)); print('returned:',len(r['jobs']),'provider count:',r.get('api_count'),'error:',r.get('error'))"
.\.venv\Scripts\python.exe -m pytest -v
```

A successful Adzuna request has `error: None`; counts depend on actual API data. 401/403: verify credentials/access. 429: stop repeated calls and check quota. Timeout: check network; retry later. If Adzuna returns many jobs but the report keeps only a few, use Research Details to distinguish candidate counts, failed model batches, relevant counts, and duplicates. Increase target only after checking errors. Do not invent postings or hide failed assessments. For a test failure, copy the traceback with credentials redacted. The full test suite must pass before you claim verification; tests use synthetic model and API fixtures, not live job ads.

## 5. Start Streamlit

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Use the Local URL printed by Streamlit, usually `http://localhost:8501`. Open Research. Choose a prompt, leave optional settings collapsed unless needed, and click Find jobs and create my report. No separate server is required.

## 6. Demonstrate the assessment workflow

| Scenario | What to do | Expected |
|---|---|---|
| Clear request | Data Analyst, Bangalore; review disabled | No clarification; direct search |
| Ambiguous request | Engineer, Texas | 1–3 questions; answer real questions (e.g. Software Engineer, Austin, Texas); resumes same thread |
| Vague answer | Answer “unsure” on clarification | May ask again; safely stops after 3 unresolved rounds |
| Second pause | Enable review before starting; approve/edit title/date/target | No job API call before approval; edits audited |
| Cancel | Cancel at plan review | No brief/no API fetch |
| Thin market | Choose a genuinely niche role and small location | Up to 2 broaden retries; partial result and caveat |
| Missing salaries | Inspect a run with few pay observations | No made-up salary; band withheld below 5; observed median and quartiles if usable |
| Large input | `pytest -v tests/test_graph.py -k over_200` | Actual graph using synthetic fixtures; parallel batches ≤15 after crossing 200; merged counts ≥300 |
| API failures | `pytest -v tests/test_api.py` | Mocked quota, timeouts, malformed payload, no secret output |
| Invalid LLM output | `pytest -v tests/test_graph.py -k malformed` | Retries before using safe fallback |
| Persistent preferences | Preferences → save INR, target 30, review on; start new run/restart app | Defaults remembered; forget button clears them |
| Comparison | Finish two real runs; Compare markets | Compare observed samples with scope caveats |

Use the main Market Report for recruiter-facing results; Market Report and Job Listings answer details; Research Details contains the individual confidence labels, evidence and run notes. Read the methodology in README before presenting hiring outlook. The app cannot infer candidate supply from job ads alone.

## 7. Understand the code in order

1. `models.py`: Pydantic shape of hiring request, plan, evidence, brief.
2. `state.py`: `request_text` original input; `request` parsed input; `questions` outstanding questions; `exchanges` answers; `plan` scope; `review_plan`, `target_override`, `plan_review` user choices; `retries` broaden count; `seen` unique candidates; `relevant` screened jobs; `preferences` recalled currency; `batch_results` worker list reducer; `failed_ids` unavailable assessments; `assessed_ids` already processed; `queries` audit; `notes` assumptions/errors; `metrics` calculations; `brief`, `markdown`, `status` outputs. `BatchState` carries a request and one batch.
3. `jobs.py`: real `@tool`, query parameters, HTTP retry, normalization, dedupe by ID/fingerprint.
4. `llm.py`: `with_structured_output`, retry, optional fallback; no raw provider exceptions shown.
5. `graph.py`: read `intake`, `route_intake`, `clarify`, `plan`, `approve_plan`, `fetch`, `dispatch_batches`, `screen_batch`, `merge_batches`, `route_enough`, `broaden`, `analyse`, `write_brief` and graph assembly. The two main decisions are conditional edges. `Send` workers write only their own result; reducer merges; no competing writes to shared state.
6. `analysis.py`: alias normalization, evidence verification, salary normalization/median/quartiles, demand and confidence. `report.py` uses validated data to build Markdown; `presentation.py` simplifies the text for HR.
7. `runner.py`: UUID thread config, MemorySaver-compatible start/stream/resume, export; `preferences.py`: SQLite LangGraph Store persists opt-in settings.
8. `app.py` and `ui/`: forms, charts, live node progress, evidence and comparison. CLI uses the same graph. Tests use a fake model/tool to isolate bugs.

## 8. Generate the two required real sample reports

Run from the project root (disable review by default for clear sample):

```powershell
.\.venv\Scripts\python.exe cli.py --request "Data Analyst, Bangalore" --target 30 --output samples/clear_request --private-evidence
.\.venv\Scripts\python.exe cli.py --request "Engineer, Texas" --target 30 --output samples/ambiguous_request --private-evidence
```

Answer the questions that actually appear. Check each generated `brief.json`, `brief.md`, `questions.json`. `questions.json` should be empty for clear input and nonempty for ambiguous input. Check original listings and source IDs against private evidence. Rerun genuine service failures after fixing them. If results are legitimately limited, retain the caveats. Raw evidence remains in gitignored `private_runs`. Review API publication permissions before pushing even derived reports; if unclear, ask Joveo about private sample submission. You can also download a report bundle from Streamlit instead of repeating API calls, and extract into the matching samples folder.

## 9. Git history and public repository

The full ZIP includes actual incremental Git history with generic AI-assisted scaffold attribution. Preserve it. Check `git log --oneline --reverse`, and make your own meaningful commits for changes you actually perform. Do not run `git init` if the .git folder exists. Configure your identity:

```powershell
git config user.name "Aanchal Kumari"
git config user.email "YOUR_GITHUB_NOREPLY_EMAIL"
git status
git check-ignore .env .venv .scout_data private_runs
```

Use your own email or GitHub noreply email. Example commands **after making and testing the corresponding changes**:

```powershell
git add scout tests
git diff --cached --stat
git commit -m "fix(agent): verify local graph and resolve integration issues"
# Only if allowed to publish real aggregate samples:
git add samples/clear_request samples/ambiguous_request
git commit -m "test(samples): add verified clear and ambiguous hiring briefs"
git add README.md WRITEUP.md DEMO_SCRIPT.md
git commit -m "docs: record verified behavior and final walkthrough"
```

Create an empty public repo at https://github.com/new. Do not initialize with README or gitignore. Check `git remote -v`; add origin if absent, otherwise `git remote set-url origin ...` only if you intend to change it. Then:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/Talent-Market-Scout-AI.git
git push -u origin main
```

Check the public repo from a logged-out browser. Ensure no `.env`, secrets, assessment PDF, raw API evidence, local SQLite files or `.venv` are tracked. The assessment permits AI help, but explain and verify the code yourself.

## 10. Deploy on Render (recommended, optional in assessment)

After local verification and API publication/use permission, create a Render Web Service from the repo or use its `render.yaml` Blueprint. Python runtime, build `pip install -r requirements.txt`, start `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT`. Set Python 3.13.9 if supported, or a supported compatible Python. Set the three keys in the Render dashboard, `ENABLE_LOCAL_MEMORY=false`, `TARGET_POSTINGS=30`, and a strong `SCOUT_ACCESS_CODE`. The code gate limits casual access but is not robust production authentication. Share the deployed link and code privately with authorised reviewers; public repo does not need to contain any secret. Render's filesystem may be ephemeral and its free plan can sleep; persistent preference memory is demonstrated locally. Test the deployed app from a new browser before submitting. No live URL was created by the supplied ZIP.

## 11. Submit

- Public GitHub link and actual two sample runs (subject to permission).
- One-page write-up in `WRITEUP.md` (review and update to match verified behavior).
- 2–3 minute recording following `DEMO_SCRIPT.md`, with your own explanation and actual outputs. Upload to Drive/Loom/unlisted YouTube and test viewing permissions.
- Optional live link and private access code if deployed.

Review `REQUIREMENTS_CHECKLIST.md`. The package contains complete implementation code, not a verified production service. Dependency-free tests passed in the build environment; LangGraph/SQLite/Streamlit and live provider checks remain to be performed on your laptop. Do not submit fabricated test results, sample data or links.
