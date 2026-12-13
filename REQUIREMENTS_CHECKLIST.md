# Assessment coverage and verification checklist

Implementation is not the same as runtime verification. Check each feature locally before claiming it works.

| Requirement | Implementation | Local verification |
|---|---|---|
| Intake role/location/details in typed state | `models.py`, `state.py`, intake | Clear request |
| Clarify or skip, 1–3 questions | `route_intake`, `clarify` | Ambiguous and clear test |
| `interrupt`, `Command(resume)`, checkpointer | `graph.py`, `runner.py` | Same-thread test |
| Plan titles/location/dates/target | `plan`, `approve_plan` | Review form |
| LangChain `@tool` bound to model | `jobs.py`, `fetch` | Tool test/live run |
| Deduplication | `merge_unique` | Duplicate test |
| Conditional enough-or-broaden, max 2 | `route_enough`, `broaden` | Thin market test |
| Analyse >200 in batches | `dispatch_batches`, `screen_direct`, `screen_batch` | 200/201 boundary and >200 fixture |
| Demand, recency, employers | `compute` | Numerical tests + evidence |
| Compensation, median/middle 50%, disclosure | `analysis.py` | Numerical tests + real sample |
| Skills once per ad, variants merged | `verified_skills`, `canonical`, `compute` | Numerical tests |
| Pydantic brief; JSON + Markdown | `MarketBrief`, `report.py` | Export and compare |
| Summary 2–3 sentences, insights confidence/counts | `write_brief`, `compute` | Report |
| Title, band, priority skills | `Recommendations` | Report |
| Exactly one Favourable/Competitive/Hard to fill and reason | `write_brief` | Report (demand-only proxy) |
| Run notes with Q&A, assumptions, sample size | `write_brief`, `report.py` | Audit |
| Vague replies, missing/invalid salary, timeout/rate limit | input stop, salary normalization, HTTP retry | pytest |
| Minimal UI that handles pause | `app.py` | Browser |
| Search plan approval/edit | `approve_plan` | Graph + browser |
| Parallel analysis with Send | `dispatch_batches`, `batch_results` reducer | Graph tests |
| Malformed output retry / optional fallback | `llm.py` | Graph test |
| Long-term LangGraph Store memory | `preferences.py`, SQLite | Roundtrip/restart test |
| Deployed app | Render template | **Pending actual deployment and link** |
| Public repo / commits / README / env example | included local Git history | **Pending push** |
| Two real sample runs | CLI + export bundle | **Pending real credentials/runs** |
| One-page write-up | `WRITEUP.md` | Review |
| 2–3 minute video | `DEMO_SCRIPT.md` | **Pending recording** |

Build checks: Python syntax validation; 11 offline dependency-free tests passed. Full framework installation failed in the build environment because packages were unavailable. Actual graph, API tool, SQLite Store and UI runtime verification are pending. No live reports or deployment links are fabricated.
