"""Serializable state: each node returns only the keys it changes."""
from typing import TypedDict, Annotated
from operator import add

class ScoutState(TypedDict, total=False):
    request_text: str
    request: dict                  # validated HiringRequest
    questions: list[str]           # current questions for routing
    exchanges: list[dict]          # question/answer history
    plan: dict                     # validated SearchPlan
    review_plan: bool              # optional second human approval
    target_override: int           # per-run sample target
    plan_review: dict              # original/approved plan and decision
    retries: int                   # number of broaden cycles, max 2
    seen: list[dict]                # all deduplicated candidate postings
    relevant: list[dict]            # LLM-verified postings + skills
    preferences: dict              # opt-in remembered currency
    batch_results: Annotated[list[dict], add]  # append parallel worker results safely
    failed_ids: list[str]           # ads with unavailable model assessment
    assessed_ids: list[str]         # don't reprocess duplicates on retry
    queries: list[dict]             # audit trail of successful/failed calls
    notes: list[str]               # assumptions, errors and limitations
    metrics: dict                  # deterministic market metrics
    brief: dict                    # validated MarketBrief JSON data
    markdown: str                  # readable report
    status: str                    # running / complete / needs_input / failed


class BatchState(TypedDict):
    """Worker input passed via Send, not written into the shared graph state."""
    request: dict
    batch: list[dict]
