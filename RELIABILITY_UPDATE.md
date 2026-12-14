# Reliability update v2 — installation and verification

This patch is based on `TalentScout_Quality_Update.zip`. It keeps the existing Streamlit interface, StateGraph, typed state, tool calling, clarification, plan approval, checkpointer, Send threshold and Store. It does not replace your locally corrected `tests/test_graph.py`.

## What changed
- Temporary Groq HTTP 429, timeouts and server failures get bounded recovery. A configured alternate model may be tried, and short provider-requested cooldowns are respected. Known daily quota failures and authentication errors are not repeatedly retried against the same model.
- A thread-safe recovery budget is shared by the graph's structured calls and parallel analysis workers: up to four extra transport reservations and 30 seconds of cumulative reserved sleep by default. This is separate from the maximum two search-broadening retries. It is not a total run timeout or a guarantee of provider success.
- For a remaining target of 30 or fewer confirmed matches, fetch at most one Adzuna page per search attempt rather than two or three. All collected postings still enter the existing analysis path. Larger targets retain up to three pages per attempt. If the smaller first search does not meet the target, the existing broaden logic decides what to do. The search policy may retrieve fewer total postings than older runs; reports remain samples.
- Reports give counts of unresolved failures and safe provider issue codes. Successful recovery does not itself cause an incomplete-evidence warning. Unresolved failures still do, and confidence is not inflated.
- Existing token-budget splitting and parallel Send routing above 200 are unchanged. No API quotas are bypassed. If limits are shared or exhausted, a partial report remains necessary.

## Windows / VS Code
1. Save both existing sample reports before restarting the app (session history is in memory).
2. Stop Streamlit with Ctrl+C. Back up your project or commit your reviewed existing work.
3. Extract the patch, then copy the contents into the project folder containing `app.py`. Replace the included files only. Do not delete `.env`, `.venv`, `.git`, `.scout_data`, `samples`, or your corrected `tests/test_graph.py`.
4. No new dependencies are required. Keep your existing keys. Edit the following settings in `.env` (do not duplicate keys):

```env
GROQ_MODEL=openai/gpt-oss-20b
GROQ_FALLBACK_MODEL=openai/gpt-oss-120b
ANALYSIS_TOKEN_BUDGET=3000
TARGET_POSTINGS=20
GROQ_RECOVERY_WAIT_SECONDS=60
```

Use an empty fallback setting if the alternate is not available in your account. The optional wait budget defaults to 30 seconds and is capped at 120; setting 60 allows a longer temporary cooldown. Provider response times add to this budget, so full research may take over two minutes.

5. Run all tests (no API calls):

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Your previous 49 tests plus nine new tests should be collected (58 in total if your local test files otherwise match the Quality Update). Verify all pass before claiming that number. The local test correction must remain in place.

6. Start Streamlit:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Confirm the sidebar reads `Reliability update v2`. Start ONE new `Data Analyst, Bangalore` research run with target 20, 30 days, and INR. The UI target overrides `.env`. Let the run finish. Under Research Details, check the collected count, LLM-assessed count, rejected count, provisional count, unassessed count, stop reason and API errors. Save a successful report. If a warning remains, inspect the actual issue code. A completed run with no unresolved errors should have no incomplete-evidence warning. Zero broaden retries is correct when the target is reached.

7. After local verification, stage and commit the patch:

```powershell
git add app.py scout/graph.py scout/llm.py scout/recovery.py scout/retry_policy.py scout/quality.py tests/test_retry_policy.py tests/test_llm_reliability.py RELIABILITY_UPDATE.md
git diff --cached --stat
git commit -m "fix(agent): recover transient provider failures and reduce overfetching"
```

## Verification performed here
- Python syntax compilation passed.
- 29 dependency-free tests passed (25 prior tests and 4 new tests).
- 4 new mocked-provider tests passed in isolation with lightweight local message/config stand-ins because LangChain is not installed in this environment. These stand-ins are NOT included in the patch and are NOT a substitute for actual integration tests.
- Full pytest collection blocked by missing LangChain/LangGraph dependencies here. The new real-graph mocked test and full integration suite must run in your existing Windows environment.
- No live Groq or Adzuna credentials were used. Actual latency, quota behaviour, live report quality and deployment remain to be verified. The screenshot did not expose the exact error code for this run; this patch addresses known weaknesses in the earlier source rather than claiming to diagnose the exact live failure.

## Final submission
Do not remove the limited-evidence warning, lower confidence thresholds artificially, or present job ads as a census. If the free providers still limit coverage, retain the warning and describe the limitation honestly. Complete the actual sample JSON/Markdown reports and question history, one-page write-up, public GitHub repository with no secrets, and 2–3 minute demo. Deploy only if access and API terms permit it.
