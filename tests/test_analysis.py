from datetime import datetime, timezone
from scout.analysis import annual_salary, compute, canonical, confidence, verified_skills
from scout.models import JobAssessment, SkillEvidence

def job(id='1', **kw):
    return dict(id=id,title='Data Analyst',company='Acme',location='Bangalore',description='SQL, Postgres, Python',
                currency='INR',salary_min=100000,salary_max=200000,salary_is_predicted=0,salary_period='annual',
                created='2026-12-10T00:00:00Z',skills=['sql','postgresql','sql']) | kw

def test_salary_normalization():
    assert annual_salary(job(salary_min=10,salary_max=20,salary_period='hourly'))==31200
    assert annual_salary(job(salary_min=1000,salary_max=None,salary_period='monthly'))==12000
    assert annual_salary(job(salary_is_predicted=1)) is None
    assert annual_salary(job(salary_is_predicted=None)) is None
    assert annual_salary(job(salary_min=200,salary_max=100)) is None
    assert annual_salary(job(salary_period='unknown')) is None

def test_aggregate_and_fx():
    jobs=[job('1'),job('2',salary_min=300000,salary_max=400000),job('3',salary_is_predicted=1)]
    m=compute(jobs,{'currency':'USD','fx_rate':.01},'INR',datetime(2026,12,12,tzinfo=timezone.utc))
    assert m['demand']['observed_postings']==3
    assert m['demand']['last_7_days']==3
    assert m['compensation']['median']==2500
    assert m['compensation']['p25']==2000
    assert m['compensation']['p75']==3000
    assert m['compensation']['disclosed_count']==2
    assert all(s['count']==3 for s in m['skills'])

def test_empty_and_confidence():
    m=compute([],{},'USD')
    assert m['compensation']['median'] is None
    assert m['compensation']['disclosure_pct']==0
    assert confidence(50,.6)=='High' and confidence(15,.3)=='Medium' and confidence(1)=='Low'

def test_skill_evidence():
    a=JobAssessment(job_id='1',relevant=True,skills=[SkillEvidence(name='PostgreSQL',quote='Postgres'),SkillEvidence(name='postgres',quote='Postgres'),SkillEvidence(name='AWS',quote='Python')])
    assert verified_skills(job(),a)==['postgresql']
    assert canonical(' Postgres ')=='postgresql'


def test_alias_count_once_and_invalid_salary():
    m=compute([job(skills=['Postgres','postgresql','SQL','sql'],salary_min=float('nan'),salary_max=None)],{},'INR')
    assert {s['name']:s['count'] for s in m['skills']}=={'postgresql':1,'sql':1}
    assert m['compensation']['median'] is None


def test_reject_job_titles_and_generic_skill_labels():
    j=job(description='Front end developer, Python, automation environment, Java developer')
    a=JobAssessment(job_id='1',relevant=True,skills=[SkillEvidence(name=n,quote=n) for n in ['Front end developer','Python','automation environment','Java developer']])
    assert verified_skills(j,a)==['java','python']
