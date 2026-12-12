# Talent Market Scout AI — Simple Recruiter Edition

An assessment prototype that converts a hiring request into an evidence-backed market brief. It uses LangGraph for explicit routing, Groq through LangChain for extraction and tool selection, and the Adzuna search API for job advertisements. It is not a production market intelligence product.

## 1. Windows setup (VS Code)

Install Python 3.11 from https://www.python.org/downloads/ (select **Add python.exe to PATH** during installation), VS Code, and Git. Extract this project and open the `TalentMarketScoutAI` folder in VS Code. Open Terminal > New Terminal. The commands below work in PowerShell and do not need execution policy changes because they invoke the virtual environment interpreter directly.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` in VS Code. Enter your real keys (without quotes unless a value requires them). Never share this file, paste secrets into chats, or commit it.

```dotenv
GROQ_API_KEY=your_groq_key
ADZUNA_APP_ID=your_adzuna_application_id
ADZUNA_APP_KEY=your_adzuna_application_key
GROQ_MODEL=openai/gpt-oss-20b
TARGET_POSTINGS=60
```

Obtain keys at https://console.groq.com/keys and https://developer.adzuna.com/. Confirm API plan limits and permitted usage. Free evaluation access is not an unlimited commercial licence. Model availability may change; use an available Groq model that supports tool calling and structured outputs.

## 2. Run and test

