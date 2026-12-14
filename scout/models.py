"""Pydantic schemas constrain every model response and the final report."""
from typing import Literal
from pydantic import BaseModel, Field

Confidence = Literal['High','Medium','Low']
Outlook = Literal['Favourable','Competitive','Hard to fill']

class HiringRequest(BaseModel):
    role: str = ''
    location: str = ''
    country: str = ''  # Adzuna country code, lower-case
    seniority: str = 'Any'
    work_mode: str = 'Any'
    currency: str = ''
    fx_rate: float | None = None  # optional user-supplied local -> requested
    questions: list[str] = Field(default_factory=list, max_length=3)
    assumptions: list[str] = Field(default_factory=list)

class SearchPlan(BaseModel):
    titles: list[str] = Field(min_length=1, max_length=5)
    days: int = Field(default=30, ge=7, le=90)
    target: int = Field(default=60, ge=10, le=300)

class SkillEvidence(BaseModel):
    name: str
    quote: str  # exact short text from supplied title/description

class JobAssessment(BaseModel):
    job_id: str
    relevant: bool
    skills: list[SkillEvidence] = Field(default_factory=list, max_length=20)

class BatchAssessment(BaseModel):
    jobs: list[JobAssessment]

class CompactJobAssessment(BaseModel):
    i: int = Field(ge=0, strict=True)  # zero-based index in this request
    relevant: bool
    skills: list[str] = Field(default_factory=list, max_length=8)

class CompactAssessment(BaseModel):
    jobs: list[CompactJobAssessment]

class Insight(BaseModel):
    finding: str
    confidence: Confidence
    posting_count: int
    evidence_ids: list[str]

class SalaryStats(BaseModel):
    currency: str
    period: str = 'annual'
    disclosed_count: int
    usable_count: int
    disclosure_pct: float
    median: float | None = None
    p25: float | None = None
    p75: float | None = None
    minimum: float | None = None
    maximum: float | None = None

class Recommendations(BaseModel):
    job_title: str
    salary_band: list[float] | None
    currency: str
    top_skills: list[str]

class BriefDraft(BaseModel):
    """The LLM chooses from evidence-backed options; code supplies all numbers."""
    suggested_title: str
    priority_skills: list[str] = Field(max_length=5)

class MarketBrief(BaseModel):
    summary: str
    insights: list[Insight]
    recommendations: Recommendations
    hiring_outlook: Outlook
    outlook_reason: str
    run_notes: dict
    demand: dict
    compensation: SalaryStats
    skills: list[dict]
    source: str = 'The Adzuna API — https://www.adzuna.co.uk/'

# Separate transport schema: strict Groq JSON Schema requires every property
# to be required and additionalProperties=false on all nested objects.
from pydantic import ConfigDict

class WireJobAssessment(BaseModel):
    model_config = ConfigDict(extra='forbid')
    i: int
    relevant: bool
    skills: list[str]

class WireAssessment(BaseModel):
    model_config = ConfigDict(extra='forbid')
    jobs: list[WireJobAssessment]
