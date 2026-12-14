"""Compact LLM analysis helpers; local evidence verification is deterministic.

Every collected ad is included in the request. The model returns a short indexed
record rather than repeating long IDs and quotations. Python checks each skill
against the original snippet and fills in recognised literal skill mentions.
"""
import re
from collections import Counter
from scout.analysis import ALIASES, canonical, useful_skill

# A supplement, not a closed vocabulary: the model can propose other grounded
# domain skills. These are mention counts, not proof of a mandatory requirement.
CATALOG = (
    'SQL', 'Python', 'Java', 'JavaScript', 'TypeScript', 'C++', 'C#', '.NET',
    'HTML', 'CSS', 'React', 'Angular', 'Vue.js', 'Node.js', 'Express.js',
    'Django', 'Flask', 'FastAPI', 'Spring Boot', 'Git', 'GitHub', 'REST API',
    'Docker', 'Kubernetes', 'AWS', 'Azure', 'Google Cloud', 'Linux',
    'PostgreSQL', 'MySQL', 'MongoDB', 'Redis', 'Oracle', 'SQLite',
    'Excel', 'Power BI', 'Tableau', 'DAX', 'Power Query', 'Pandas', 'NumPy',
    'PySpark', 'Spark', 'Databricks', 'Snowflake', 'SAS', 'ETL', 'Airflow',
    'Statistics', 'Data Visualization', 'Data Modelling', 'Machine Learning',
    'Business Intelligence', 'Data Analysis', 'Data Quality', 'A/B Testing',
    'Selenium', 'Playwright', 'Jenkins', 'CI/CD', 'Testing', 'Agile', 'Scrum',
    'Salesforce', 'SAP', 'Financial Modelling', 'Accounting', 'AutoCAD',
    'SolidWorks', 'Project Management', 'Risk Management', 'Communication',
)

def contains(text, phrase):
    return bool(phrase and re.search(r'(?<![\w])'+re.escape(phrase)+r'(?![\w])', text))


def grounded_skills(job, suggestions=()):
    text=' '.join(job.get('description','').casefold().split())
    found=set()
    for raw in (*CATALOG, *suggestions):
        name=canonical(raw)
        if not useful_skill(name) or name in {'analytics','data analytics','reporting','dashboards'}:
            # Generic outcome labels alone are less useful than specific tools.
            # Keep data analytics merged into the data analysis competency below.
            if name == 'data analytics': name='data analysis'
            else: continue
        variants={name,raw.casefold(),*(k for k,v in ALIASES.items() if v==name)}
        if name=='data analysis': variants.add('data analytics')
        if any(contains(text, v) for v in variants): found.add(name)
    return sorted(found)


def compact_postings(jobs, recovery=False):
    # Retain the entire available API snippet, not a sampled subset of postings.
    # Recovery keeps each index but reduces description text to avoid oversized requests.
    limit=max(80,min(500,12000//max(1,len(jobs)))) if recovery else None
    return [{'i':i,'title':j['title'],'location':j['location'],
             'description':j['description'][:limit] if recovery else j['description']}
            for i,j in enumerate(jobs)]


def resolve_rows(jobs, rows):
    """Accept only unique, in-range indices. Missing/conflicting rows stay unknown."""
    counts=Counter(row.i for row in rows)
    by_index={row.i:row for row in rows if counts[row.i]==1 and 0<=row.i<len(jobs)}
    relevant=[]; failed=[]
    for i,j in enumerate(jobs):
        row=by_index.get(i)
        if row is None:
            failed.append(j['id'])
        elif row.relevant:
            relevant.append({**j,'skills':grounded_skills(j,row.skills),'assessment_method':'llm'})
    return relevant,failed


def request_groups(jobs, token_budget=5500):
    """Pack all ads into API-sized requests, retaining every ad and full snippet.

    Estimate, not tokenizer-exact: characters/3 plus output allowance per row.
    Leave room for schema, request context, and model reasoning. The LangGraph
    direct node still runs once; only actual oversized requests are subdivided.
    """
    group=[]; cost=650
    for job in jobs:
        row_chars=sum(len(str(job.get(k,''))) for k in ('title','location','description'))
        estimate=(row_chars+2)//3 + 60
        if group and cost+estimate>token_budget:
            yield group
            group=[]; cost=650
        group.append(job); cost+=estimate
    if group: yield group
