"""No network: exercise bounded waits and safe error reporting."""
from types import SimpleNamespace
from scout.retry_policy import RecoveryBudget, retry_after
from scout.recovery import provider_issue, failure_message

class RateError(Exception):
    status_code=429
    def __init__(self,message,delay):
        super().__init__(message)
        self.response=SimpleNamespace(headers={'Retry-After':delay})


def test_retry_after_and_daily_quota():
    assert retry_after(RateError('minute limit','2.5'))==2.5
    assert retry_after(RateError('minute limit','invalid')) is None
    assert retry_after(RateError('minute limit','nan')) is None
    assert provider_issue(RateError('Tokens per day (TPD)','999'))=='daily_quota'
    assert provider_issue(RateError('rate limit reached','2'))=='rate_limit'


def test_budget_limits_total_wait_and_attempts(monkeypatch):
    calls=[]
    monkeypatch.setattr('scout.retry_policy.sleep',calls.append)
    b=RecoveryBudget(seconds=5,attempts=2)
    assert not b.wait(60)
    assert b.wait(3)
    assert not b.wait(3)
    assert b.wait(2)
    assert not b.reserve()
    assert calls==[3,2]


def test_model_cooldown_and_preference(monkeypatch):
    monkeypatch.setattr('scout.retry_policy.monotonic',lambda:100.)
    b=RecoveryBudget(seconds=5)
    b.cooldown('primary',20)
    b.cooldown('primary',2)
    assert b.delay('primary')==20 and b.delay('alternate')==0
    b.prefer('alternate')
    assert b.preferred_name()=='alternate'


def test_warning_reports_actual_unresolved_failures():
    assert '12 collected ads' in failure_message([],50,30,12,0,['rate_limit'])
    assert '1 job-search request' in failure_message([{'error':'HTTP 429'}],50,30,0,0)
    assert not failure_message([],50,30,0,0,['rate_limit'])  # recovered successfully
    assert 'additional ads' in failure_message([],50,30,12,4)
