# Generate two real samples (required before submission)

No live API results are bundled because no user credentials were available. Do not replace this step with made-up numbers. After filling `.env` and running the tests, run these from the project root in Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe cli.py --request "Data Analyst, Bangalore" --target 30 --output samples/clear_request --private-evidence
.\.venv\Scripts\python.exe cli.py --request "Engineer, Texas" --target 30 --output samples/ambiguous_request --private-evidence
```

For the second run, answer the actual questions, e.g. `Software Engineer, Austin, Texas, any seniority`. The first should not pause; verify the behavior. If the model asks unnecessary questions or fails to clarify Engineer, inspect the prompts and adjust, then rerun. If live data is empty because of a service failure, fix the failure and rerun; thin legitimate data can be reported with caveats.

Expected folders after successful runs:

```text
samples/
  clear_request/{brief.json,brief.md,questions.json}
  ambiguous_request/{brief.json,brief.md,questions.json}
private_runs/
  clear_request/evidence.json
  ambiguous_request/evidence.json
```

Check salary data, relevance, counts, confidence labels and recommendations against private evidence. Check terms and permissions before publishing any Adzuna-derived data. Only share permitted aggregate sample briefs/questions; raw evidence is gitignored and can be shown privately during the interview if permitted. If permission for public samples is unclear, ask the recruiter for a private sharing route. Confirm no credentials, personal information or assessment PDF appear in Git. `questions.json` should be empty for a clear run and nonempty for the ambiguous one.
