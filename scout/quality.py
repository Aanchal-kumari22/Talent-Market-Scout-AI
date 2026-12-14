"""Evidence quality and search decisions shared by graph, reports and tests."""

def coverage(seen, relevant, failed_ids, assessed_ids):
    collected={j['id'] for j in seen}
    matches={j['id'] for j in relevant} & collected
    local={j['id'] for j in relevant if j.get('assessment_method')=='exact_scope_fallback'} & matches
    confirmed=matches-local
    unknown=(set(failed_ids) | (collected-set(assessed_ids)))-matches
    unknown &= collected
    rejected=collected-matches-unknown
    return {'collected_count':len(collected),'llm_matching_count':len(confirmed),
            'locally_recovered_count':len(local),'llm_rejected_count':len(rejected),
            'llm_assessed_count':len(confirmed|rejected),'unassessed_count':len(unknown),
            'llm_unavailable_count':len(local|unknown)}


def search_decision(quality, target, retries, provider_blocked=False, jobs_blocked=False):
    # Provisional local matches must never falsely satisfy the verified target.
    if quality['llm_matching_count'] >= target: return 'target_met'
    if retries >= 2: return 'retry_limit'
    if jobs_blocked: return 'jobs_provider_blocked'
    if provider_blocked: return 'model_provider_blocked'
    return 'broaden'


STOP_REASONS={
    'target_met':'Verified matching-job target reached; no further search needed.',
    'retry_limit':'Two broaden-search retries used; report contains the available evidence.',
    'jobs_provider_blocked':'Search stopped early because Adzuna rejected access or quota.',
    'model_provider_blocked':'Search stopped early because AI analysis remained unavailable after bounded recovery, or access/quota was blocked. More ads would not fix this.',
    'broaden':'Verified matching-job target not reached; broaden the search.'}


def apply_quality_cap(insights, quality, search_errors=False):
    # Conservative: when any relevance classification is provisional or unknown,
    # findings from the mixed sample cannot claim high/medium market confidence.
    if quality['llm_unavailable_count'] or search_errors:
        for insight in insights: insight['confidence']='Low'
