"""Validated structured output with bounded transient-error recovery."""
import os
import json
from scout.recovery import provider_issue
from scout.retry_policy import RecoveryBudget, retry_after
from scout.models import CompactAssessment, WireAssessment
from langchain_core.messages import SystemMessage, HumanMessage


class ModelUnavailable(RuntimeError):
    def __init__(self, message, provider_blocked=False, issue='invalid_output'):
        super().__init__(message)
        self.provider_blocked=provider_blocked
        self.issue=issue


def is_groq(model):
    return type(model).__module__.startswith('langchain_groq')


def analysis_method(model, recovery=False):
    name=getattr(model,'model_name','') or getattr(model,'model','')
    if name in ('openai/gpt-oss-20b','openai/gpt-oss-120b') and not recovery:
        return 'json_schema'
    return 'json_mode'


def structured(model, schema, system, payload, *, attempts=2, recovery=False,
               retry_budget=None, audit=None):
    """Keep native schema validation and retry only bounded transient failures.

    The optional audit contains only safe event codes, never raw API errors.
    Transport retries do not consume a search-broadening retry.
    """
    issue='invalid_output'
    fallback=os.getenv('GROQ_FALLBACK_MODEL','').strip()
    budget=retry_budget if retry_budget is not None else RecoveryBudget()
    events=audit if audit is not None else []
    blocked_issues={'authentication','rate_limit','daily_quota','model_not_found'}
    transient={'rate_limit','timeout','provider_error'}
    primary_name=getattr(model,'model_name','') or getattr(model,'model','')
    alternate=None

    def get_alternate():
        nonlocal alternate
        if not (fallback and is_groq(model) and fallback!=primary_name):
            return None
        if alternate is None:
            from scout.config import make_model
            alternate=make_model(fallback)
        return alternate

    def model_name(active):
        return getattr(active,'model_name','') or getattr(active,'model','')

    def record_cooldown(active, issue, exc):
        if issue == 'daily_quota':
            budget.cooldown(model_name(active),float('inf'))
        elif issue == 'rate_limit':
            delay=retry_after(exc)
            budget.cooldown(model_name(active),2.0 if delay is None else delay+0.25)

    def invoke(active, use_recovery):
        wire=schema; method='function_calling'; options={}; prompt=system
        if schema is CompactAssessment and is_groq(active):
            wire=WireAssessment
            method=analysis_method(active, recovery=use_recovery and active is model)
            if method=='json_schema': options['strict']=True
            else:
                prompt+=' Return only a JSON object matching this schema: '+json.dumps(wire.model_json_schema(),separators=(',',':'))
        messages=[SystemMessage(content=prompt),HumanMessage(content=json.dumps(payload,ensure_ascii=False,separators=(',',':')))]
        events.append('request')
        if active is not model: events.append('alternate_request')
        result=active.with_structured_output(wire,method=method,**options).invoke(messages)
        if wire is not schema and hasattr(result,'model_dump'): result=result.model_dump()
        return schema.model_validate(result)

    for index in range(attempts):
        use_recovery=recovery or index>0
        active=model
        try:
            if use_recovery or budget.preferred_name()==fallback or budget.delay(primary_name)>0:
                active=get_alternate() or model
            # Avoid immediately calling a model that previously returned a long
            # Retry-After. If the alternate is cooling down, try the primary if safe.
            if active is not model and budget.delay(model_name(active))>budget.delay(primary_name):
                active=model
            delay=budget.delay(model_name(active))
            if delay>0:
                if not budget.wait(delay):
                    raise ModelUnavailable('Model cooldown exceeds recovery budget.',True,'rate_limit')
                events.append('cooldown_wait')
            return invoke(active,use_recovery)
        except ModelUnavailable:
            raise
        except Exception as exc:
            issue=provider_issue(exc)
            events.append(issue)
            record_cooldown(active,issue,exc)
            # One immediate failover to an explicitly configured alternate model
            # for transient availability/quota problems; never retry bad credentials.
            other=None
            if issue in transient | {'model_not_found','daily_quota'}:
                try:
                    other=get_alternate() if active is model else model
                except Exception:
                    other=None
            if other is not None and budget.delay(model_name(other))==0 and budget.reserve():
                events.append('fallback_model')
                try:
                    result=invoke(other,True)
                    budget.prefer(model_name(other))
                    return result
                except Exception as fallback_exc:
                    issue=provider_issue(fallback_exc)
                    events.append(issue)
                    record_cooldown(other,issue,fallback_exc)
                    active=other
                    exc=fallback_exc
            # Honour Retry-After on the model that just failed. A long reset is
            # not a reason to repeatedly hammer the provider or block indefinitely.
            if issue in transient:
                delay=retry_after(exc)
                delay=2.0 if delay is None else delay+0.25
                delay=max(delay,budget.delay(model_name(active)))
                if budget.wait(delay):
                    events.append('transient_retry')
                    try:
                        return invoke(active,use_recovery)
                    except Exception as retry_exc:
                        issue=provider_issue(retry_exc)
                        events.append(issue)
                        record_cooldown(active,issue,retry_exc)
                # Recovery exhausted for this request. Do not issue a second
                # immediate request against a model which is still rate limited.
                if issue in transient:
                    raise ModelUnavailable(f'{schema.__name__}: Groq {issue}',True,issue) from None
            if issue in blocked_issues | {'request_too_large'}:
                raise ModelUnavailable(f'{schema.__name__}: Groq {issue}',issue in blocked_issues,issue) from None
    raise ModelUnavailable(f'{schema.__name__}: Groq {issue}',False,issue) from None
