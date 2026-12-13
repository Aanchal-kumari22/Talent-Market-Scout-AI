"""No network or real keys. Fake model and tool exercise the actual StateGraph."""
import json
from types import SimpleNamespace
from langchain_core.tools import tool
from scout.graph import build_graph
from scout.models import HiringRequest, SearchPlan, BatchAssessment, JobAssessment, SkillEvidence, BriefDraft
from scout.runner import start,resume,pending,new_config
from scout.jobs import normalize,merge_unique

class FakeModel:
    def __init__(self): self.batch_sizes=[]; self.tool_calls=0
    def with_structured_output(self,schema,**kwargs):
        def invoke(messages):
            p=json.loads(messages[-1].content)
            if schema is HiringRequest:
                if p['request']=='Engineer, Texas' and not p['exchanges']:
                    return HiringRequest(role='Engineer',location='Texas',country='us',questions=['What engineer?','Which city?'])
                if p['request']=='Engineer, Texas':
                    if p['exchanges'][-1]['answer']=='unsure': return HiringRequest(role='Engineer',location='Texas',country='us',questions=['What engineer?'])
                    return HiringRequest(role='Software Engineer',location='Austin',country='us')
                return HiringRequest(role='Data Analyst',location='Bangalore',country='in')
            if schema is SearchPlan: return SearchPlan(titles=[p['role']])
            if schema is BatchAssessment:
                self.batch_sizes.append(len(p['postings']))
                return BatchAssessment(jobs=[JobAssessment(job_id=j['id'],relevant=True,skills=[SkillEvidence(name='SQL',quote='SQL')]) for j in p['postings']])
            if schema is BriefDraft: return BriefDraft(suggested_title=p['title_options'][0],priority_skills=p['skill_options'][:5])
            raise AssertionError(schema)
        return SimpleNamespace(invoke=invoke)
    def bind_tools(self,tools,**kwargs):
        def invoke(messages):
            self.tool_calls+=1
            p=json.loads(messages[-1].content); title,page=p['allowed_title_page_pairs'][0]
            return SimpleNamespace(tool_calls=[{'name':tools[0].name,'args':{'title':title,'page':page}}])
        return SimpleNamespace(invoke=invoke)

def fixture_tool(n, duplicates=False):
    @tool
    def search_jobs(title:str,location:str,country:str,days:int=30,page:int=1)->dict:
        """Synthetic fixture only, never used in app."""
        jobs=[]
        for i in range(n):
            identifier=str(i) if duplicates else f'{days}-{page}-{i}'
            jobs.append(normalize({'id':identifier,'title':title,'location':{'display_name':location},'company':{'display_name':'Acme '+identifier},'description':'SQL and Python','salary_min':50000,'salary_max':70000,'salary_is_predicted':0},country))
        return {'jobs':jobs,'error':None}
    return search_jobs

def test_clear_and_pause_resume(monkeypatch):
    monkeypatch.setenv('TARGET_POSTINGS','10')
    model=FakeModel(); graph=build_graph(model,fixture_tool(15)); config=new_config()
    result=start(graph,'Data Analyst, Bangalore',config)
    assert not pending(result) and result['brief']['demand']['observed_postings']>=10
    assert model.tool_calls>0 and result['retries']==0
    config=new_config(); result=start(graph,'Engineer, Texas',config)
    assert pending(result)['type']=='clarification' and not result.get('brief')
    result=resume(graph,'Software Engineer, Austin',config)
    assert result['brief']['run_notes']['questions_and_answers'][0]['answer']=='Software Engineer, Austin'

def test_thin_retry_and_dedupe(monkeypatch):
    monkeypatch.setenv('TARGET_POSTINGS','60')
    model=FakeModel(); result=start(build_graph(model,fixture_tool(2,True)),'Data Analyst, Bangalore',new_config())
    assert result['retries']==2 and result['brief']['demand']['observed_postings']==2
    assert model.tool_calls==3

def test_over_200_batching(monkeypatch):
    monkeypatch.setenv('TARGET_POSTINGS','300')
    model=FakeModel(); result=start(build_graph(model,fixture_tool(50)),'Data Analyst, Bangalore',new_config())
    assert result['brief']['demand']['observed_postings']>=300
    assert sum(model.batch_sizes)>=300
    assert any(size>15 for size in model.batch_sizes)  # initial direct pass
    assert result['brief']['run_notes']['batches_processed']>0
    assert all(len(part['ids'])<=15 for part in result['batch_results'] if part['mode']=='parallel')

def test_vague_answer_stops(monkeypatch):
    graph=build_graph(FakeModel(),fixture_tool(2)); config=new_config(); r=start(graph,'Engineer, Texas',config)
    for _ in range(3):
        assert pending(r); r=resume(graph,'unsure',config)
    assert r['status']=='needs_input' and not r.get('brief')

