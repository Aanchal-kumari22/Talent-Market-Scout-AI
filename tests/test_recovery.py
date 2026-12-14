from scout.recovery import exact_scope_match, failure_message, provider_issue
from scout.fast_analysis import compact_postings

REQ={'role':'Data Analyst','location':'Bangalore','seniority':'Any','work_mode':'Any'}
JOB={'id':'1','title':'Data Analyst','location':'Bengaluru, Karnataka','description':'SQL '*1000}


def test_exact_match_and_alias():
    assert exact_scope_match(REQ, JOB)
    assert not exact_scope_match(REQ, {**JOB,'title':'Senior Data Analyst'})
    assert not exact_scope_match(REQ, {**JOB,'location':'Hyderabad'})
    assert not exact_scope_match({**REQ,'seniority':'Fresher'}, JOB)
    assert not exact_scope_match({**REQ,'work_mode':'Remote'}, JOB)
    assert not exact_scope_match({**REQ,'role':'C++ Developer'}, {**JOB,'title':'C# Developer'})


def test_error_not_zero_market():
    assert 'could not be retrieved' in failure_message([{'error':'Adzuna HTTP 429'}],0,0,0,0)
    assert 'could not be assessed' in failure_message([],50,0,50,0)
    assert 'provisional' in failure_message([],50,30,20,30)
    assert not failure_message([{'error':None}],0,0,0,0)


def test_rate_limit_classification():
    class Error(Exception): status_code=429
    assert provider_issue(Error('Request too large'))=='request_too_large'
    assert provider_issue(Error('Rate limit reached'))=='rate_limit'


def test_recovery_keeps_all_indices():
    jobs=[{**JOB,'id':str(i)} for i in range(100)]
    rows=compact_postings(jobs,recovery=True)
    assert len(rows)==100 and [r['i'] for r in rows]==list(range(100))
    assert len(rows[0]['description'])<len(JOB['description'])
    assert compact_postings(jobs)[0]['description']==JOB['description']
