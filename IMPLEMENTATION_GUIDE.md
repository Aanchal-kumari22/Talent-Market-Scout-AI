# Talent Market Scout AI — VS Code setup and submission

This is the upgraded full source project, not a patch. The archive includes a `.git` repository with a baseline and real incremental feature commits. No user keys, raw job postings or fabricated live sample reports are included. The author of supplied scaffold commits is `Project scaffold`; your own verification and improvements should use your own Git identity.

## 1. Extract and open the correct folder

1. Download the Recruiter Edition ZIP and extract to a new folder (do not overwrite your old project or `.env`).
2. Open VS Code → File → Open Folder → select the inner `TalentMarketScoutAI` folder, the one containing `app.py` and `requirements.txt`.
3. Open Terminal → New Terminal. Run `dir -Force` in PowerShell to check that `.git`, `.env.example`, `.streamlit` and `app.py` exist. If `.git` is absent, re-extract with hidden files included. The archive is a local repository; no remote is configured.
4. Install Python 3.11 and Git if required, then verify `py -3.11 --version` and `git --version`.

## 2. Set up Python (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Use Ctrl+Shift+P → Python: Select Interpreter → `.venv\Scripts\python.exe`. You do not need to activate the environment or change PowerShell security settings. If a `.env` file already exists, don't overwrite it; edit it instead.

## 3. Configure API credentials

Open `.env` and fill in the real values obtained from https://console.groq.com/keys and https://developer.adzuna.com/.

```dotenv
GROQ_API_KEY=your_actual_key
ADZUNA_APP_ID=your_actual_app_id
ADZUNA_APP_KEY=your_actual_app_key
GROQ_MODEL=openai/gpt-oss-20b
TARGET_POSTINGS=20
```

Use 20 for first tests to conserve quota. The UI can override it. Use a model available in your Groq account that supports tool calling and structured output; no OpenAI key is required. Never commit or share `.env`.

