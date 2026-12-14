"""Conservative recovery and safe error messages. Never fabricate postings."""
import re


def provider_issue(exc):
    """Return safe codes, never provider response bodies or credentials."""
    status = getattr(exc, 'status_code', None)
    if status is None:
        status = getattr(getattr(exc, 'response', None), 'status_code', None)
    if status == 429:
        # A single oversized request is different from an exhausted quota.
        message = str(exc).lower()
        if any(x in message for x in ('request too large', 'reduce your message size', 'request is too large')):
            return 'request_too_large'
        if any(x in message for x in ('tokens per day', 'requests per day', 'daily quota', 'daily limit', 'tokens_per_day', 'requests_per_day', 'rate limit reached for tpd', 'rate limit reached for rpd', 'per day (tpd)', 'per day (rpd)')):
            return 'daily_quota'
        return 'rate_limit'
    if status in (401, 403): return 'authentication'
    if status == 400:
        body=getattr(exc,'body',None)
        detail=body.get('error',body) if isinstance(body,dict) else {}
        code=detail.get('code') if isinstance(detail,dict) else None
        if code in ('tool_use_failed','json_validate_failed','invalid_json','schema_validation_failed'): return str(code)
        if code in ('context_length_exceeded','request_too_large'): return 'request_too_large'
        return 'bad_request'
    if status == 413: return 'request_too_large'
    if status == 404: return 'model_not_found'
    if status and status >= 500: return 'provider_error'
    if 'connection' in type(exc).__name__.lower(): return 'provider_error'
    if 'timeout' in type(exc).__name__.lower(): return 'timeout'
    return 'invalid_output'


def norm(text):
    text = re.sub(r'\bbengaluru\b', 'bangalore', str(text or '').casefold())
    return ' '.join(re.findall(r'\w+', text))


def exact_scope_match(request, job):
    """Only exact role + explicitly matching city, no optional filter guessing.

    Do not override a model rejection. Used only for missing assessments.
    """
    if any(str(request.get(k) or 'Any').strip().casefold() != 'any'
           for k in ('seniority', 'work_mode')):
        return False
    # Preserve meaningful punctuation in titles (C++, C#, .NET).
    role, title = (' '.join(str(text or '').casefold().split()) for text in (request.get('role'), job.get('title')))
    city, location = norm(request.get('location')), norm(job.get('location'))
    # Do not use generic title or country-only matches as recovery evidence.
    if not role or not city or not location or role != title:
        return False
    if role in {'engineer','developer','analyst','manager','specialist'}:
        return False
    return f' {city} ' in f' {location} '


def failure_message(queries, collected, matching, unassessed, local_count, issues=()):
    errors = [q.get('error') for q in queries if q.get('error')]
    if not collected and errors:
        return 'Job data could not be retrieved: ' + str(errors[-1]) + ' This does not mean there are zero jobs in the market.'
    if not matching and unassessed:
        cause = (" Groq reported: " + ", ".join(issues) + ".") if issues else ""
        return f'{unassessed} collected job ads could not be assessed by the AI. No matching count can be established from them.' + cause
    if local_count:
        return (f'{local_count} exact title-and-location matches were recovered using local checks after AI assessment failed; these are provisional. ' + (f'{unassessed} additional ads could not be assessed. ' if unassessed else '') + (f'{len(errors)} job-search request(s) failed. ' if errors else '') + 'Rerun when the provider is available.')
    if errors or unassessed:
        details = []
        if errors: details.append(f'{len(errors)} job-search request(s) failed')
        if unassessed: details.append(f'{unassessed} collected ads could not be assessed')
        cause = ' AI issue(s): ' + ', '.join(issues) + '.' if issues else ''
        return '; '.join(details) + '. Findings use available evidence only; the market count may be incomplete.' + cause
    return ''
