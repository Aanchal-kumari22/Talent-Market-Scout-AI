"""Serializable state: each node returns only the keys it changes."""
from typing import TypedDict, Any

class ScoutState(TypedDict, total=False):
    request_text: str
    request: dict                  # validated HiringRequest
    questions: list[str]           # current questions for routing
    exchanges: list[dict]          # question/answer history
    plan: dict                     # validated SearchPlan
    retries: int                   # number of broaden cycles, max 2
    seen: list[dict]                # all deduplicated candidate postings
    relevant: list[dict]            # LLM-verified postings + skills
    assessed_ids: list[str]         # don't reprocess duplicates on retry
    queries: list[dict]             # audit trail of successful/failed calls
    notes: list[str]               # assumptions, errors and limitations
    metrics: dict                  # deterministic market metrics
    brief: dict                    # validated MarketBrief JSON data
    markdown: str                  # readable report
    status: str                    # running / complete / needs_input / failed
