"""Mock the provider; never send live API requests in tests."""
from types import SimpleNamespace
import pytest
from scout.llm import structured, ModelUnavailable
from scout.models import CompactAssessment, WireAssessment
from scout.retry_policy import RecoveryBudget

class RateError(Exception):
    status_code=429
    def __init__(self, delay, message='Rate limit reached'):
        super().__init__(message)
        self.response=SimpleNamespace(headers={'retry-after':str(delay)})

class MockGroq:
    __module__='langchain_groq.chat_models'
    def __init__(self,name,outcomes):
        self.model_name=name
        self.outcomes=list(outcomes)
        self.calls=0
    def with_structured_output(self,schema,**kwargs):
        def invoke(_):
            self.calls+=1
            outcome=self.outcomes.pop(0)
            if isinstance(outcome,Exception): raise outcome
            return outcome
        return SimpleNamespace(invoke=invoke)


def good():
    return WireAssessment(jobs=[{'i':0,'relevant':True,'skills':['SQL']}])


def test_temporary_rate_limit_recovers(monkeypatch):
    monkeypatch.delenv('GROQ_FALLBACK_MODEL',raising=False)
    waits=[]; audit=[]
    monkeypatch.setattr('scout.retry_policy.sleep',waits.append)
    primary=MockGroq('openai/gpt-oss-20b',[RateError(2),good()])
    result=structured(primary,CompactAssessment,'Assess',{},attempts=1,
                      retry_budget=RecoveryBudget(seconds=5),audit=audit)
    assert result.jobs[0].relevant and primary.calls==2
    assert waits==[2.25] and audit.count('request')==2
    assert 'transient_retry' in audit


def test_long_rate_limit_does_not_hammer_provider(monkeypatch):
    monkeypatch.delenv('GROQ_FALLBACK_MODEL',raising=False)
    monkeypatch.setattr('scout.retry_policy.sleep',lambda _:pytest.fail('Must not sleep'))
    primary=MockGroq('openai/gpt-oss-20b',[RateError(90)])
    with pytest.raises(ModelUnavailable) as error:
        structured(primary,CompactAssessment,'Assess',{},retry_budget=RecoveryBudget(seconds=5))
    assert primary.calls==1 and error.value.provider_blocked
    assert error.value.issue=='rate_limit'


def test_daily_quota_is_not_retried_on_same_model(monkeypatch):
    monkeypatch.delenv('GROQ_FALLBACK_MODEL',raising=False)
    primary=MockGroq('openai/gpt-oss-20b',[RateError(2,'Tokens per day')])
    with pytest.raises(ModelUnavailable) as error:
        structured(primary,CompactAssessment,'Assess',{})
    assert primary.calls==1 and error.value.issue=='daily_quota'


def test_fallback_avoids_repeated_primary_failure(monkeypatch):
    monkeypatch.setenv('GROQ_FALLBACK_MODEL','openai/gpt-oss-120b')
    primary=MockGroq('openai/gpt-oss-20b',[RateError(90)])
    alternate=MockGroq('openai/gpt-oss-120b',[good(),good()])
    monkeypatch.setattr('scout.config.make_model',lambda name:alternate)
    budget=RecoveryBudget(seconds=5)
    for _ in range(2):
        assert structured(primary,CompactAssessment,'Assess',{},attempts=1,retry_budget=budget).jobs[0].relevant
    assert primary.calls==1 and alternate.calls==2


def test_small_target_fetches_one_page_and_recovers_in_graph(monkeypatch):
    from test_graph import FakeModel, fixture_tool
    from scout.graph import build_graph
    from scout.runner import start,new_config
    monkeypatch.setenv('ANALYSIS_TOKEN_BUDGET','5500')
    monkeypatch.delenv('GROQ_FALLBACK_MODEL',raising=False)
    monkeypatch.setattr('scout.retry_policy.sleep',lambda _:None)
    class Transient(FakeModel):
        failed=False
        def with_structured_output(self,schema,**kwargs):
            wrapped=super().with_structured_output(schema,**kwargs)
            if schema is not CompactAssessment: return wrapped
            def invoke(messages):
                if not self.failed:
                    self.failed=True
                    raise RateError(1)
                return wrapped.invoke(messages)
            return SimpleNamespace(invoke=invoke)
    r=start(build_graph(Transient(),fixture_tool(50)), 'Data Analyst, Bangalore',new_config(),target=20)
    n=r['brief']['run_notes']
    assert n['candidates']==50 and n['llm_assessed_count']==50
    assert n['llm_matching_count']==50 and not n['coverage_warning']
    assert len(n['searches'])==1 and n['retries']==0
    assert n['analysis_request_count']==2
