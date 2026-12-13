"""Exercise the real tool using mocked HTTP responses. No credentials or network."""
from types import SimpleNamespace
import requests
from scout.jobs import search_jobs


def invoke():
    return search_jobs.invoke(dict(title='Data Analyst', location='Bengaluru', country='in'))


def setup(monkeypatch):
    monkeypatch.setenv('ADZUNA_APP_ID','fake-id')
    monkeypatch.setenv('ADZUNA_APP_KEY','fake-key')
    monkeypatch.setattr('scout.jobs.time.sleep',lambda _:None)


def test_success_and_alias(monkeypatch):
    setup(monkeypatch)
    def get(url,params,timeout):
        assert params['where']=='Bangalore' and params['what']=='Data Analyst'
        return SimpleNamespace(status_code=200,json=lambda:{'count':100,'results':[{'id':'one','title':'Data Analyst','description':'SQL','salary_is_predicted':0}]})
    monkeypatch.setattr('scout.jobs.requests.get',get)
    r=invoke(); assert r['api_count']==100 and len(r['jobs'])==1 and r['error'] is None


def test_rate_limit(monkeypatch):
    setup(monkeypatch); calls=[]
    def get(*a,**kw):
        calls.append(1); return SimpleNamespace(status_code=429,headers={'Retry-After':'1'})
    monkeypatch.setattr('scout.jobs.requests.get',get)
    r=invoke(); assert len(calls)==3 and '429' in r['error'] and not r['jobs']


def test_timeout(monkeypatch):
    setup(monkeypatch); calls=[]
    def get(*a,**kw):
        calls.append(1); raise requests.Timeout('fake secret should never appear')
    monkeypatch.setattr('scout.jobs.requests.get',get)
    r=invoke(); assert len(calls)==3 and 'timeout' in r['error'] and 'secret' not in r['error']


def test_malformed(monkeypatch):
    setup(monkeypatch)
    monkeypatch.setattr('scout.jobs.requests.get',lambda *a,**kw:SimpleNamespace(status_code=200,json=lambda:{'results':'bad'}))
    assert invoke()['error']


def test_long_retry_after(monkeypatch):
    setup(monkeypatch)
    monkeypatch.setattr('scout.jobs.requests.get',lambda *a,**kw:SimpleNamespace(status_code=429,headers={'Retry-After':'120'}))
    assert 'retry later' in invoke()['error']
