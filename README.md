# Talent Market Scout AI — Complete Assessment Edition

A human-in-the-loop hiring research assistant using **LangGraph, LangChain, Groq, Adzuna and Streamlit**. It answers four questions: how many matching jobs were observed, what employers pay, which skills they mention and how competitive hiring might be. Real job advertisements are the evidence, not model guesses.

## Quick start (Windows / VS Code)

Open the directory containing `app.py` and `requirements.txt`. Python 3.11–3.13 is the intended setup; Python 3.13.9 is suitable to try on the existing Windows laptop. Do not use the `py` launcher if it is unavailable. In PowerShell:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If `.env` exists already, do not overwrite it. Fill in the three real credentials in `.env` (Groq: https://console.groq.com/keys; Adzuna: https://developer.adzuna.com/). Keep the file private. The default model is `openai/gpt-oss-20b`; choose a currently available Groq model supporting function calling and structured output if needed. Start with `TARGET_POSTINGS=20` for quota-conscious testing. The optional `GROQ_FALLBACK_MODEL` can name another available compatible model; malformed structured outputs are retried even without it.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the Local URL displayed by Streamlit. No additional backend server is needed. See [IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md) for the detailed workflow, troubleshooting, Git and hosting steps.

## What users see

- Research: example prompts, one hiring request, optional search settings, real completed-node progress, targeted clarification form and optional plan approval/edit/cancel.
- Overview: matching jobs, employers, median pay, recent jobs, simple findings, recommended title/pay/skills, and the formal indicative hiring outlook.
- Skills & companies: interactive charts; Salary: median, middle 50%, disclosure and salary spread; Jobs found: filters, source snippets and links.
- Research Details: individual confidence tags, support counts and IDs, question/answer history, batch counts, API audit, assumptions and JSON. Download Markdown, JSON or a ZIP with both and questions.
- History and comparison: last five completed studies in the session; no extra API calls when revisiting them.
- Preferences: explicitly save preferred currency, default target and review toggle in a local LangGraph SQLite Store. Forget them at any time. Local currency is used when an explicit FX rate is unavailable; no invented conversions. This is single-user memory, disabled on the shared Render template.

## Graph architecture

```mermaid
flowchart TD
    START --> intake
    intake -->|unclear| clarify
    clarify -->|resume same thread| intake
    intake -->|still vague after 3 rounds| stop --> END
    intake -->|model unavailable| END
    intake -->|clear| plan
    plan -->|review enabled| approve_plan
    plan -->|skip review| fetch
    approve_plan -->|approve or edit| fetch
    approve_plan -->|cancel or invalid| END
    fetch --> screen
    screen -->|above 200| screen_batch
    screen -->|1 to 200| screen_direct --> merge_batches
    screen -->|no unseen ads| merge_batches
    screen_batch -->|reducer fan-in| merge_batches
    merge_batches -->|too few and retry available| broaden --> fetch
    merge_batches -->|enough or retries exhausted or terminal API error| analyse
    analyse --> write_brief --> END
```

`MemorySaver` preserves the graph during interrupts. A UUID thread ID isolates each run. `Command(resume=...)` re-enters the paused node. `screen_batch` receives `BatchState` through `Send`; independent workers append their results using the list reducer in `ScoutState`. The fan-in merges only IDs not already assessed, including across retries. The configuration limits concurrent workers to two (free-model quota protection); parallel batches contain at most 15 ads. At or below 200 collected ads the graph analyses the unseen postings together per search attempt; only incomplete model results trigger smaller sequential recovery groups. The agent uses a bound `@tool` for model-selected search title/page combinations, with validated bounded fallback queries. At most three logical tool calls per search round, at most two broaden rounds (30→60→90 days by default), and at most three HTTP attempts for transient failures per call. Authentication and terminal quota errors stop broadening. Broaden uses unused pages first and never expands the requested role/location silently.

| File | Responsibility |
|---|---|
| `app.py` | Streamlit forms, progress, checkpoints and navigation |
| `scout/graph.py` | StateGraph nodes, decisions, Send fan-out/fan-in |
| `scout/state.py` | Typed shared and worker state; list reducer |
| `scout/models.py` | Pydantic request, plan, skill and brief schemas |
| `scout/jobs.py` | Adzuna `@tool`, HTTP retries, sanitization and deduplication |
| `scout/llm.py` | Validated structured output retry and optional alternate model |
| `scout/analysis.py` | Deterministic salary, demand, skills and confidence statistics |
| `scout/preferences.py` | Persistent LangGraph SQLite Store |
| `scout/runner.py` | Thread config, start, stream, resume and sample exports |
| `scout/report.py` / `presentation.py` | Readable Markdown and presentation helpers |
| `ui/dashboard.py` / `theme.py` | Interactive charts, evidence, history comparison and visual theme |
| `cli.py` | Command-line execution and real sample generation |

## Evidence and methodology

- The number of matching ads is deduplicated and screened, not a census of active vacancies. An optional count from one exact-title API query is displayed separately before screening; overlapping API counts are never summed. Ads may expire after retrieval. Source URLs and evidence IDs are retained for permitted verification.
- Skills are counted once per matching ad, with canonical aliases (e.g., Postgres/PostgreSQL). The LLM must provide an exact textual excerpt. The source only supplies snippets; not all required skills will be visible.
- Salary midpoint per ad; predicted/unknown salary flags and unusable values excluded. Normalize hourly ×2080, daily ×260, weekly ×52, monthly ×12 or annual ×1. Unspecified period is assumed annual for API fields; part-time pay may be incomparable. Median and middle 50% (25th–75th percentiles) are calculated in Python in a single currency. At least five usable observations for a recommended band; observed statistics remain visible with a warning even below five. Missing data is not fabricated. A user-supplied FX rate may convert local pay; otherwise use local currency.
- Confidence: High when ≥50 supporting ads and ≥60% coverage, Medium when ≥15 and ≥30%, Low otherwise. This is a conservative sample-coverage heuristic, not statistical confidence or proof of market representativeness.
- Outlook: `Hard to fill` when ≥60 relevant ads, ≥25 named employers and ≥20 recent ads; `Favourable` when ≥30 ads, 1–4 named employers, ≥70% dated ads and ≤15% recent ads; otherwise `Competitive` as a conservative default. These are demand-only proxy rules, not measurements of talent supply or time-to-hire. The brief explains the caveat; no evidence means the required label is only a placeholder, not a conclusion.
- On failed batches, omitted ads are counted separately; no false relevance labels or skills are generated. The final report may be partial. Invalid inputs stop after three unanswered/unclear rounds. Unknown API responses and model errors produce controlled messages or a partial brief.

## Test and submission

`python -m pytest -q` (using your virtual environment) includes synthetic fixtures only in tests, never in the live app. Tests cover >200 ads, both interrupts and same-thread resume, cancellation, duplicates, retry limit, vague answers, quota/timeouts/malformed API responses, salary edge cases, skill aliasing, malformed LLM output, failed batches, Send merge and preference persistence. The supplied package passed Python syntax validation and 11 dependency-free tests; full LangGraph, SQLite Store, HTTP tool and Streamlit tests need local installation and verification. No live API results were generated in the build environment.

Generate both real samples as described in [samples/README.md](samples/README.md). Include JSON, Markdown and questions for each. Use [WRITEUP.md](WRITEUP.md) and [DEMO_SCRIPT.md](DEMO_SCRIPT.md), and revise them based on your actual run. The supplied `.git` history contains incremental AI-assisted scaffold commits; add your own tested fixes and sample/documentation commits. Do not claim all scaffolding was manually authored. No confidential assessment PDF, keys or raw evidence should be committed.

## Deployment and limitations

`render.yaml` provides a deployable configuration. A live URL is not included; connect your own GitHub repo and set credentials and a strong demo access code in Render. Share the code privately with the recruiter if authorised. This simple code gate is not production authentication. Use local memory only on a private single-user machine; shared hosting disables it. MemorySaver and browser history are volatile. The SQLite Store remembers only preferences across restarts on a persistent local disk. There is no production tenancy, rate-limiting gateway or candidate-supply dataset. Model and API availability, provider quota and country coverage affect output. The app is intended for permitted evaluation. Review [Adzuna API terms](https://developer.adzuna.com/docs/terms_of_service), including publication/attribution and use restrictions, before sharing reports or hosting. If public sample permission is unclear, request a private route from the recruiter.
