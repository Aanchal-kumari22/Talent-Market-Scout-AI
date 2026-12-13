# Demo walkthrough (2–3 minutes)

Use verified live results from your own run. Do not present synthetic tests as real ads. Keep keys and confidential assessment out of screen capture. Update this script if local testing reveals limitations.

**0:00–0:25 — Product.** “Talent Market Scout converts a hiring request into four answers: observed jobs, compensation, skills and an indicative hiring outlook. I designed the UI for a recruiter rather than a developer.” Open a previously completed real clear-request report; show the four metrics and recommended hiring plan. Explain that ads are a sample and the provider count is separate.

**0:25–0:55 — Human control.** Start `Engineer, Texas`. Show the actual questions and explain why the occupation/location is ambiguous. Answer them and, with optional review enabled, show the proposed title variants/date range/target. Approve an edit. If a live request takes longer than the recording window, cut the wait transparently or use a previously completed run for the results.

**0:55–1:35 — Code.** Open `scout/state.py`: typed state, `batch_results` reducer, IDs and retry counter. In `scout/graph.py`, show `interrupt()`, `route_intake`, `route_enough`, `Send`, the batch worker and merge; in `runner.py` show unique thread IDs and `Command(resume=...)`. Explain the 200-posting threshold, 15-ad parallel groups above it, and sequential recovery only after incomplete direct results. Show the `@tool` in `jobs.py` and Pydantic models. “The model chooses bounded queries and extracts skills; Python calculates numerical facts.”

**1:35–2:15 — Evidence.** Show Market Report, Job Listings, and one supporting insight in Research Details. Explain deduplication, salary disclosure, median and middle 50%, confidence and max two search retries. Show JSON/Markdown export. State that candidate supply is not measured, so hiring outlook is a directional heuristic.

**2:15–2:45 — Extra features and limitations.** Save currency/target in Preferences, start a new run and show the remembered setting (local SQLite Store). Mention session comparison. Show `git log --oneline` and local pytest results. Mention API snippet/coverage and quota limitations; if some integration is unverified say so. Close with the public repository and any actually deployed demo link.

## Interview prompts
- How is a StateGraph different from calling an LLM once? Explain nodes, edges, typed state and conditional paths.
- What happens after an interrupt? Same thread; checkpoint; node restarts, so no side effects before interrupt.
- How does `Send` work? Independent worker inputs, reducer appends outputs, merge runs after workers finish. Bound concurrency avoids request bursts.
- How are retries bounded? Three search rounds at most, distinct from HTTP retry attempts and structured-output retries.
- How can you trust the report? Source IDs, actual text skill quotes, deterministic math and validated schemas; no guaranteed market coverage.
- Why Store and MemorySaver both? Store is cross-run preference persistence, MemorySaver is thread-scoped pause/resume.
- How do you handle missing pay or unknown candidate supply? Show missing data, withhold unsupported salary bands and qualify required outlook.