The simplified Overview presents job counts, plain-language findings and hiring advice. Salary recommendations require five usable salaries. Small samples are marked as insufficient to determine hiring difficulty in the overview; the formal three-category outlook, per-insight confidence and evidence IDs remain in Advanced details and the exported brief. Search plan approval remains available but is off by default.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the Local URL printed in the terminal (usually http://localhost:8501). Choose a suggested request or type your own. For the mandatory clear run, enter `Data Analyst, Bangalore` and leave **Let me review the search before starting** unchecked under Optional search settings to demonstrate the direct path. For the ambiguous run, click **New research**, enter `Engineer, Texas`, answer the actual questions (e.g. Software Engineer, Austin, Texas), and click **Continue research**. Enable plan review under Optional search settings to demonstrate the optional second interrupt: edit equivalent titles, date window or target and approve (or cancel before fetching). The execution timeline records completed nodes, not simulated progress. After two runs, use **Compare markets**. Use the download buttons for JSON, Markdown or a ZIP containing both and `questions.json`. Stop the server with Ctrl+C.

The sidebar's Research history retains the last five completed runs in this browser session; switching to a stored report makes no API calls. The Jobs found tab filters by employer/title/location, skill and usable pay, and opens source snippets and HTTPS listing links. Salary and skills charts use the same validated report, with no fabricated data. Do not publish private source snippets. History and checkpoints are not persistent.

To see the CLI and graph pause directly:

```powershell
.\.venv\Scripts\python.exe cli.py --request "Engineer, Texas"
```

For a quick live connectivity check (one Adzuna page, no LLM):

```powershell
.\.venv\Scripts\python.exe -c "from scout.jobs import search_jobs; r=search_jobs.invoke(dict(title='Data Analyst',location='Bangalore',country='in',days=30,page=1)); print('returned:',len(r['jobs']),'error:',r.get('error'))"
```

### macOS / Linux alternative

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
# fill .env
.venv/bin/python -m pytest -q
.venv/bin/python -m streamlit run app.py
```

## 3. Project structure and reading order

```text
TalentMarketScoutAI/
├── app.py                 # Streamlit UI and download buttons
├── cli.py                 # Terminal interface / sample exporter
├── requirements.txt       # Dependencies
├── .env.example           # Credential names; no secret values
├── .gitignore             # Protect secrets and private evidence
├── scout/
│   ├── __init__.py
│   ├── config.py          # Environment, model, supported currencies
│   ├── models.py          # Pydantic request, plan, assessment, brief schemas
│   ├── state.py           # TypedDict graph state
│   ├── llm.py             # Structured LLM helper, retry malformed results
│   ├── jobs.py            # @tool, requests, retries, normalization, dedupe
│   ├── analysis.py        # Verified skills, salary and deterministic statistics
│   ├── graph.py           # All nodes, routing, checkpointer
│   ├── report.py          # Markdown renderer from Pydantic JSON
│   └── runner.py          # Thread ID, Command resume, export
├── ui/                   # Streamlit theme, charts, evidence, comparison
│   ├── theme.py
│   └── dashboard.py
├── .streamlit/config.toml # Product theme
├── tests/
│   ├── test_analysis.py   # Pure numerical tests
│   └── test_graph.py      # Mocked graph, clarification, batch, quota tests
├── samples/README.md      # Generate two real runs before submission
├── WRITEUP.md             # One-page technical write-up draft
└── DEMO_SCRIPT.md         # Recording and interview preparation
```

Start with `models.py`, then `state.py`, `jobs.py`, `analysis.py`, `graph.py`, `runner.py`, then `app.py`. In VS Code, select the .venv interpreter using Python: Select Interpreter.

## 4. Architecture

```mermaid
flowchart TD
    S([START]) --> I[Intake]
    I -->|ambiguous| C[Clarify: interrupt]
    C -->|Command resume| I
    I -->|still unclear after 3 rounds| Z[Stop safely]
    I -->|clear| P[Plan]
    P -->|review enabled| H[Approve or edit plan: interrupt]
    H -->|approved| F[Fetch via bound tool]
    H -->|cancelled| E
    P -->|review disabled| F
    F --> R[Screen and extract in batches]
    R -->|insufficient and retries remain| B[Broaden date window]
    B --> F
    R -->|enough or no retries left| A[Aggregate statistics]
    A --> W[Write Pydantic brief]
    W --> E([END])
    Z --> E
    I -->|model unavailable| E
```

The intake node decides whether required details are known. Optional seniority/work mode defaults to Any; country is inferred only when clear. Ambiguous input triggers `interrupt()`. The runner passes `Command(resume=answer)` with the same thread ID and the same compiled graph, then intake validates again. A new request has a new thread. MemorySaver is intentionally in-memory: restart loses checkpoints.

Search plan defaults to 30 days, equivalent title variants and target 60 (or the UI/CLI-configured target). Optional plan approval pauses before the first jobs call, records the original and approved plan, and preserves the role and location. The LLM is bound to `search_jobs` and chooses title/page pairs; code executes permitted calls and enforces location, country, date window, budget and dedupe. Each round can make up to 3 logical search calls; each API call can make up to 3 HTTP attempts. If too few relevant ads remain after screening, the graph extends the date range by 30 days per retry, capped at 90 (default: 60 then 90), retaining role and location. It stops early for authentication/quota failures. Relevance and evidence-backed skill extraction run in groups of 15 for all candidates (including >200). Failed batches are excluded and noted. `analysis.py` merges per-posting evidence, not averages of batch medians.

### Typed state field by field

| Field | Meaning |
|---|---|
| request_text | Original user input |
| request | Validated request serialized from Pydantic |
| questions | Unresolved questions for conditional routing |
| exchanges | Full Q&A history across interrupts |
| plan | Titles, search days and desired sample size |
| review_plan | Whether optional second pause is enabled |
| target_override | Requested minimum relevant sample size |
| plan_review | Original and approved search plan or cancellation |
| retries | Broaden cycles (maximum two) |
| seen | All deduplicated candidates |
| relevant | Model-confirmed ads with verified skill mentions |
| assessed_ids | IDs already processed; prevents duplicate model work |
| queries | Search audit: title/page, returned count, errors |
| notes | Assumptions and errors carried across nodes |
| metrics | Computed demand, pay and skill statistics |
| brief | Final validated MarketBrief dictionary |
| markdown | Human-readable rendering of the same brief |
| status | Running, complete, needs_input, cancelled, or failed |

### Analysis and decisions

- Demand: count distinct relevant advertisements, not total market openings. Dates are measured in UTC, employer names are grouped case-insensitively. Search API `count` is recorded per query, never summed across overlapping searches.
- Compensation: exclude predicted salaries and unknown prediction flags. Each usable ad contributes the midpoint of its range, or the sole known bound. Exclude inverted ranges and nonpositive values. Use local market currency. Explicit hourly, monthly, weekly, daily periods are annualised (2080 hours, 12 months, 52 weeks, 260 days). If API supplies no period, annual is an explicitly disclosed assumption, not verified. Optional FX rate must be provided by user, otherwise local currency with a caveat. No mixed-country searches or automatic FX. Median and interpolated P25/P75 are computed across all salary observations. Salary recommendation is withheld for fewer than five usable observations.
- Skills: model extracts short exact text evidence, Python validates that the quote occurs in the ad and contains the skill/alias. Canonical variants such as Postgres/PostgreSQL merge; a set counts each skill once per ad. Snippets are incomplete and not all aliases are covered.
- Confidence: High = at least 50 supporting ads and at least 60% coverage; Medium = at least 15 supporting ads and at least 30% coverage; Low otherwise. Coverage is relevant sample share, not statistical certainty. The heuristics can be tuned; they don't make the source representative.
- Outlook: a transparent demand-only heuristic; high posting count, employer diversity and recency may signal higher competition; low diversity and recency may suggest lower visible competition. Candidate supply is unmeasured. The required category defaults to Competitive with an explicit no-evidence caveat when the sample is empty. Do not present as time-to-hire evidence.
- Final report: model chooses title and priority skills from observed options. Python builds Pydantic MarketBrief with exact computed numbers; Markdown renders the same object. No model-generated statistics. JSON includes evidence IDs for findings. Private evidence export links IDs back to the real source records, subject to terms.

## 5. Generate actual submission samples

See `samples/README.md`. The two samples must be generated with your keys; synthetic fixtures are only tests and must not be submitted as real results. Review all numbers and source restrictions before publishing. If the free quota is too small, set `TARGET_POSTINGS=20` for development, document this in the brief, and restore a higher target for final runs if allowed.

## 6. Optional deployment (Render)

Push a clean GitHub repository first. Create a Python Web Service on Render, connect the repository, choose build command `pip install -r requirements.txt`, start command `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT`. Set the same environment variables in Render's Environment panel (never upload `.env`). Check Render's current plan conditions. Keep the demo private or access-controlled where possible: public users could consume your API quota; Adzuna evaluation permissions may not cover ongoing public/commercial use. Local demo is sufficient for mandatory submission. An in-memory checkpointer will not survive service restarts or multi-worker deployments.

## 7. Known limitations / troubleshooting

| Problem | Action |
|---|---|
| Python not found | Install Python 3.11, run `py -0p`, reopen terminal |
| No module named langgraph | Install requirements with same virtual-env Python |
| API 401/403 | Verify credentials, plan access and country |
| API 429 | Respect quota and retry-after; lower target and try later |
| Groq invalid model or structured output | Choose supported model in console; run tests; don't fake output |
| No postings / no salaries | Report low evidence; change scope only if desired; not a crash |
| Browser won't resume after restart | MemorySaver is in process; begin new run |
| Slow large sample | Use smaller target for development; batch processing is sequential |

Public API returns snippets, not complete postings; location, seniority, work mode, salary period and employer identity may be incomplete. Ad duplicates may survive when wording changes. Model relevance can be wrong; confidence tags are heuristics. The query strategy is deliberately budgeted and the LLM cannot query arbitrary scope. Automatic FX, persistent memory and parallel Send are not implemented. Plan approval and streaming node progress are implemented, but their graph tests and browser rendering require local verification. Live credentials and service compatibility must be verified locally. Four numerical tests passed in the creation environment; dependency installation was unavailable, so the graph integration tests and live runs have not yet been executed there.

## 8. Source and usage

Source: [The Adzuna API](https://www.adzuna.co.uk/). See [developer terms](https://developer.adzuna.com/docs/terms_of_service), [search docs](https://developer.adzuna.com/docs/search), [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts), [Groq LangChain](https://console.groq.com/docs/langchain). This is a personal evaluation prototype. Verify rights before public sample publication and deployment; do not upload raw ads or confidential material. Do not commit the assessment document or any API credentials.

## 9. Git and submission

This archive includes actual local Git history for the scaffold and enhancements, created under the generic author `Project scaffold`. Keep this history if using the new folder. See `IMPLEMENTATION_GUIDE.md` for setup, meaningful commits for your own testing/fixes, sample export, push and demo checklist. Do not claim the scaffold commits were personally authored by you. The assessment permits AI coding assistance; understand and verify the code.
