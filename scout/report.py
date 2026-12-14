"""Generate readable Markdown from the same validated JSON, not a second LLM call."""
from scout.models import MarketBrief
from scout.presentation import overview

def markdown(brief: MarketBrief):
    b=brief.model_dump(); r=b['recommendations']; c=b['compensation']; d=b['demand']; notes=b['run_notes']
    def money(x): return f"{c['currency']} {x:,.2f}" if x is not None else 'Unavailable'
    view=overview(b)
    lines=['# Talent Market Brief','',b['summary'],'','## At a glance',
           f"- LLM matching jobs: {view['confirmed']}", f"- Provisional local matches: {view['provisional']}", f"- Combined sample: {view['count']}", f"- Companies hiring: {view['companies']}",
           f"- Suggested annual salary: {view['salary']}", f"- Hiring difficulty: {view['outlook']}",
           f"- {view['reliability']}. {view['warning']}", '', '## Key findings', *['- '+f for f in view['facts']], '', '## Detailed market insights','']
    if notes.get('coverage_warning'):
        lines.insert(4, '**Data coverage warning:** '+notes['coverage_warning'])
        if not view['count']:
            lines=[line.replace('- LLM matching jobs: 0','- LLM matching jobs: unavailable (see coverage warning)').replace('- Companies hiring: 0','- Companies hiring: unavailable') for line in lines]
    for i in b['insights']:
        lines.append(f"- **{i['confidence']} confidence** ({i['posting_count']} postings): {i['finding']}")
    lines += ['', '## Demand',f"- Observed relevant postings: {d['observed_postings']}",f"- Named employers: {d['named_employers']}",f"- Recent (last 7 days): {d['last_7_days']} of {d['dated_postings']} dated postings", '', '### Top employers']
    lines += [f"- {e['name']}: {e['count']}" for e in d['top_employers']] or ['- No named employers.']
    if d.get('provider_query_count') is not None:
        lines.append(f"- Provider exact-title query count before screening: {d['provider_query_count']} (not a market census; scope: {d['provider_query_scope']}).")
    lines += ['', '## Compensation (annual)',f"- Disclosure: {c['disclosed_count']} postings ({c['disclosure_pct']}%)",f"- Usable pay observations: {c['usable_count']}",f"- Median of observed pay: {money(c['median'])} (based on {c['usable_count']} salaries; not a market estimate when evidence is thin)",f"- Middle 50%: {money(c['p25'])} to {money(c['p75'])}",f"- Observed midpoint range: {money(c['minimum'])} to {money(c['maximum'])}", '', '## Skills']
    lines += [f"- {s['name']}: {s['count']} ads ({s['percentage']}%)" for s in b['skills']] or ['- No verified skills.']
    lines += ['', '## Recommendations',f"- Suggested job title: {r['job_title']}",f"- Salary band: {money(r['salary_band'][0])} to {money(r['salary_band'][1])}" if r['salary_band'] else '- Salary band: insufficient evidence.', '- Lead with: '+(', '.join(r['top_skills']) or 'No verified skills; review job descriptions manually.'), '', '## Hiring outlook', f"**{b['hiring_outlook']}** — {b['outlook_reason']}", '', '## Run notes', f"- Request: {notes['request']}",f"- Ads retrieved: {notes['candidates']}; combined matching sample: {d['observed_postings']}; verified target: {notes['target']}; broaden retries: {notes['retries']}",f"- Run time (UTC): {notes['as_of']}"]
    if r['salary_band'] and (c['usable_count']<15 or c['disclosure_pct']<30):
        lines += ['- Salary recommendation is preliminary and low confidence; verify more disclosed salaries before budgeting.']
    lines.append(f"- Normal analysis passes: {notes.get('direct_passes',0)}; parallel batches: {notes.get('batches_processed',0)}; passes with recovery: {notes.get('recovery_groups',0)}; excluded unassessed ads: {notes.get('unassessed_count',0)}.")
    if 'llm_assessed_count' in notes:
        lines += [f"- LLM assessed: {notes['llm_assessed_count']}; matching: {notes['llm_matching_count']}; rejected: {notes['llm_rejected_count']}; provisional: {notes['locally_recovered_count']}; unassessed: {notes['unassessed_count']}.", '- Stop reason: '+notes['stop_reason'], f"- Planned direct provider-sized request groups: {notes['provider_request_groups']}."]
    for exchange in notes['questions_and_answers']:
        lines += ['- Questions: '+' / '.join(exchange['questions']), '- Answer: '+str(exchange['answer'])]
    if notes.get('plan_review'):
        reviewed=notes['plan_review']['approved']
        lines.append(f"- Approved search: {', '.join(reviewed['titles'])}; {reviewed['days']} days; target {reviewed['target']}.")
    if not notes['questions_and_answers']: lines.append('- No clarification required.')
    lines += [f'- {n}' for n in notes['assumptions_and_limitations']]
    lines += ['', '### Search audit']
    for q in notes['searches']:
        lines.append(f"- {q['title']} | {q['location']} | {q['days']} days | page {q['page']} | {q['returned']} returned" + (f" | {q['error']}" if q['error'] else ''))
    lines += ['', 'Source: [The Adzuna API](https://www.adzuna.co.uk/). Evidence IDs are in JSON; private evidence export is for permitted evaluation only.', '']
    return '\n'.join(lines)
