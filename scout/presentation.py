"""Pure presentation helpers; no LLM calls, no Streamlit dependency."""


def money(value, currency):
    if value is None:
        return 'Not available'
    if currency == 'INR':
        if abs(value) >= 100000:
            return f'₹{value/100000:,.2f} lakh'
        return f'₹{value:,.0f}'
    return f'{currency} {value:,.0f}'


def overview(brief):
    d, c, n = (brief[k] for k in ('demand','compensation','run_notes'))
    count, companies, recent = (d[k] for k in ('observed_postings','named_employers','last_7_days'))
    usable, disclosed = c['usable_count'], c['disclosed_count']
    band = brief['recommendations']['salary_band']
    provisional=n.get('locally_recovered_count',0)
    confirmed=n.get('llm_matching_count',count-provisional)
    if provisional or n.get('unassessed_count',0):
        reliability = 'Provisional or incomplete analysis'
    elif count == 0:
        reliability = 'No matching data'
    elif count < 15:
        reliability = 'Limited market data'
    elif count < 50:
        reliability = 'Moderate sample size'
    else:
        reliability = 'Larger sample size'
    warning = (f'Found {confirmed} of the {n["target"]} verified matching jobs requested. ' if confirmed < n['target'] else '')
    if provisional: warning += f'{provisional} additional exact-scope matches are provisional. '
    warning += 'This is a sample of job ads, not the entire job market.'
    outlook = 'Not enough evidence to determine' if confirmed < 15 or provisional or n.get('unassessed_count',0) else brief['hiring_outlook'] + ' (estimate)'
    facts = [f'{count} matching {"job" if count == 1 else "jobs"} from {companies} named {"employer" if companies == 1 else "employers"}.']
    if provisional: facts[0] += f' ({confirmed} model-confirmed; {provisional} provisional.)'
    if d['dated_postings']:
        facts.append(f'{recent} of {d["dated_postings"]} ads with known dates were posted in the past 7 days.')
    else:
        facts.append('Posting dates were not available.')
    if band:
        salary = ' – '.join(money(v,c['currency']) for v in band)
        facts.append(f'{usable} ads provide usable annual pay. The suggested range uses the middle half of those salaries.')
    else:
        salary = 'Not enough data'
        facts.append(f'{disclosed} of {count} ads disclose pay; {usable} can be used for annual salary calculations. At least 5 are needed to suggest a range.')
    return dict(count=count,confirmed=confirmed,provisional=provisional,companies=companies,recent=recent if d['dated_postings'] else None,
                reliability=reliability,warning=warning,outlook=outlook,facts=facts,salary=salary,
                short_sample=count<15,has_band=bool(band))