## 4. Verify components before running

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -c "from scout.jobs import search_jobs; r=search_jobs.invoke(dict(title='Data Analyst',location='Bangalore',country='in',days=30,page=1)); print('returned:',len(r['jobs']),'error:',r.get('error'))"
```

Expected test behavior: no failed tests. The API command should return a real count and `error: None`; a genuine zero is possible. Do not claim live validation until you have it. The creation environment could run four numerical tests and compile Python files, but could not install LangGraph or Streamlit. The integration tests, live credentials and browser rendering must be tested locally.

## 5. Launch the UI

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the URL printed (usually http://localhost:8501). Use Ctrl+C to stop it. You do not need a separate backend server. The application opens even if API keys are missing, but research requires all three credentials.

- Research: choose a suggested prompt, adjust target, optionally enable search plan review, and start.
- Clarification: fill in each answer and resume the same thread.
- Plan checkpoint: approve or edit equivalent titles (max 5 including original), date window and target. Cancelling makes no jobs calls. The original role and location stay fixed. The default date window is 30 days; each of at most two retries adds 30 days capped at 90.
- Dashboard: explore tabs, filter evidence, inspect source links, view charts and export.
- Research history: choose any of the last five completed runs; no new API calls.
- Compare markets: after two runs, compare the collected samples. Different currencies, sample sizes and search windows are not directly comparable.
- About the agent: explain graph flow and limitations.

## 6. Verify these cases manually

| Input / action | Expected result |
|---|---|
| Data Analyst, Bangalore; turn plan review OFF | No clarification; research directly |
| Engineer, Texas; turn plan review ON | Clarify role/city, then show plan before fetching |
| Answer Software Engineer, Austin, Texas | Resume same graph thread |
| Edit dates or target and approve | Audited plan; API queries use approved parameters |
| Cancel plan | No job fetch, no report |
| Vague response repeatedly | Clarify or stop after three rounds |
| Niche role / sparse location | At most two broaden retries, honest thin sample |
| Missing salary | Unavailable, no fabricated figure |
| Compare two completed reports | Display sample counts, dates, pay and skill shares |
| Download ZIP | Contains brief.json, brief.md and questions.json |

The graph tests use synthetic fixtures for edge cases including >200 postings. Fixtures are NOT actual market results.

## 7. Generate the two required real samples

Use the CLI for easy export (plan approval defaults off so the clear request can pass directly):

```powershell
.\.venv\Scripts\python.exe cli.py --request "Data Analyst, Bangalore" --output samples/clear_request --private-evidence
.\.venv\Scripts\python.exe cli.py --request "Engineer, Texas" --output samples/ambiguous_request --private-evidence
```

Answer the actual questions for the ambiguous run. Inspect the generated brief and questions in both sample folders. Raw evidence is stored under gitignored `private_runs/`. Confirm Adzuna permits the planned sharing of derived reports; if unclear, ask Joveo whether you can share them privately. Never publish raw source snippets or private job data without permission. Optional plan approval is available in CLI with `--review-plan`; CLI approves the original plan, whereas the UI also edits it.

## 8. Git commit history and GitHub

The supplied history is already created. Do NOT run `git init` again and do not re-create the supplied commits. Inspect it:

```powershell
git status
git log --oneline --reverse
git config user.name "Your Name"
git config user.email "your-github-email@example.com"
```

Use your actual GitHub email or GitHub-provided noreply email. `.env`, `.venv`, PDFs, cache and private evidence are ignored. Verify `git check-ignore .env private_runs/` before any staging. Stage specific changed files, not secrets. Example meaningful commits **only after you make the corresponding changes**:

```powershell
# After fixing any local test failures, stage the actual changed code and tests.
git add scout/ tests/
git diff --cached
git commit -m "fix(agent): resolve local integration test issues"
# After generating, reviewing and confirming permission to share both sample runs:
git add samples/clear_request/ samples/ambiguous_request/
git diff --cached --stat
git commit -m "test(samples): add verified clear and ambiguous market studies"
# After documenting your verified results and personal design decisions:
git add README.md WRITEUP.md DEMO_SCRIPT.md
git commit -m "docs: record local verification and final walkthrough"
```

Skip a commit if no files changed or if the message would misrepresent work. Don't invent fixes or test results. If you already pushed an old project, use a new repository for this edition or deliberately merge the changes; don't force-push over your existing history.

Go to https://github.com/new and create a public empty repository called `Talent-Market-Scout-AI`. Do not select README, .gitignore or licence initialisation. Then run:

```powershell
git status
git remote -v
git remote add origin https://github.com/YOUR_USERNAME/Talent-Market-Scout-AI.git
git push -u origin main
```

Replace YOUR_USERNAME with your username. If origin already exists, inspect it instead of adding it again. Open GitHub and check that files and all real commits are visible. No PDF, API keys, or `.venv` should appear.

## 9. Prepare your submission

- Public GitHub link with README and commit history.
- Both verified sample folders (or recruiter-approved private sharing route).
- Review and personalise `WRITEUP.md`: explain architecture, human-in-the-loop, failure modes and future work. Link to the file in your repository.
- Record a 2–3 minute walkthrough using `DEMO_SCRIPT.md`. Show the application, clarification, approval, graph and tests; never show `.env`.
- Optional: deploy on Render as described in README, only where the data/API licence and quota permit; keep access restricted. No deployment is required for the core assessment.

## 10. Reading order for interview preparation

`scout/models.py` → `scout/state.py` → `scout/jobs.py` → `scout/analysis.py` → `scout/graph.py` → `scout/runner.py` → `app.py` → `ui/dashboard.py`. The graph owns decisions, the model interprets and selects tools, Python performs deterministic statistics, and the UI is presentation only. Understand why every node exists. Optional parallel Send and persistent LangGraph Store are not implemented; this version prioritises robust core functionality and a second human checkpoint.
