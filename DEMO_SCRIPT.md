# Demo walkthrough (2–3 minutes)

Record only after you have completed real tests and verified the results. Do not show .env or keys on screen. Adapt the wording to your actual results and implementation choices; do not claim features you have not tested.

**0:00–0:25 — Problem and app.** Show the Streamlit app. Explain that the agent helps hiring teams understand salary, demand, skills and visible hiring competition based on actual job advertisements.

**0:25–0:55 — Clear request.** Show a previously completed real `Data Analyst, Bangalore` run (plan review disabled) or run it live if the API is fast. Point to sample count, salary disclosure, median and verified skill frequencies. Explain these are observed advertisements, not a complete market census. Show interactive skill charts, compensation, evidence explorer and report exports.

**0:55–1:25 — Human-in-the-loop.** Start `Engineer, Texas`. Show the questions, explain `interrupt()` and answer Software Engineer, Austin, Texas (adjust to actual questions). Show the same graph/thread resuming, then the optional plan approval checkpoint before any job fetch. Approve the plan and show real node progress. If API work takes longer, use edited recording segments of the actual run; don't imply simulated data is live.

**1:25–2:05 — Code.** Open `scout/state.py`, `scout/graph.py`, `scout/jobs.py` and `scout/analysis.py`. Explain conditional edges, max two broaden retries, tool binding, de-duplication, batches of 15, verified quotes and Python median computation. Open `scout/models.py` to show Pydantic output.

**2:05–2:35 — Robustness.** Explain that missing salaries stay unavailable, estimates aren't used, confidence is based on evidence count/coverage, and outlook is a heuristic because supply is unknown. Show test output if it really passed.

**2:35–2:50 — Wrap up.** Show market comparison and repository Git log, README and both real sample folders. Mention persistent checkpoints and richer evidence as next steps. Share a viewable link to the screen recording with recruiter.

## Questions to prepare

1. Why LangGraph rather than one LLM prompt? Explicit state, conditional routing, checkpointed interrupts and bounded retries.
2. Why MemorySaver and thread ID? Resuming the exact paused run; a restart loses the memory.
3. Why separate screen and analyse? Relevance and extraction need a model; statistics require repeatable calculations; screen count drives retry.
4. Why a real @tool and bind_tools? Model chooses permitted searches; code validates scope and executes tool calls.
5. Why no average of medians? The global median must use all salary observations.
6. Why no invented salary when data is missing? It is not evidence; exclude predicted pay and show missingness.
7. Why batching? Context/token budget and bounded failure scope; merge evidence by unique ID.
8. Can an outlook measure talent scarcity? No; current prototype estimates visible demand-side competition only.
9. How do you handle a vague reply? Revalidate after resume, ask again if needed, stop after three rounds.
10. What changes for production? Licensed data, persistent checkpoint storage, authorization, rate controls, more validation, observability and FX support.