def test_deduplication():
    a=normalize({'id':'1','title':'Analyst','company':{'display_name':'A'},'description':'SQL'},'in')
    b={**a,'id':'2'}
    assert len(merge_unique([a],[a,b]))==1

def test_api_failure(monkeypatch):
    @tool
    def search_jobs(title:str,location:str,country:str,days:int=30,page:int=1)->dict:
        """Simulated API quota failure."""
        return {'jobs':[],'error':'Adzuna HTTP 429 after retries.'}
    result=start(build_graph(FakeModel(),search_jobs),'Data Analyst, Bangalore',new_config())
    assert result['brief']['demand']['observed_postings']==0 and result['retries']==0
    assert result['brief']['compensation']['median'] is None


def test_plan_review_edits_and_cancel():
    model=FakeModel(); graph=build_graph(model,fixture_tool(15)); config=new_config()
    r=start(graph,'Data Analyst, Bangalore',config,review_plan=True,target=10)
    assert pending(r)['type']=='plan_approval' and model.tool_calls==0
    r=resume(graph,{'action':'approve','plan':{'titles':['BI Analyst'],'days':21,'target':10}},config)
    assert r['brief']['run_notes']['plan_review']['approved']['days']==21
    assert r['plan']['titles'][0]=='Data Analyst' and model.tool_calls>0
    config=new_config(); r=start(graph,'Data Analyst, Bangalore',config,review_plan=True)
    r=resume(graph,{'action':'cancel'},config)
    assert r['status']=='cancelled' and not r.get('brief')


def test_streamed_resume():
    from scout.runner import stream_run
    graph=build_graph(FakeModel(),fixture_tool(15)); cfg=new_config(); events=[]
    callback=lambda name,value: events.append(name)
    r=stream_run(graph,cfg,callback,request='Engineer, Texas',review_plan=True,target=10)
    assert pending(r)['type']=='clarification'
    r=stream_run(graph,cfg,callback,answer='Software Engineer, Austin')
    assert pending(r)['type']=='plan_approval' and 'fetch' not in events
    r=stream_run(graph,cfg,callback,answer={'action':'approve'})
    assert r['brief'] and 'write_brief' in events


def test_parallel_worker_merge_does_not_double_count(monkeypatch):
    model=FakeModel(); g=build_graph(model,fixture_tool(20,True))
    r=start(g,'Data Analyst, Bangalore',new_config(),target=60)
    assert r['retries']==2 and len(r['assessed_ids'])==20
    assert r['brief']['demand']['observed_postings']==20
    assert r['brief']['run_notes']['batches_processed']==0
    assert r['brief']['run_notes']['direct_passes']==1
    assert sum(model.batch_sizes)==20
    assert len(r['batch_results'])==1


def test_remembered_currency(monkeypatch):
    g=build_graph(FakeModel(),fixture_tool(15))
    r=start(g,'Data Analyst, Bangalore',new_config(),target=10,preferences={'currency':'INR'})
    assert r['request']['currency']=='INR'
    assert any('Remembered currency' in n for n in r['brief']['run_notes']['assumptions_and_limitations'])


def test_malformed_structured_output_recovers():
    from scout.llm import structured
    calls=[]
    class Flaky:
        def with_structured_output(self,schema,**kwargs):
            def invoke(messages):
                calls.append(1)
                if len(calls)==1: return {'titles':[]}
                return {'titles':['Data Analyst'],'days':30,'target':30}
            return SimpleNamespace(invoke=invoke)
    assert structured(Flaky(),SearchPlan,'plan',{}).titles==['Data Analyst']
    assert len(calls)==2


def test_failed_batch_is_disclosed():
    class BrokenBatch(FakeModel):
        def with_structured_output(self,schema,**kwargs):
            if schema is BatchAssessment:
                return SimpleNamespace(invoke=lambda _: {'jobs':'invalid'})
            return super().with_structured_output(schema,**kwargs)
    r=start(build_graph(BrokenBatch(),fixture_tool(2,True)),'Data Analyst, Bangalore',new_config(),target=10)
    assert r['brief']['demand']['observed_postings']==0
    assert r['brief']['run_notes']['unassessed_count']==2


def test_small_sample_direct_not_batched():
    model=FakeModel(); r=start(build_graph(model,fixture_tool(30,True)), 'Data Analyst, Bangalore',new_config(),target=20)
    assert model.batch_sizes==[30]
    assert r['brief']['run_notes']['direct_passes']==1
    assert r['brief']['run_notes']['batches_processed']==0
    assert r['brief']['run_notes']['recovery_groups']==0
